"""Rebuild the allowed-resource policy from the FBC workbook; print a diff for approval.

Running this is explicit policy maintenance. Owner security rules and exclusions below are
applied on top of the workbook's resource types, SKU rules and model rules.

    python scripts\\sync_resource_policy.py <workbook.xlsx>           # show the diff only
    python scripts\\sync_resource_policy.py <workbook.xlsx> --write   # apply after review
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

import resource_policy

ALLOWED_STATUSES = {"Already listed", "Already listed (shorthand)", "Add"}

# Owner decisions that override the workbook. "Decide" rows stay denied until a policy edit.
EXCLUDED_TYPES = {
    "Microsoft.AnalysisServices/servers": "Owner decision: denied.",
    "Microsoft.ServiceFabric/managedClusters": "Owner decision: denied; use Container Apps.",
    "Microsoft.MachineLearningServices/workspaces": "Owner decision: denied; use Agent Framework workflows.",
    "Microsoft.SaaS/resources": "Workbook 'Decide': partner Marketplace models not approved.",
    "Microsoft.MarketplaceOrdering/agreements": "Workbook 'Decide': Marketplace terms not approved.",
    "Microsoft.Web/connectionGateways": "Workbook 'Decide': on-premises gateway not approved.",
    "Microsoft.Logic/integrationAccounts": "Workbook 'Decide': integration accounts not approved.",
    "Microsoft.KeyVault/vaults/accessPolicies": "Vaults require RBAC authorization.",
    "Microsoft.Resources/resourceGroups": "Only the reviewed reference wrapper may declare one group.",
}
# Allowed by Azure Policy for services to create on their own; builder templates never declare them.
PROVIDER_CREATED_TYPES = [
    "Microsoft.Resources/deployments",
    "Microsoft.Insights/actionGroups",
    "Microsoft.AlertsManagement/smartDetectorAlertRules",
    "Microsoft.Web/sites/basicPublishingCredentialsPolicies",
]
EXTRA_TYPES = [
    "Microsoft.Automation/automationAccounts/runbooks",
    "Microsoft.Automation/automationAccounts/schedules",
    "Microsoft.Automation/automationAccounts/webhooks",
]
IDENTITY = {"identity.type": {"in": ["SystemAssigned", "UserAssigned", "SystemAssigned, UserAssigned"]}}
IDENTITY_TYPES = {
    "Microsoft.ApiManagement/service",
    "Microsoft.App/containerApps",
    "Microsoft.App/jobs",
    "Microsoft.App/managedEnvironments",
    "Microsoft.App/sessionPools",
    "Microsoft.Automation/automationAccounts",
    "Microsoft.CognitiveServices/accounts",
    "Microsoft.CognitiveServices/accounts/projects",
    "Microsoft.Communication/communicationServices",
    "Microsoft.ContainerRegistry/registries",
    "Microsoft.DocumentDB/databaseAccounts",
    "Microsoft.EventGrid/namespaces",
    "Microsoft.EventGrid/systemTopics",
    "Microsoft.EventGrid/topics",
    "Microsoft.Logic/workflows",
    "Microsoft.OperationalInsights/workspaces",
    "Microsoft.Search/searchServices",
    "Microsoft.ServiceBus/namespaces",
    "Microsoft.SignalRService/signalR",
    "Microsoft.SignalRService/webPubSub",
    "Microsoft.Storage/storageAccounts",
    "Microsoft.Web/sites",
    "Microsoft.Web/staticSites",
}
# Tiers that cannot hold a managed identity; declare one whenever the chosen tier supports it.
IDENTITY_EXEMPT_SKUS = {
    "Microsoft.Web/staticSites": ["Free"],
}
SECURITY_RULES = {
    "Microsoft.Storage/storageAccounts": {
        "properties.accessTier": {"in": ["Hot"], "optional": True},
        "properties.minimumTlsVersion": {"in": ["TLS1_2", "TLS1_3"]},
    },
    "Microsoft.App/containerApps": {
        "properties.template.containers.*.resources.cpu": {"in": [0.25, 0.5]},
        "properties.template.containers.*.resources.memory": {"in": ["0.5Gi", "1Gi"]},
        "properties.template.scale.minReplicas": {"min": 0, "max": 1, "optional": True},
        "properties.template.scale.maxReplicas": {"min": 0, "max": 3},
    },
    "Microsoft.App/jobs": {
        "properties.template.containers.*.resources.cpu": {"in": [0.25, 0.5]},
        "properties.template.containers.*.resources.memory": {"in": ["0.5Gi", "1Gi"]},
    },
    "Microsoft.BotService/botServices": {
        "properties.msaAppType": {"in": ["SingleTenant", "UserAssignedMSI"]},
    },
    "Microsoft.Communication/communicationServices": {
        "identity.type": {"in": ["SystemAssigned", "UserAssigned", "SystemAssigned,UserAssigned"]},
    },
    "Microsoft.Communication/emailServices/domains": {
        "properties.domainManagement": {"in": ["AzureManaged"]},
    },
    "Microsoft.ServiceBus/namespaces": {"sku.tier": {"in": ["Basic", "Standard"], "optional": True}},
    "Microsoft.DocumentDB/databaseAccounts": {
        "kind": {"in": ["GlobalDocumentDB"]},
        "properties.locations": {"length": 1},
        "properties.enableMultipleWriteLocations": {"in": [False], "optional": True},
    },
    "Microsoft.Insights/components": {"properties.WorkspaceResourceId": {"nonempty": True}},
    "Microsoft.Insights/diagnosticSettings": {
        "properties.workspaceId": {"nonempty": True},
        "properties.logAnalyticsDestinationType": {"in": ["Dedicated"]},
        "properties.logs": {"length": 2},
        "properties.logs.*.enabled": {"in": [True]},
        "properties.logs.*.category": {"in": ["ContainerAppConsoleLogs", "ContainerAppSystemLogs"]},
    },
    "Microsoft.KeyVault/vaults": {
        "properties.enableRbacAuthorization": {"in": [True]},
        "properties.softDeleteRetentionInDays": {"in": [7]},
        "properties.enablePurgeProtection": {"in": [False]},
    },
    "Microsoft.OperationalInsights/workspaces": {
        "identity.type": {"in": ["SystemAssigned", "UserAssigned"]},
        "properties.retentionInDays": {"in": [30]},
    },
    "Microsoft.Web/sites": {
        "properties.functionAppConfig.scaleAndConcurrency.instanceMemoryMB": {"in": [512, 2048], "optional": True},
    },
}
SKU_PATHS = {
    "Microsoft.Automation/automationAccounts": "properties.sku.name",
    "Microsoft.KeyVault/vaults": "properties.sku.name",
    "Microsoft.OperationalInsights/workspaces": "properties.sku.name",
}
SERVICE_IDS = [
    "foundry", "cosmos-db", "ai-search", "storage", "container-apps", "functions", "key-vault",
    "managed-identity", "service-bus", "monitor", "event-grid", "automation", "container-registry",
    "communication-email", "logic-apps", "app-service", "static-web-apps", "api-management", "bot-service",
    "signalr", "web-pubsub", "bing-grounding", "playwright",
]
DEFAULT_MODEL_DEPLOYMENTS = [
    {"name": "newest full GPT (scripts/default_model.py)", "sku": "GlobalStandard", "capacity": 50},
    {"name": "text-embedding-3-small", "version": "1", "sku": "GlobalStandard", "capacity": 10},
]


def _rows(workbook, sheet: str) -> list[list[str]]:
    if sheet not in workbook.sheetnames:
        raise ValueError(f"Workbook is missing the '{sheet}' sheet.")
    rows = []
    for row in workbook[sheet].iter_rows(values_only=True):
        cells = ["" if value is None else str(value).strip() for value in row]
        if cells and cells[0].isdigit():
            rows.append(cells)
    if not rows:
        raise ValueError(f"The '{sheet}' sheet has no numbered rows.")
    return rows


def read_workbook(path: Path) -> dict:
    import openpyxl

    workbook = openpyxl.load_workbook(path, data_only=True, read_only=True)
    try:
        types = {row[2]: row[5] for row in _rows(workbook, "Policy Types")}
        skus = [(row[2], row[3], row[4], row[5]) for row in _rows(workbook, "SKU Rules")]
        models = [(row[1], row[3]) for row in _rows(workbook, "Model Rules")]
    finally:
        workbook.close()
    return {"types": types, "skus": skus, "models": models}


def allowed_values(text: str) -> list[str]:
    """Parse the workbook's allowed-values cell, including 'All (...)' and ranges such as D4–D32."""
    inner = re.match(r"All\s*(?:capacities\s*)?\((.*)\)", text)
    text = inner[1] if inner else re.sub(r"\(.*?\)", "", text)
    values: list[str] = []
    for item in (part.strip() for part in text.split(",")):
        span = re.fullmatch(r"([A-Z])(\d+)\s*[–-]\s*\1(\d+)", item)
        if span:
            low, high = int(span[2]), int(span[3])
            size = low
            while size <= high:
                values.append(f"{span[1]}{size}")
                size *= 2
        elif item:
            values.append(item)
    if not values or any(" " in value for value in values):
        raise ValueError(f"Cannot parse SKU allowed values: {text!r}")
    return values


def sku_rules(rows: list[tuple[str, str, str, str]]) -> tuple[dict, int]:
    rules: dict[str, dict] = {}
    cosmos_cap = 0

    def add(resource_type: str, path: str, values: list) -> None:
        current = rules.setdefault(resource_type, {}).setdefault(path, {"in": []})
        current["in"] += [value for value in values if value not in current["in"]]

    for resource_type, field, tiers, allowed in rows:
        if not resource_type.startswith("Microsoft."):
            continue
        if resource_type in EXCLUDED_TYPES or resource_type == "Microsoft.Bing/accounts":
            continue
        if resource_type == "Microsoft.DocumentDB/databaseAccounts":
            cap = re.search(r"up to ([\d,]+) RU/s", allowed)
            if not cap:
                raise ValueError("Cosmos DB rule must state the maximum RU/s.")
            cosmos_cap = int(cap[1].replace(",", ""))
        elif "replicaCount" in field:
            count = sorted({int(number) for number in re.findall(r"\d+", allowed)})
            rules.setdefault(resource_type, {}).update({
                "properties.replicaCount": {"in": count}, "properties.partitionCount": {"in": count},
            })
        elif field.endswith("sku.capacity"):
            span = re.search(r"(\d+)\s*[–-]\s*(\d+)", allowed)
            rule = {"min": int(span[1]), "max": int(span[2])} if span else {"min": 1}
            if resource_type == "Microsoft.EventGrid/namespaces":
                rule["optional"] = True
            rules.setdefault(resource_type, {})["sku.capacity"] = rule
        elif "workloadProfileType" in field:
            values = []
            for value in allowed_values(allowed):
                values += ["Flexible", "Flex"] if value == "Flexible" else [value]
            rules.setdefault(resource_type, {})["properties.workloadProfiles.*.workloadProfileType"] = {
                "in": values, "optional": True,
            }
        else:
            path = SKU_PATHS.get(resource_type, "sku.name")
            values = allowed_values(allowed)
            if resource_type in {"Microsoft.SignalRService/signalR", "Microsoft.SignalRService/webPubSub"}:
                values = [sku for sku in allowed_values(tiers) if sku.split("_")[0] in values]
            add(resource_type, path, values)
    if not cosmos_cap:
        raise ValueError("The SKU Rules sheet must include the Cosmos DB throughput cap.")
    for resource_type in ("Microsoft.EventGrid/topics",):
        if resource_type in rules:
            rules[resource_type]["sku.name"]["optional"] = True
    return rules, cosmos_cap


def build_policy(current: dict, workbook: dict, source: str) -> dict:
    allowed = [name for name, status in workbook["types"].items()
               if status in ALLOWED_STATUSES and name not in EXCLUDED_TYPES
               and name not in PROVIDER_CREATED_TYPES and not name.startswith("Microsoft.Network/")]
    allowed += [name for name in EXTRA_TYPES if name not in allowed]
    skus, cosmos_cap = sku_rules(workbook["skus"])
    resource_types = {}
    for name in allowed:
        rules = dict(IDENTITY) if name in IDENTITY_TYPES else {}
        rules.update(SECURITY_RULES.get(name, {}))
        rules.update(skus.get(name, {}))
        resource_types[name] = rules
    patterns = {"Allowed": [], "Excluded": []}
    for decision, cell in workbook["models"]:
        key = "Allowed" if decision == "Allowed" else "Excluded"
        patterns[key] += [item.strip().lower() for item in re.split(r"[;,]", cell)
                          if item.strip() and item.strip() != "everything else"]
    if not patterns["Allowed"]:
        raise ValueError("The Model Rules sheet has no allowed model patterns.")
    replaced = {"models", "maxModelTpm", "modelCapacityTpm", "cosmosAutoscaleMaxThroughput"}
    policy = {key: value for key, value in current.items() if key not in replaced}
    policy.update({
        "source": source,
        "cosmosMaxThroughput": cosmos_cap,
        "allowedModelPatterns": patterns["Allowed"],
        "excludedModelPatterns": patterns["Excluded"],
        "defaultModelDeployments": DEFAULT_MODEL_DEPLOYMENTS,
        "serviceIds": SERVICE_IDS,
        "identityExemptSkus": IDENTITY_EXEMPT_SKUS,
        "excludedTypes": EXCLUDED_TYPES,
        "providerCreatedTypes": PROVIDER_CREATED_TYPES,
        "resourceTypes": resource_types,
    })
    return policy


def render(value: object, depth: int = 0) -> str:
    """Keep short objects on one line so reviewers can read the policy diff."""
    inline = json.dumps(value, ensure_ascii=False)
    if depth >= 2 and len(inline) + 2 * depth <= 110:
        return inline
    pad, inner = "  " * depth, "  " * (depth + 1)
    if isinstance(value, dict) and value:
        body = ",\n".join(f"{inner}{json.dumps(key)}: {render(item, depth + 1)}" for key, item in value.items())
        return f"{{\n{body}\n{pad}}}"
    if isinstance(value, list) and value and len(inline) + 2 * depth > 110:
        body = ",\n".join(inner + render(item, depth + 1) for item in value)
        return f"[\n{body}\n{pad}]"
    return inline


def differences(current: dict, updated: dict) -> list[str]:
    lines = []
    old_types, new_types = current.get("resourceTypes", {}), updated["resourceTypes"]
    lines += [f"+ type {name}" for name in new_types if name not in old_types]
    lines += [f"- type {name}" for name in old_types if name not in new_types]
    for name in (name for name in new_types if name in old_types):
        for field in sorted(set(old_types[name]) | set(new_types[name])):
            before, after = old_types[name].get(field), new_types[name].get(field)
            if before != after:
                lines.append(f"~ {name} {field}: {json.dumps(before)} -> {json.dumps(after)}")
    for key in sorted((set(current) | set(updated)) - {"resourceTypes", "source"}):
        if current.get(key) != updated.get(key):
            lines.append(f"~ {key}: {json.dumps(current.get(key))[:200]} -> {json.dumps(updated.get(key))[:200]}")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("workbook", type=Path)
    parser.add_argument("--write", action="store_true", help="Apply the reviewed changes.")
    args = parser.parse_args()
    try:
        workbook = read_workbook(args.workbook)
        current = resource_policy.load_policy()
        digest = hashlib.sha256(args.workbook.read_bytes()).hexdigest()[:12]
        updated = build_policy(current, workbook, f"{args.workbook.name} sha256:{digest}; owner overrides in "
                                                  "scripts/sync_resource_policy.py")
    except (OSError, ValueError, KeyError) as error:
        print(f"Policy sync failed: {error}", file=sys.stderr)
        return 1
    changes = differences(current, updated)
    print("\n".join(changes) if changes else "The repository policy already matches the workbook.")
    print(f"\n{len(changes)} change(s); {len(updated['resourceTypes'])} allowed resource types.")
    if args.write and (changes or current.get("source") != updated["source"]):
        resource_policy.POLICY_PATH.write_text(render(updated) + "\n", encoding="utf-8")
        print(f"Wrote {resource_policy.POLICY_PATH}. Update allowed-azure-resources.md to match.")
    elif changes:
        print("Review the diff, then rerun with --write to apply.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
