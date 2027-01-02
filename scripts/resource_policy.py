"""Check compiled ARM resource types and bounded configurations against FBC policy."""

from __future__ import annotations

import argparse
import copy
import hashlib
import ipaddress
import itertools
import json
import math
import re
import sys
from fnmatch import fnmatchcase
from pathlib import Path

import regions as region_data

POLICY_PATH = (
    Path(__file__).resolve().parents[1] / ".github" / "skills" / "hack-builder-workflow"
    / "assets" / "allowed-azure-resources.json"
)
DEFAULT_PROFILE = "fbc"
PROFILES = ({"id": DEFAULT_PROFILE, "name": "FBC Resource Restrictions"},)
ANY_REGION = "any"
REGION_GUARD = re.compile(
    r"\[if\(contains\(variables\('([^']+)'\), toLower\(parameters\('([^']+)'\)\)\), fail\(.*\), "
    r"toLower\(parameters\('\2'\)\)\)\]",
)
REFERENCE = re.compile(r"\[(parameters|variables)\('([^']+)'\)\]", re.IGNORECASE)
LITERAL_JSON = re.compile(r"\[json\('((?:[^']|'')*)'\)\]", re.IGNORECASE)
GLOBAL_TYPES = {
    "microsoft.communication/communicationservices",
    "microsoft.communication/emailservices",
    "microsoft.communication/emailservices/domains",
    "microsoft.network/privatednszones",
    "microsoft.network/privatednszones/virtualnetworklinks",
    "microsoft.alertsmanagement/smartdetectoralertrules",
    "microsoft.insights/actiongroups",
    "microsoft.insights/metricalerts",
    "microsoft.insights/activitylogalerts",
    "microsoft.botservice/botservices",
    "microsoft.bing/accounts",
    "microsoft.eventgrid/partnerconfigurations",
}
UNLOCATED_TYPES = {
    "microsoft.authorization/roleassignments", "microsoft.eventgrid/eventsubscriptions",
    "microsoft.insights/diagnosticsettings",
}


class TemplateContext(dict):
    """Keep nested deployment bindings separate from untrusted template contents."""

    def __init__(self, document: dict, bindings: dict | None = None, parent: dict | None = None):
        super().__init__(document)
        self.bindings = bindings or {}
        self.parent = parent


def has_nested_expression(value: object) -> bool:
    if isinstance(value, dict):
        return any(has_nested_expression(item) for item in value.values())
    if isinstance(value, list):
        return any(has_nested_expression(item) for item in value)
    return isinstance(value, str) and value.startswith("[")


def nested_context(document: dict, parent: dict, properties: dict) -> TemplateContext:
    options = properties.get("expressionEvaluationOptions", {})
    if not isinstance(options, dict):
        raise ValueError("Nested deployment expression evaluation options must be an object.")
    language_v2 = str(parent.get("languageVersion", "")).startswith("2.")
    scope = options.get("scope", "inner" if language_v2 else "outer")
    if not isinstance(scope, str) or scope.lower() not in {"inner", "outer"}:
        raise ValueError("Nested deployment expression scope must be inner or outer.")
    if scope.lower() == "outer":
        if language_v2:
            raise ValueError("Language version 2.0 does not permit outer nested expression scope.")
        effective = {**document, "parameters": parent.get("parameters", {}), "variables": parent.get("variables", {})}
        if isinstance(parent, TemplateContext):
            return TemplateContext(effective, parent.bindings, parent.parent)
        return TemplateContext(effective)
    bindings = properties.get("parameters", {})
    if not isinstance(bindings, dict):
        raise ValueError("Nested deployment parameters must be an object.")
    return TemplateContext(document, bindings, parent)


def load_policy() -> dict:
    policy = json.loads(POLICY_PATH.read_text(encoding="utf-8-sig"))
    if not isinstance(policy, dict) or policy.get("schemaVersion") != 1:
        raise ValueError("Missing or unsupported repository resource policy.")
    if not isinstance(policy.get("resourceTypes"), dict) or not policy["resourceTypes"]:
        raise ValueError("Repository resource policy must explicitly list allowed resource types.")
    return policy


def policy_fingerprint() -> str:
    digest = hashlib.sha256()
    for path in (POLICY_PATH, POLICY_PATH.parent.parent / "references" / "allowed-azure-resources.md"):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def values(value: object, template: dict, seen: tuple[str, ...] = ()) -> list:
    if not isinstance(value, str) or not value.startswith("["):
        return [value]
    literal = LITERAL_JSON.fullmatch(value)
    if literal:
        def reject_constant(constant: str) -> None:
            raise ValueError(f"Nonfinite JSON constant: {constant}")

        try:
            return [json.loads(literal.group(1).replace("''", "'"), parse_constant=reject_constant)]
        except ValueError as error:
            raise ValueError(f"Invalid literal ARM JSON: {value}") from error
    match = REFERENCE.fullmatch(value)
    if not match:
        raise ValueError(f"Cannot prove constrained ARM expression is policy-safe: {value}")
    kind, name = match.groups()
    key = f"{kind.lower()}:{name}"
    if key in seen:
        raise ValueError(f"Circular policy-constrained ARM reference: {name}")
    if kind.lower() == "variables":
        if name not in template.get("variables", {}):
            raise ValueError(f"Missing constrained ARM variable: {name}")
        return values(template["variables"][name], template, (*seen, key))
    parameter = template.get("parameters", {}).get(name)
    if isinstance(template, TemplateContext) and name in template.bindings:
        binding = template.bindings[name]
        if (not isinstance(parameter, dict) or not isinstance(binding, dict)
                or set(binding) != {"value"} or template.parent is None):
            raise ValueError(f"Nested parameter {name} needs a declared parameter and explicit value binding.")
        resolved = values(binding["value"], template.parent)
        if any(isinstance(item, (dict, list)) and has_nested_expression(item) for item in resolved):
            raise ValueError(f"Nested parameter {name} contains nested expressions that cannot be proven safe.")
        return resolved
    if not isinstance(parameter, dict) or not parameter.get("allowedValues"):
        raise ValueError(f"Constrained parameter {name} needs bounded allowedValues, not just a default.")
    result = []
    for option in parameter["allowedValues"]:
        result.extend(values(option, template, (*seen, key)))
    if "defaultValue" in parameter and parameter["defaultValue"] not in parameter["allowedValues"]:
        raise ValueError(f"Constrained parameter {name} has a default outside allowedValues.")
    return result


def field_values(resource: object, path: str, template: dict, optional: bool = False) -> list:
    current = [resource]
    for part in path.split("."):
        following = []
        for item in current:
            for candidate in values(item, template):
                if part == "*" and isinstance(candidate, list) and candidate:
                    following.extend(candidate)
                elif isinstance(candidate, dict) and part in candidate:
                    following.append(candidate[part])
                elif not optional:
                    raise ValueError(f"Missing required policy field: {path}")
        current = following
    return current


def check_fields(resource: dict, template: dict, rules: dict) -> None:
    for path, rule in rules.items():
        for raw in field_values(resource, path, template, rule.get("optional", False)):
            if rule.get("nonempty"):
                if isinstance(raw, str) and re.fullmatch(r"\[resourceId\(.+\)\]", raw, re.IGNORECASE):
                    continue
            for value in values(raw, template):
                if rule.get("nonempty") and (not isinstance(value, str) or not value.strip()):
                    raise ValueError(f"{path} must reference a nonempty workspace.")
                if "in" in rule and not any(type(value) is type(item) and value == item for item in rule["in"]):
                    raise ValueError(f"{path}={value!r} is outside allowed values {rule['in']}.")
                if "length" in rule and (not isinstance(value, list) or len(value) != rule["length"]):
                    raise ValueError(f"{path} must contain exactly {rule['length']} entry.")
                if "min" in rule or "max" in rule:
                    if type(value) not in (int, float) or not math.isfinite(value):
                        raise ValueError(f"{path} must be a bounded number.")
                    if value < rule.get("min", value) or value > rule.get("max", value):
                        raise ValueError(f"{path}={value} exceeds its allowed policy bounds.")


def region_token(value: object, template: dict, guards: dict, literals: set) -> str:
    """Identify one location source: a literal region, or the region the caller chooses."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Resource location must be a region name or a provable region expression.")
    if not value.startswith("["):
        region = region_data.normalize(value)
        literals.add(region)
        return region
    if value == "[resourceGroup().location]":
        return "[resourceGroup().location]"
    match = REFERENCE.fullmatch(value)
    if not match:
        raise ValueError(f"Cannot prove constrained ARM expression is policy-safe: {value}")
    kind, name = match.groups()
    if kind.lower() == "variables":
        expression = template.get("variables", {}).get(name)
        guard = REGION_GUARD.fullmatch(expression) if isinstance(expression, str) else None
        if guard:
            listed = values(template.get("variables", {}).get(guard[1]), template)
            if len(listed) != 1 or not isinstance(listed[0], list):
                raise ValueError("The blocked-regions list must be a literal array.")
            token = f"[guarded:{guard[2]}]"
            guards[token] = set(listed[0])
            return token
        return region_token(expression, template, guards, literals)
    if isinstance(template, TemplateContext) and name in template.bindings:
        binding = template.bindings[name]
        if not isinstance(binding, dict) or set(binding) != {"value"} or template.parent is None:
            raise ValueError(f"Nested parameter {name} needs an explicit value binding.")
        return region_token(binding["value"], template.parent, guards, literals)
    parameter = template.get("parameters", {}).get(name)
    if not isinstance(parameter, dict):
        raise ValueError(f"Missing constrained ARM parameter: {name}")
    if parameter.get("allowedValues"):
        literals.update(region_data.normalize(item) for item in values(value, template))
        return f"[allowed:{name}]"
    return f"[parameter:{name}]"


def check_blocked_regions(template: dict, used: set, guards: dict, literals: set) -> None:
    known = set(region_data.load_map()["regions"])
    unknown = literals - known
    if unknown:
        raise ValueError(f"Unknown Azure region: {', '.join(sorted(unknown))}.")
    unavailable = set(region_data.blocked(template))
    refused = literals & unavailable
    if refused:
        raise ValueError(f"This template cannot be deployed to: {', '.join(sorted(refused))}.")
    for token in used:
        if not token.startswith(("[guarded:", "[parameter:", "[resourceGroup")):
            continue
        missing = unavailable - guards.get(token, set())
        if missing:
            raise ValueError(
                "A template with a region input needs the blocked-regions guard (blocked-regions.json) "
                f"listing: {', '.join(sorted(missing))}."
            )


def check_model_name(name: object, policy: dict) -> None:
    """Allow model families by name pattern; excluded patterns win."""
    value = name.lower() if isinstance(name, str) else ""
    excluded = any(fnmatchcase(value, pattern) for pattern in policy["excludedModelPatterns"])
    if excluded or not any(fnmatchcase(value, pattern) for pattern in policy["allowedModelPatterns"]):
        raise ValueError(f"Model is not allowed by repository policy: {name}")


def same_group_resource_type(identifier: object) -> str:
    """Require an explicit resourceId with exactly one name per resource type segment."""
    match = (
        re.fullmatch(r"\[resourceId\('([^']+)',\s*(.+)\)\]", identifier, re.IGNORECASE)
        if isinstance(identifier, str) else None
    )
    if not match:
        raise ValueError("Resource scope needs a direct same-group resourceId(type, name) expression.")
    name = match[2]
    if "/" in name or "[" in name or "]" in name:
        raise ValueError("Same-group resource names cannot contain resource paths.")
    type_segments = match[1].split("/")
    if len(type_segments) < 2 or not all(type_segments):
        raise ValueError("Invalid same-group resourceId resource type.")
    depth = 0
    quoted = False
    parts = []
    start = 0
    for index, character in enumerate(name):
        if character == "'":
            quoted = not quoted
        elif not quoted:
            if character == "(":
                depth += 1
            elif character == ")":
                depth -= 1
                if depth < 0:
                    raise ValueError("Invalid same-group resourceId name expression.")
            elif character == "," and depth == 0:
                parts.append(name[start:index].strip())
                start = index + 1
    parts.append(name[start:].strip())
    if quoted or depth != 0 or any(not part for part in parts):
        raise ValueError("Invalid same-group resourceId name expression.")
    if len(parts) != len(type_segments) - 1:
        raise ValueError("Same-group resourceId cannot select another group or subscription.")
    return match[1].lower()


def check_diagnostic_settings(resource: dict, template: dict, configuration: dict) -> None:
    """Bound the explicitly declared Container Apps log route, not arbitrary diagnostics."""
    scope_type = same_group_resource_type(resource.get("scope"))
    if scope_type not in {item.lower() for item in configuration["allowedScopeTypes"]}:
        raise ValueError("Diagnostic settings may target only a scenario Container Apps managed environment.")
    if any(key in resource for key in ("subscriptionId", "resourceGroup")):
        raise ValueError("Diagnostic settings cannot override the scenario deployment scope.")
    properties_options = field_values(resource, "properties", template)
    for properties in properties_options:
        for resolved in values(properties, template):
            if not isinstance(resolved, dict) or set(resolved) - {
                "workspaceId", "logAnalyticsDestinationType", "logs", "metrics",
            }:
                raise ValueError("Diagnostic settings allow only the scenario Log Analytics destination.")
            if same_group_resource_type(resolved.get("workspaceId")) != "microsoft.operationalinsights/workspaces":
                raise ValueError("Diagnostic settings must use a same-group Log Analytics workspace.")
            logs_options = values(resolved["logs"], template)
            metrics_options = values(resolved.get("metrics", []), template)
            for options, is_log in ((logs_options, True), (metrics_options, False)):
                categories = configuration["allowedLogCategories" if is_log else "allowedMetricCategories"]
                for entries in options:
                    if not isinstance(entries, list) or len(entries) > (2 if is_log else 1):
                        raise ValueError("Diagnostic settings permit two log categories and at most one AllMetrics entry.")
                    for entry in entries:
                        if (not isinstance(entry, dict) or set(entry) - {"category", "enabled", "retentionPolicy"}
                                or entry.get("enabled") is not True or entry.get("category") not in categories):
                            raise ValueError("Diagnostic entries must use explicit enabled categories without category groups.")
                        retention = entry.get("retentionPolicy", {"enabled": False, "days": 0})
                        if (not isinstance(retention, dict) or set(retention) != {"enabled", "days"}
                                or retention["enabled"] is not False or type(retention["days"]) is not int
                                or retention["days"] != 0):
                            raise ValueError("Diagnostic retention must remain disabled; workspace retention governs storage.")
                    if is_log and {item["category"] for item in entries} != set(categories):
                        raise ValueError("Diagnostic settings need both distinct Container Apps log categories.")


def validate_template(template: dict, *, notices: list[str] | None = None) -> None:
    _validate_template(template, load_policy(), author_validation=False, notices=notices)


def validate_reference_template(template: dict, *, notices: list[str] | None = None) -> None:
    """Validate a reference wrapper without extending the delivery allowlist."""
    policy = load_policy()
    configuration = policy["referenceDeployment"]
    schema = template.get("$schema")
    if schema != configuration["subscriptionSchema"]:
        if schema not in (None, "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#"):
            raise ValueError("Reference deployment requires a resource-group or subscription ARM template.")
        _validate_template(template, policy, author_validation=False, reference_validation=True, notices=notices)
        return
    resources = template.get("resources")
    if not isinstance(resources, list) or not all(isinstance(item, dict) for item in resources):
        raise ValueError("A subscription reference requires an explicit root resource array.")
    group_type = configuration["resourceGroupType"].lower()
    groups = [item for item in resources if str(item.get("type", "")).lower() == group_type]
    deployments = [item for item in resources if str(item.get("type", "")).lower() == "microsoft.resources/deployments"]
    if len(groups) != configuration["maximumResourceGroups"] or len(deployments) != 1 or len(resources) != 2:
        raise ValueError("A subscription reference requires exactly one resource group and one workload module.")
    group, deployment = groups[0], deployments[0]
    if set(group) - {"type", "apiVersion", "name", "location", "tags"}:
        raise ValueError("The reference resource group cannot include conditions or extra properties.")
    tags = group.get("tags")
    if (not isinstance(tags, dict) or any(
        not isinstance(key, str) or not isinstance(value, str) or key.startswith("[") or value.startswith("[")
        for key, value in tags.items()
    )):
        raise ValueError("Reference resource-group tags must be literal and preserve reviewed existing tags.")
    if any(tags.get(key) != value for key, value in configuration["requiredGroupTags"].items()):
        raise ValueError("The reference resource group requires the configured validation tags.")
    if len({key.casefold() for key in tags}) != len(tags):
        raise ValueError("Reference resource-group tags cannot have duplicate case-insensitive names.")
    name = group.get("name")
    if not isinstance(name, str) or not name:
        raise ValueError("The reference resource group requires a name.")
    match = REFERENCE.fullmatch(name)
    if name.startswith("["):
        if not match or match[1].lower() != "parameters":
            raise ValueError("The reference resource-group name must be a literal or direct string parameter.")
        parameters = template.get("parameters", {})
        parameter = parameters.get(match[2], {}) if isinstance(parameters, dict) else {}
        if not isinstance(parameter, dict) or str(parameter.get("type", "")).lower() != "string":
            raise ValueError("The reference resource-group name parameter must be declared as a string.")
        name_expression = name[1:-1]
    elif re.fullmatch(r"[A-Za-z0-9._()\-]{1,90}", name) and not name.endswith("."):
        name_expression = f"'{name}'"
    else:
        raise ValueError("The literal reference resource-group name is invalid.")
    if deployment.get("resourceGroup") != name or any(key in deployment for key in ("scope", "subscriptionId")):
        raise ValueError("The reference workload module must target the one declared resource group.")
    if set(deployment) - {"type", "apiVersion", "name", "resourceGroup", "dependsOn", "properties"}:
        raise ValueError("The reference workload module cannot include conditions or extra properties.")
    dependency = f"[subscriptionResourceId('Microsoft.Resources/resourceGroups', {name_expression})]"
    dependencies = deployment.get("dependsOn")
    if not isinstance(dependencies, list) or dependency not in dependencies:
        raise ValueError("The reference workload module must depend on its declared resource group.")
    properties = deployment.get("properties")
    if not isinstance(properties, dict) or not isinstance(properties.get("template"), dict):
        raise ValueError("The reference workload module must embed its ARM template.")
    if (set(properties) - {"expressionEvaluationOptions", "mode", "parameters", "template"}
            or properties.get("mode") != "Incremental"
            or properties.get("expressionEvaluationOptions") != {"scope": "inner"}):
        raise ValueError("The reference workload module must use inline, inner-scope incremental deployment.")
    group_schema = "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#"
    if properties["template"].get("$schema") != group_schema:
        raise ValueError("The reference workload module must use the resource-group ARM schema.")
    normalized = copy.deepcopy(template)
    for resource in normalized["resources"]:
        if str(resource.get("type", "")).lower() == "microsoft.resources/deployments":
            del resource["resourceGroup"]
    effective = {**policy, "resourceTypes": {**policy["resourceTypes"], configuration["resourceGroupType"]: {}}}
    _validate_template(normalized, effective, author_validation=False, reference_validation=True, notices=notices)


def reference_notices(resource: dict, resource_type: str) -> list[str]:
    properties = resource.get("properties")
    if not isinstance(properties, dict):
        return []
    notices = []
    if resource_type == "microsoft.app/managedenvironments":
        logging = properties.get("appLogsConfiguration")
        analytics = logging.get("logAnalyticsConfiguration") if isinstance(logging, dict) else None
        if isinstance(analytics, dict) and any(key.lower() == "sharedkey" for key in analytics):
            notices.append(
                "Container Apps environment declares a Log Analytics shared-key path. "
                "Verify that the design explicitly permits this path before deployment; "
                "a passed ARM check does not approve it."
            )
    if resource_type == "microsoft.app/containerapps":
        template = properties.get("template")
        if isinstance(template, dict):
            for group in ("containers", "initContainers"):
                containers = template.get(group)
                if not isinstance(containers, list):
                    continue
                for container in containers:
                    image = container.get("image") if isinstance(container, dict) else None
                    if (isinstance(image, str) and
                            image.lower().split("@", 1)[0].split(":", 1)[0] ==
                            "mcr.microsoft.com/azuredocs/containerapps-helloworld"):
                        notices.append(
                            "Container App declares the Azure hello-world placeholder image. "
                            "Verify the real image, publication order and pull identity before deployment."
                        )
                        return notices
    return notices


def _validate_template(template: dict, policy: dict, *, author_validation: bool,
                       notices: list[str] | None = None, reference_validation: bool = False) -> None:
    if "resources" not in template:
        raise ValueError("A compiled ARM template must declare resources, even when the array is empty.")
    allowed = {name.lower(): rules for name, rules in policy["resourceTypes"].items()}
    storage_count = 0
    diagnostic_count = 0
    workload_region: str | None = None
    any_region = policy.get("approvedRegions") == ANY_REGION
    guards: dict[str, set] = {}
    literal_regions: set[str] = set()

    def inspect(document: dict, parent_type: str = "") -> None:
        nonlocal storage_count, diagnostic_count, workload_region
        if not author_validation and document.get("metadata", {}).get("fbcPurpose") == "author-validation":
            raise ValueError("Author-validation artifacts are not delivery templates.")
        resources = document.get("resources", [])
        if isinstance(resources, dict):
            resources = list(resources.values())
        if not isinstance(resources, list):
            raise ValueError("Policy checking requires an ARM resource array or symbolic-name object.")
        for resource in resources:
            if not isinstance(resource, dict) or not isinstance(resource.get("type"), str):
                raise ValueError("Each policy-checked ARM resource must declare its type.")
            if "copy" in resource:
                raise ValueError("Expand resource copy loops before policy validation; scale cannot be assumed safe.")
            type_options = values(resource["type"], document)
            if len(type_options) != 1 or not isinstance(type_options[0], str):
                raise ValueError("ARM resource types must resolve to one explicit allowed type.")
            resource_type = type_options[0]
            if parent_type and "." not in resource_type.split("/")[0]:
                resource_type = f"{parent_type}/{resource_type}"
            resource_type = resource_type.lower()
            # A module that only points at a resource the base already declares (to scope a role assignment) creates
            # nothing. The declaring template is checked in full, so this reference is not judged as a new resource.
            if resource.get("existing") is True and not set(resource) - {
                "type", "apiVersion", "name", "existing", "condition", "scope", "dependsOn"
            }:
                continue
            if not reference_validation and not author_validation and "tags" in resource:
                for tags in values(resource["tags"], document):
                    if not isinstance(tags, dict) or any(
                        not isinstance(key, str) or key.startswith("[") for key in tags
                    ):
                        raise ValueError("Delivery resource tags must have provable literal names.")
                    forbidden = {name.casefold() for name in policy["deliveryForbiddenTagNames"]}
                    if any(key.casefold() in forbidden for key in tags):
                        raise ValueError("Delivery templates cannot include reference-only SecurityControl tags.")
            if (reference_validation and resource_type == "microsoft.resources/resourcegroups"
                    and document is not template):
                raise ValueError("Only the single root reference resource group may be declared.")
            if reference_validation and any(key in resource for key in ("subscriptionId", "resourceGroup")):
                raise ValueError("Reference resources cannot target another subscription or resource group.")
            if reference_validation and "scope" in resource:
                scope_type = same_group_resource_type(resource["scope"])
                if scope_type not in allowed or scope_type == "microsoft.resources/resourcegroups":
                    raise ValueError("Reference resource scope must target an allowed same-group resource.")
            if resource_type == "microsoft.resources/deployments":
                properties = resource.get("properties", {})
                if (
                    not isinstance(properties, dict) or not isinstance(properties.get("template"), dict)
                    or any(key in properties for key in ("templateLink", "parametersLink"))
                    or any(key in resource for key in ("scope", "subscriptionId", "resourceGroup"))
                ):
                    raise ValueError("Policy checking requires same-scope inline deployments, not external templates.")
                inspect(nested_context(properties["template"], document, properties))
                continue
            if resource_type not in allowed:
                raise ValueError(f"Resource type is not allowed by repository policy: {resource_type}")
            if not author_validation and notices is not None:
                for notice in reference_notices(resource, resource_type):
                    if notice not in notices:
                        notices.append(notice)
            try:
                rules = allowed[resource_type]
                exempt = {name.lower(): skus for name, skus in policy.get("identityExemptSkus", {}).items()}
                if resource_type in exempt and "identity.type" in rules:
                    skus = [sku for raw in field_values(resource, "sku.name", document, optional=True)
                            for sku in values(raw, document)]
                    if skus and all(sku in exempt[resource_type] for sku in skus) and "identity" not in resource:
                        rules = {path: rule for path, rule in rules.items() if path != "identity.type"}
                check_fields(resource, document, rules)
                if "identity.type" in rules:
                    identity_types = field_values(resource, "identity.type", document)
                    if any("UserAssigned" in kind for raw in identity_types for kind in values(raw, document)):
                        for raw in field_values(resource, "identity.userAssignedIdentities", document):
                            if any(not isinstance(item, dict) or not item for item in values(raw, document)):
                                raise ValueError("UserAssigned identity requires explicit nonempty identity attachments.")
                if resource_type == "microsoft.insights/diagnosticsettings":
                    diagnostic_count += 1
                    configuration = policy["diagnosticSettings"]
                    if diagnostic_count > configuration["maximumDeclarations"]:
                        raise ValueError("Only one Container Apps diagnostic setting is allowed per scenario template.")
                    check_diagnostic_settings(resource, document, configuration)
                regional = resource_type.count("/") == 1 and resource_type not in UNLOCATED_TYPES
                locations = field_values(resource, "location", document, optional=not regional)
                for location in locations:
                    if resource_type in GLOBAL_TYPES and location == "global":
                        continue
                    if not policy["approvedRegions"]:
                        raise ValueError("Approved regions are unresolved; an explicit repository policy edit is required.")
                    if any_region:
                        token = region_token(location, document, guards, literal_regions)
                    else:
                        regions = values(location, document)
                        if len(regions) != 1 or regions[0] not in policy["approvedRegions"]:
                            raise ValueError("Resource location is outside the approved region list.")
                        token = regions[0]
                    if workload_region is not None and workload_region != token:
                        raise ValueError("Every regional resource must use one common approved region.")
                    workload_region = token
                if resource_type == "microsoft.storage/storageaccounts":
                    storage_count += 1
                    if storage_count > 1:
                        raise ValueError("Blob and Queues must share one StorageV2 account; a second account is denied.")
                if resource_type == "microsoft.documentdb/databaseaccounts":
                    capabilities = field_values(resource, "properties.capabilities", document, optional=True)
                    serverless = capabilities == [[{"name": "EnableServerless"}]]
                    if not serverless:
                        if capabilities not in ([], [[]]):
                            raise ValueError("Only NoSQL serverless or provisioned throughput is allowed.")
                        check_fields(resource, document, {
                            "properties.capacity.totalThroughputLimit": {
                                "min": 1, "max": policy["cosmosMaxThroughput"],
                            },
                        })
                    for regions in field_values(resource, "properties.locations", document):
                        names = [region.get("locationName") for region in regions]
                        if any_region:
                            names = [region_token(name, document, guards, literal_regions) for name in names]
                        if any(name != workload_region for name in names):
                            raise ValueError("The Cosmos data region must match the common approved region.")
                if resource_type in {
                    "microsoft.documentdb/databaseaccounts/sqldatabases",
                    "microsoft.documentdb/databaseaccounts/sqldatabases/containers",
                }:
                    cap = policy["cosmosMaxThroughput"]
                    for options in field_values(resource, "properties.options", document, optional=True):
                        if "throughput" in options:
                            check_fields(options, document, {"throughput": {"min": 1, "max": cap}})
                        if "autoscaleSettings" in options:
                            check_fields(options, document, {"autoscaleSettings.maxThroughput": {"min": 1, "max": cap}})
                if resource_type == "microsoft.cognitiveservices/accounts/deployments":
                    names = field_values(resource, "properties.model.name", document)
                    pinned = region_data.pinned_model(names[0], document)
                    choices = ([pinned["default"], *pinned.get("regions", {}).values()] if pinned else None)
                    for name in [item.get("name") for item in choices] if choices else values(names[0], document):
                        check_model_name(name, policy)
                    field_values(resource, "sku.capacity", document)
                if resource_type in {"microsoft.app/containerapps", "microsoft.app/jobs"}:
                    for path in ("properties.template.containers", "properties.template.initContainers"):
                        for raw in field_values(resource, path, document, optional="initContainers" in path):
                            for containers in values(raw, document):
                                for container in containers:
                                    check_fields(container, document, {
                                        "resources.cpu": {"in": [0.25, 0.5]},
                                        "resources.memory": {"in": ["0.5Gi", "1Gi"]},
                                    })
                                    if "gpu" in container["resources"]:
                                        raise ValueError("Container GPUs are not allowed.")
                                    cpus = field_values(container, "resources.cpu", document)
                                    memory = field_values(container, "resources.memory", document)
                                    for cpu, size in itertools.product(
                                        values(cpus[0], document), values(memory[0], document),
                                    ):
                                        if (cpu, size) not in {(0.25, "0.5Gi"), (0.5, "1Gi")}:
                                            raise ValueError("Container CPU/memory must match an allowed configuration.")
                if resource_type == "microsoft.app/jobs":
                    triggers = field_values(resource, "properties.configuration.triggerType", document)
                    for trigger in values(triggers[0], document):
                        if trigger not in {"Manual", "Schedule", "Event"}:
                            raise ValueError("Container job trigger type must be explicit.")
                        config = f"properties.configuration.{trigger.lower()}TriggerConfig"
                        check_fields(resource, document, {f"{config}.parallelism": {"min": 1, "max": 3}})
                        if trigger == "Event":
                            check_fields(resource, document, {
                                f"{config}.scale.maxExecutions": {"min": 0, "max": 3},
                            })
                            parallelism = field_values(resource, f"{config}.parallelism", document)
                            executions = field_values(resource, f"{config}.scale.maxExecutions", document)
                            if any(
                                workers * runs > 3 for workers, runs in itertools.product(
                                    values(parallelism[0], document), values(executions[0], document),
                                )
                            ):
                                raise ValueError("Container job concurrent replica count must not exceed 3.")
            except ValueError as error:
                raise ValueError(f"{resource_type}: {error}") from error
            children = {**document, "resources": resource.get("resources", [])}
            if isinstance(document, TemplateContext):
                children = TemplateContext(children, document.bindings, document.parent)
            inspect(children, resource_type)

    inspect(template)
    if any_region:
        check_blocked_regions(template, {workload_region} - {None}, guards, literal_regions)


def validate_application_insights_inventory(inventory: dict, *, reference: bool = False) -> None:
    """Check the live footprint in its deployment mode, without permitting alert declarations or writes."""
    policy = load_policy()
    configuration = policy["applicationInsights"]
    generated = configuration["providerManagedResourceTypes"]
    allowed = {"Microsoft.Insights/components": policy["resourceTypes"]["Microsoft.Insights/components"], **generated}
    resources = inventory.get("resources")
    if (not isinstance(resources, list) or not resources
            or any(not isinstance(item, dict) for item in resources)):
        raise ValueError("Application Insights inventory needs a nonempty resource array from actual resource reads.")
    effective = {**policy, "resourceTypes": allowed}
    policy_resources = [
        {**resource, "location": "global"}
        if isinstance(resource.get("location"), str) and resource["location"].lower() == "global"
        else resource
        for resource in resources
    ]
    _validate_template({"resources": policy_resources}, effective,
                       author_validation=False, reference_validation=reference)
    records = {}
    subscription = None
    component_group = None
    components = {}
    groups = {}
    rules = []
    for resource in resources:
        if any(key in resource for key in ("resources", "condition", "copy")):
            raise ValueError("Application Insights inventory must be flat actual resources, not deployment declarations.")
        resource_type = resource["type"].lower()
        identifier = resource.get("id")
        match = re.fullmatch(
            r"/subscriptions/([^/]+)/resourceGroups/([^/]+)/providers/([^/]+)/([^/]+)/([^/]+)",
            identifier, re.IGNORECASE,
        ) if isinstance(identifier, str) else None
        if (not match or f"{match[3]}/{match[4]}".lower() != resource_type
                or not isinstance(resource.get("name"), str) or match[5].lower() != resource["name"].lower()):
            raise ValueError("Application Insights inventory requires literal matching resource IDs, names and types.")
        if subscription is not None and subscription != match[1].lower():
            raise ValueError("Application Insights inventory cannot span subscriptions.")
        subscription = match[1].lower()
        key = identifier.lower()
        if key in records:
            raise ValueError("Application Insights inventory contains duplicate resource IDs.")
        records[key] = (resource, match[2].lower())
        if resource_type == "microsoft.insights/components":
            workspace = resource["properties"]["WorkspaceResourceId"]
            workspace_match = re.fullmatch(
                r"/subscriptions/([^/]+)/resourceGroups/[^/]+/providers/Microsoft.OperationalInsights/workspaces/[^/]+",
                workspace, re.IGNORECASE,
            ) if isinstance(workspace, str) else None
            if not workspace_match or workspace_match[1].lower() != subscription:
                raise ValueError("Application Insights inventory needs a literal same-subscription workspace ID.")
            if component_group is not None and component_group != match[2].lower():
                raise ValueError("Application Insights components must belong to one scenario resource group.")
            component_group = match[2].lower()
            components[key] = resource
        elif resource_type == "microsoft.insights/actiongroups":
            groups[key] = resource
        else:
            rules.append(resource)
    if not components or not groups or len(groups) > configuration["maximumActionGroups"]:
        raise ValueError("Inventory needs scenario Application Insights components and one associated default action group.")
    for group in groups.values():
        properties = group["properties"]
        receivers = properties.get("armRoleReceivers")
        if (not isinstance(receivers, list) or not receivers
                or len(receivers) > len(configuration["allowedArmRoleIds"])):
            raise ValueError("Default action group must use only bounded Monitoring Reader/Contributor role receivers.")
        roles = set()
        for receiver in receivers:
            if (not isinstance(receiver, dict) or receiver.get("roleId") not in configuration["allowedArmRoleIds"]
                    or set(receiver) - {"name", "roleId", "useCommonAlertSchema"}
                    or not isinstance(receiver.get("name"), str) or not receiver["name"].strip()
                    or ("useCommonAlertSchema" in receiver and type(receiver["useCommonAlertSchema"]) is not bool)):
                raise ValueError("Default action group contains an unapproved ARM role receiver.")
            if receiver["roleId"] in roles:
                raise ValueError("Default action group contains duplicate ARM role receivers.")
            roles.add(receiver["roleId"])
        for name, value in properties.items():
            if name not in {"groupShortName", "enabled", "armRoleReceivers"} and value != []:
                raise ValueError("Custom action-group notification channels are not allowed.")
    counts = {identifier: 0 for identifier in components}
    used_groups = set()
    for rule in rules:
        properties = rule["properties"]
        scopes = properties["scope"]
        group_ids = properties["actionGroups"]["groupIds"]
        if (not isinstance(scopes[0], str) or scopes[0].lower() not in components
                or not isinstance(group_ids[0], str) or group_ids[0].lower() not in groups):
            raise ValueError("Failure Anomalies must target an inventoried scenario component and its default action group.")
        component = scopes[0].lower()
        if records[rule["id"].lower()][1] != records[component][1]:
            raise ValueError("Failure Anomalies must remain in its component's resource group.")
        if (rule["name"] != f"Failure Anomalies - {components[component]['name']}"
                or not isinstance(rule["location"], str) or rule["location"].lower() != "global"):
            raise ValueError("Only the global default Failure Anomalies rule for the component is allowed.")
        if properties["detector"].get("parameters") not in (None, {}):
            raise ValueError("Custom Failure Anomalies detector parameters are not allowed.")
        if any(name != "groupIds" and value not in (None, "") for name, value in properties["actionGroups"].items()):
            raise ValueError("Custom Failure Anomalies notification payloads are not allowed.")
        counts[component] += 1
        if counts[component] > configuration["maximumRulesPerComponent"]:
            raise ValueError("Only one Failure Anomalies rule per Application Insights component is allowed.")
        used_groups.add(group_ids[0].lower())
    if any(count != 1 for count in counts.values()) or used_groups != set(groups):
        raise ValueError("Inventory must include each component's default Failure Anomalies rule and no unrelated group.")


def validate_author_validation_template(template: dict) -> None:
    """Validate the shared author-only capability, never a delivery-policy override."""
    policy = load_policy()
    configuration = policy["authorValidation"]
    metadata = template.get("metadata", {})
    if metadata.get("fbcPurpose") != configuration["purpose"] or metadata.get("notForDelivery") is not True:
        raise ValueError("Author validation requires explicit purpose and notForDelivery metadata.")
    resources = template.get("resources")
    if not isinstance(resources, list) or any("resources" in item for item in resources):
        raise ValueError("Author validation requires a flat, explicitly bounded resource array.")
    limits = {name.lower(): limit for name, limit in configuration["maximumDeclarations"].items()}
    counts: dict[str, int] = {}
    for resource in resources:
        resource_type = resource.get("type", "").lower()
        if resource_type not in limits:
            raise ValueError(f"Resource type is not allowed in author validation: {resource_type}")
        counts[resource_type] = counts.get(resource_type, 0) + 1
        if counts[resource_type] > limits[resource_type]:
            raise ValueError(f"Author-validation declaration limit exceeded: {resource_type}")
        if resource_type == "microsoft.network/virtualnetworks":
            properties = resource.get("properties", {})
            prefixes = properties.get("addressSpace", {}).get("addressPrefixes", [])
            if len(prefixes) != 1:
                raise ValueError("Author VNet requires one literal private IPv4 address space.")
            network = ipaddress.IPv4Network(prefixes[0])
            private_ranges = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")
            if network.prefixlen < 24 or not any(network.subnet_of(ipaddress.IPv4Network(item)) for item in private_ranges):
                raise ValueError("Author VNet must be private and no larger than /24.")
            subnets = properties.get("subnets", [])
            if len(subnets) != 2:
                raise ValueError("Author VNet requires exactly two separate subnets.")
            ranges = [ipaddress.IPv4Network(item["properties"]["addressPrefix"]) for item in subnets]
            if any(not item.subnet_of(network) for item in ranges) or ranges[0].overlaps(ranges[1]):
                raise ValueError("Author subnet ranges must be contained and nonoverlapping.")
            delegated = [
                (item, address) for item, address in zip(subnets, ranges)
                if item["properties"].get("delegations")
            ]
            if len(delegated) != 1 or delegated[0][1].prefixlen > 27:
                raise ValueError("Exactly one Container Apps subnet of at least /27 is required.")
            delegation = delegated[0][0]["properties"]["delegations"]
            if len(delegation) != 1 or delegation[0]["properties"]["serviceName"] != "Microsoft.App/environments":
                raise ValueError("Only the Container Apps environment delegation is permitted.")
        if resource_type == "microsoft.app/jobs":
            check_fields(resource, template, {
                "properties.configuration.triggerType": {"in": ["Manual"]},
                "properties.configuration.manualTriggerConfig.parallelism": {"in": [1]},
                "properties.configuration.manualTriggerConfig.replicaCompletionCount": {"in": [1]},
                "properties.configuration.replicaRetryLimit": {"in": [0]},
                "properties.configuration.replicaTimeout": {"min": 1, "max": 600},
            })
        if resource_type == "microsoft.authorization/roleassignments":
            role = values(resource.get("properties", {}).get("roleDefinitionId"), template)
            if len(role) != 1 or not isinstance(role[0], str) or role[0].rsplit("/", 1)[-1] not in configuration["setupRoleIds"]:
                raise ValueError("Author role assignment must use an explicitly permitted service role.")
            if not resource.get("scope"):
                raise ValueError("Author service roles require an explicit resource scope, never group/subscription scope.")
            scope = resource["scope"]
            scoped_types = ("microsoft.storage/storageaccounts", "microsoft.containerregistry/registries",
                            "microsoft.cognitiveservices/accounts")
            expression = re.fullmatch(r"\[resourceId\('([^']+)'(?:,\s*'[^']+')+\)\]", scope, re.IGNORECASE) if isinstance(scope, str) else None
            literal = isinstance(scope, str) and re.fullmatch(
                r"/subscriptions/[^/]+/resourceGroups/[^/]+/providers/Microsoft\.[^/]+/[^/]+/.+", scope, re.IGNORECASE,
            )
            target = expression[1].lower() if expression else scope.lower() if literal else ""
            if not any(target.startswith(item) or f"/providers/{item}/" in target for item in scoped_types):
                raise ValueError("Author service roles must target an approved data-service resource.")
    effective = {**policy, "resourceTypes": {**policy["resourceTypes"], **configuration["resourceTypes"]}}
    _validate_template(template, effective, author_validation=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path, help="Compiled ARM JSON, including inline modules.")
    parser.add_argument("--reference", action="store_true",
                        help="Validate a reference deployment, including its bounded subscription wrapper.")
    parser.add_argument("--application-insights-inventory", type=Path,
                        help="JSON with actual Application Insights, default alert and action-group resource reads.")
    args = parser.parse_args()
    try:
        template = json.loads(args.template.read_text(encoding="utf-8-sig"))
        if not isinstance(template, dict):
            raise ValueError("The compiled ARM template must be an object.")
        notices: list[str] = []
        if args.reference:
            validate_reference_template(template, notices=notices)
        else:
            validate_template(template, notices=notices)
        if args.application_insights_inventory:
            inventory = json.loads(args.application_insights_inventory.read_text(encoding="utf-8-sig"))
            if not isinstance(inventory, dict):
                raise ValueError("Application Insights inventory must be an object.")
            validate_application_insights_inventory(inventory, reference=args.reference)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Resource policy blocked: {error}\n")
    print("Resource policy: passed for the checked ARM types, SKUs and configuration bounds.")
    if args.application_insights_inventory:
        print("Application Insights provider-managed inventory: passed for the supplied resource records.")
    for notice in notices:
        print(f"Resource policy warning: {notice}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
