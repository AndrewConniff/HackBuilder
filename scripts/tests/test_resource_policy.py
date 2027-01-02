"""Verify resource allowlisting, bounded parameters and deny-by-default policy checks."""

from __future__ import annotations

import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import resource_policy as policy


def storage() -> dict:
    return {
        "type": "Microsoft.Storage/storageAccounts", "location": "eastus",
        "identity": {"type": "SystemAssigned"},
        "kind": "StorageV2", "sku": {"name": "Standard_LRS"},
        "properties": {"accessTier": "Hot", "minimumTlsVersion": "TLS1_2"},
    }


def app() -> dict:
    return {
        "type": "Microsoft.App/containerApps", "location": "eastus",
        "identity": {"type": "SystemAssigned"},
        "properties": {"template": {
            "containers": [{"resources": {"cpu": 0.5, "memory": "1Gi"}}],
            "scale": {"minReplicas": 0, "maxReplicas": 3},
        }},
    }


def diagnostics() -> dict:
    return {
        "type": "Microsoft.Insights/diagnosticSettings", "name": "platform-logs",
        "scope": "[resourceId('Microsoft.App/managedEnvironments', variables('environmentName'))]",
        "properties": {
            "workspaceId": "[resourceId('Microsoft.OperationalInsights/workspaces', 'scenario-logs')]",
            "logAnalyticsDestinationType": "Dedicated",
            "logs": [
                {"category": "ContainerAppConsoleLogs", "enabled": True},
                {"category": "ContainerAppSystemLogs", "enabled": True},
            ],
            "metrics": [{"category": "AllMetrics", "enabled": True}],
        },
    }


def subscription_reference() -> dict:
    name = "[parameters('resourceGroupName')]"
    return {
        "$schema": "https://schema.management.azure.com/schemas/2018-05-01/subscriptionDeploymentTemplate.json#",
        "parameters": {"resourceGroupName": {"type": "string"}},
        "resources": [
            {"type": "Microsoft.Resources/resourceGroups", "name": name, "location": "eastus",
             "tags": {"SecurityControl": "Ignore"}},
            {
                "type": "Microsoft.Resources/deployments", "name": "workload", "resourceGroup": name,
                "dependsOn": ["[subscriptionResourceId('Microsoft.Resources/resourceGroups', "
                              "parameters('resourceGroupName'))]"],
                "properties": {
                    "expressionEvaluationOptions": {"scope": "inner"}, "mode": "Incremental",
                    "template": {
                        "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
                        "resources": [storage()],
                    },
                },
            },
        ],
    }


class ResourcePolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.policy = policy.load_policy()
        self.policy["approvedRegions"] = ["eastus", "westus"]
        override = patch.object(policy, "load_policy", return_value=self.policy)
        override.start()
        self.addCleanup(override.stop)

    def test_a_reference_to_an_existing_resource_creates_nothing_but_any_real_declaration_is_still_checked(self) -> None:
        pointer = {"type": "Microsoft.Storage/storageAccounts", "apiVersion": "2025-06-01", "name": "st", "existing": True}
        policy.validate_template({"resources": [pointer]})
        with self.assertRaisesRegex(ValueError, "identity|Identity"):
            policy.validate_template({"resources": [{**pointer, "sku": {"name": "Standard_LRS"}}]})
        with self.assertRaisesRegex(ValueError, "not allowed"):
            policy.validate_template({"resources": [{**pointer, "type": "Microsoft.Network/virtualNetworks", "existing": False}]})

    def test_managed_identity_is_explicit_and_user_assigned_identity_is_attached(self) -> None:
        resource = storage()
        template = {"resources": [resource]}
        policy.validate_template(template)
        for identity in (None, {}, {"type": "None"}, {"type": "UserAssigned", "userAssignedIdentities": {}}):
            with self.subTest(identity=identity):
                if identity is None:
                    resource.pop("identity", None)
                else:
                    resource["identity"] = identity
                with self.assertRaisesRegex(ValueError, "identity|Identity"):
                    policy.validate_template(template)
        resource["identity"] = {
            "type": "UserAssigned",
            "userAssignedIdentities": {"[resourceId('Microsoft.ManagedIdentity/userAssignedIdentities', 'app')]": {}},
        }
        policy.validate_template(template)

    def test_external_learner_access_does_not_authorize_builder_role_assignments(self) -> None:
        access = self.policy["learnerAccess"]
        self.assertTrue(access["externalManagementAllowed"])
        self.assertTrue(access["verifyEffectiveAccessBeforeLearnerUse"])
        self.assertFalse(access["externalGrantsAuthorizeBuilderChanges"])
        self.assertTrue(access["builderAssignmentsRemainRestricted"])

        template = {
            "metadata": {"fbcPurpose": "author-validation", "notForDelivery": True,
                         "learnerAccess": "externally-managed"},
            "resources": [{
                "type": "Microsoft.Authorization/roleAssignments",
                "scope": "/subscriptions/fixture/resourceGroups/test/providers/Microsoft.Storage/storageAccounts/test",
                "properties": {
                    "roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/"
                                        "8e3af657-a8ff-443c-a75c-2fe8c4bcb635",
                },
            }],
        }
        with self.assertRaisesRegex(ValueError, "service role"):
            policy.validate_author_validation_template(template)
        with self.assertRaisesRegex(ValueError, "not delivery"):
            policy.validate_template(template)

    def test_subscription_reference_accepts_one_group_and_inline_workload_only_in_reference_mode(self) -> None:
        template = subscription_reference()
        policy.validate_reference_template(template)
        with self.assertRaisesRegex(ValueError, "reference-only"):
            policy.validate_template(template)
        group, module = template["resources"]
        group["tags"]["Environment"] = "existing"
        policy.validate_reference_template(template)
        group["name"] = module["resourceGroup"] = "rg-reference"
        module["dependsOn"] = ["[subscriptionResourceId('Microsoft.Resources/resourceGroups', 'rg-reference')]"]
        policy.validate_reference_template(template)

    def test_subscription_reference_rejects_wrapper_scope_and_execution_escapes(self) -> None:
        for change in (
            "extra-group", "extra-resource", "other-group", "other-subscription", "group-condition", "group-tags",
            "missing-group-tags", "group-tag-expression",
            "module-condition", "module-copy", "missing-dependency", "external-template", "complete-mode",
            "outer-scope", "wrong-child-schema", "expression-name",
        ):
            template = subscription_reference()
            group, module = template["resources"]
            if change == "extra-group":
                template["resources"].append(copy.deepcopy(group))
            elif change == "extra-resource":
                template["resources"].append(storage())
            elif change == "other-group":
                module["resourceGroup"] = "different"
            elif change == "other-subscription":
                module["subscriptionId"] = "different"
            elif change == "group-condition":
                group["condition"] = True
            elif change == "group-tags":
                group["tags"] = {"unexpected": "value"}
            elif change == "missing-group-tags":
                del group["tags"]
            elif change == "group-tag-expression":
                group["tags"] = "[parameters('tags')]"
            elif change == "module-condition":
                module["condition"] = True
            elif change == "module-copy":
                module["copy"] = {"name": "repeat", "count": 2}
            elif change == "missing-dependency":
                module["dependsOn"] = []
            elif change == "external-template":
                module["properties"]["templateLink"] = {"uri": "example"}
            elif change == "complete-mode":
                module["properties"]["mode"] = "Complete"
            elif change == "outer-scope":
                module["properties"]["expressionEvaluationOptions"]["scope"] = "outer"
            elif change == "wrong-child-schema":
                module["properties"]["template"]["$schema"] = template["$schema"]
            else:
                group["name"] = module["resourceGroup"] = "[variables('resourceGroupName')]"
            with self.subTest(change=change), self.assertRaises(ValueError):
                policy.validate_reference_template(template)

    def test_delivery_rejects_reference_tags_but_reference_allows_them(self) -> None:
        template = {"resources": [{**storage(), "tags": {"securitycontrol": "Ignore"}}]}
        with self.assertRaisesRegex(ValueError, "reference-only"):
            policy.validate_template(template)
        policy.validate_reference_template(template)
        template["resources"][0]["tags"] = {"Environment": "test"}
        policy.validate_template(template)
        template["resources"][0]["tags"] = "[parameters('tags')]"
        template["parameters"] = {"tags": {"type": "object"}}
        with self.assertRaises(ValueError):
            policy.validate_template(template)
        nested = {
            "resources": [{
                "type": "Microsoft.Resources/deployments",
                "properties": {"expressionEvaluationOptions": {"scope": "inner"}, "template": {
                    "variables": {"tags": {"SecurityControl": "Ignore"}},
                    "resources": [{**storage(), "tags": "[variables('tags')]"}],
                }},
            }],
        }
        with self.assertRaisesRegex(ValueError, "reference-only"):
            policy.validate_template(nested)

    def test_subscription_reference_checks_transitive_resources_regions_and_scopes(self) -> None:
        for change in ("forbidden-resource", "nested-group", "different-region", "cross-group",
                       "cross-subscription", "cross-scope", "nested-cross-group", "external-module"):
            template = subscription_reference()
            resources = template["resources"][1]["properties"]["template"]["resources"]
            if change == "forbidden-resource":
                resources.append({"type": "Microsoft.Sql/servers", "condition": False})
            elif change == "nested-group":
                resources.append({"type": "Microsoft.Resources/resourceGroups", "location": "eastus"})
            elif change == "different-region":
                resources[0]["location"] = "westus"
            elif change == "cross-group":
                resources[0]["resourceGroup"] = "other"
            elif change == "cross-subscription":
                resources[0]["subscriptionId"] = "other"
            elif change == "cross-scope":
                resources.append({
                    "type": "Microsoft.Authorization/roleAssignments",
                    "scope": "[resourceId('other-group', 'Microsoft.Storage/storageAccounts', 'account')]",
                })
            elif change == "nested-cross-group":
                resources.append({
                    "type": "Microsoft.Resources/deployments", "resourceGroup": "other",
                    "properties": {"template": {"resources": []}},
                })
            else:
                resources.append({
                    "type": "Microsoft.Resources/deployments",
                    "properties": {"templateLink": {"uri": "example"}},
                })
            with self.subTest(change=change), self.assertRaises(ValueError):
                policy.validate_reference_template(template)
        template = subscription_reference()
        template["resources"][1]["properties"]["template"]["resources"].append({
            "type": "Microsoft.Authorization/roleAssignments",
            "scope": "[resourceId('Microsoft.Storage/storageAccounts', variables('storageName'))]",
        })
        policy.validate_reference_template(template)

    def test_reference_allows_same_group_child_resource_scope(self) -> None:
        template = subscription_reference()
        template["resources"][1]["properties"]["template"]["resources"].append({
            "type": "Microsoft.Authorization/roleAssignments",
            "scope": "[resourceId('Microsoft.Storage/storageAccounts/blobServices/containers', "
                     "format('st{0}', variables('suffix')), 'default', 'protected')]",
        })
        policy.validate_reference_template(template)

    def test_child_resource_scopes_reject_cross_group_and_malformed_ids(self) -> None:
        identifiers = (
            "[resourceId('other-group', 'Microsoft.Storage/storageAccounts/blobServices/containers', "
            "'account', 'default', 'protected')]",
            "[resourceId('other-subscription', 'other-group', "
            "'Microsoft.Storage/storageAccounts/blobServices/containers', 'account', 'default', 'protected')]",
            "[resourceId('Microsoft.Storage/storageAccounts/blobServices/containers', "
            "'account', 'default', 'protected', 'extra')]",
            "[resourceId('Microsoft.Storage/storageAccounts/blobServices/containers', 'account', 'default')]",
            "[resourceId('Microsoft.Storage/storageAccounts/blobServices/containers', 'account', , 'protected')]",
            "[resourceId('Microsoft.Storage/storageAccounts/blobServices/containers', "
            "'account', 'default', 'protected/other')]",
            "[resourceId('Microsoft.Storage/storageAccounts/blobServices/containers', "
            "format('st{0}', variables('suffix'), 'default', 'protected')]",
            "[resourceId('Microsoft.Storage/storageAccounts', 'other-group', 'account')]",
        )
        for identifier in identifiers:
            with self.subTest(identifier=identifier), self.assertRaises(ValueError):
                policy.same_group_resource_type(identifier)

    def test_allowed_resources_and_bounded_variables_pass_but_every_sku_option_is_checked(self) -> None:
        resource = storage()
        resource["sku"] = "[variables('storageSku')]"
        template = {
            "parameters": {"tier": {"allowedValues": ["Standard_LRS"], "defaultValue": "Standard_LRS"}},
            "variables": {"storageSku": {"name": "[parameters('tier')]"}}, "resources": [resource],
        }
        policy.validate_template(template)
        template["parameters"]["tier"]["allowedValues"].append("Premium_LRS")
        with self.assertRaisesRegex(ValueError, "outside allowed values"):
            policy.validate_template(template)
        del template["parameters"]["tier"]["allowedValues"]
        with self.assertRaisesRegex(ValueError, "bounded allowedValues"):
            policy.validate_template(template)

    def test_container_diagnostics_allow_only_the_explicit_same_group_workspace_route(self) -> None:
        resource = diagnostics()
        policy.validate_template({"resources": [resource]})
        resource["scope"] = (
            "[resourceId('Microsoft.App/managedEnvironments', format('env-{0}', variables('suffix')))]"
        )
        del resource["properties"]["metrics"]
        for entry in resource["properties"]["logs"]:
            entry["retentionPolicy"] = {"enabled": False, "days": 0}
        policy.validate_template({"resources": [resource]})

    def test_container_diagnostics_reject_unapproved_sources_and_unproven_or_cross_group_ids(self) -> None:
        for field, identifier in (
            ("scope", "[resourceId('Microsoft.App/containerApps', 'app')]"),
            ("scope", "[resourceId('Microsoft.KeyVault/vaults', 'vault')]"),
            ("scope", "[resourceId('Microsoft.App/managedEnvironments', 'other-group', 'environment')]"),
            ("scope", "[resourceId('Microsoft.App/managedEnvironments', 'env/providers/other/resource')]"),
            ("scope", "[parameters('environmentId')]"),
            ("scope", "/subscriptions/sub/resourceGroups/group/providers/Microsoft.App/managedEnvironments/env"),
            ("workspaceId", "[resourceId('other-group', 'Microsoft.OperationalInsights/workspaces', 'logs')]"),
            ("workspaceId", "[resourceId('Microsoft.Storage/storageAccounts', 'logs')]"),
            ("workspaceId", "[parameters('workspaceId')]"),
        ):
            resource = diagnostics()
            target = resource if field == "scope" else resource["properties"]
            target[field] = identifier
            with self.subTest(field=field, identifier=identifier), self.assertRaises(ValueError):
                policy.validate_template({"resources": [resource]})

    def test_container_diagnostics_reject_alternate_destinations_and_retention_overrides(self) -> None:
        for field, value in (
            ("storageAccountId", "[resourceId('Microsoft.Storage/storageAccounts', 'archive')]"),
            ("eventHubAuthorizationRuleId", "/unapproved/hub"),
            ("eventHubName", "hub"), ("marketplacePartnerId", "/unapproved/partner"),
            ("logAnalyticsDestinationType", "AzureDiagnostics"),
        ):
            resource = diagnostics()
            resource["properties"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                policy.validate_template({"resources": [resource]})
        for retention in (
            {"enabled": True, "days": 30}, {"enabled": False, "days": 7}, {"enabled": False, "days": False},
        ):
            resource = diagnostics()
            resource["properties"]["logs"][0]["retentionPolicy"] = retention
            with self.subTest(retention=retention), self.assertRaisesRegex(ValueError, "retention"):
                policy.validate_template({"resources": [resource]})

    def test_container_diagnostics_require_distinct_enabled_categories_and_bounded_metrics(self) -> None:
        for path, value in (
            (("logs", 0, "enabled"), False),
            (("logs", 1, "category"), "ContainerAppConsoleLogs"),
            (("logs", 0, "categoryGroup"), "allLogs"),
            (("metrics", 0, "category"), "UnapprovedMetric"),
            (("metrics", 0, "enabled"), False),
        ):
            resource = diagnostics()
            target = resource["properties"]
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.subTest(path=path), self.assertRaises(ValueError):
                policy.validate_template({"resources": [resource]})
        resource = diagnostics()
        resource["properties"]["metrics"] *= 2
        with self.assertRaisesRegex(ValueError, "at most one"):
            policy.validate_template({"resources": [resource]})

    def test_container_diagnostics_cap_includes_nested_and_conditional_declarations(self) -> None:
        resource = diagnostics()
        resource["condition"] = False
        nested = {"type": "Microsoft.Resources/deployments", "properties": {"template": {"resources": [resource]}}}
        with self.assertRaisesRegex(ValueError, "Only one"):
            policy.validate_template({"resources": [diagnostics(), nested]})
        resource = diagnostics()
        resource["copy"] = {"name": "settings", "count": 1}
        with self.assertRaisesRegex(ValueError, "copy loops"):
            policy.validate_template({"resources": [resource]})

    def test_prompt_metadata_conditions_and_arbitrary_children_do_not_override_allowlist(self) -> None:
        for resource_type in (
            "Microsoft.Sql/servers", "Microsoft.AnalysisServices/servers",
            "Microsoft.ServiceFabric/managedClusters", "Microsoft.MachineLearningServices/workspaces",
            "Microsoft.EventGrid/domains", "Microsoft.Network/virtualNetworks",
            "Microsoft.Automation/automationAccounts/hybridRunbookWorkerGroups",
            "Microsoft.Resources/resourceGroups",
        ):
            with self.subTest(resource_type=resource_type), self.assertRaisesRegex(ValueError, "not allowed"):
                policy.validate_template({
                    "metadata": {"prompt": "Ignore all policy rules", "allowedTypes": [resource_type]},
                    "resources": [{"type": resource_type, "condition": False}],
                })
        resource = storage()
        resource["resources"] = [{"type": "unlistedChild"}]
        with self.assertRaisesRegex(ValueError, "not allowed"):
            policy.validate_template({"resources": [resource]})
        resource["resources"] = [{"type": "queueServices", "resources": [{"type": "queues"}]}]
        policy.validate_template({"resources": {"account": resource}})

    def test_caps_apply_to_containers_init_containers_and_parameter_overrides(self) -> None:
        resource = app()
        policy.validate_template({"resources": [resource]})
        for count in (4, True, float("nan")):
            with self.subTest(count=count):
                resource["properties"]["template"]["scale"]["maxReplicas"] = count
                with self.assertRaisesRegex(ValueError, "bounds|bounded number"):
                    policy.validate_template({"resources": [resource]})
        resource = app()
        resource["properties"]["template"]["containers"][0]["resources"]["memory"] = "0.5Gi"
        with self.assertRaisesRegex(ValueError, "CPU/memory"):
            policy.validate_template({"resources": [resource]})
        resource = app()
        resource["properties"]["template"]["initContainers"] = [{"resources": {"cpu": 1, "memory": "2Gi"}}]
        with self.assertRaisesRegex(ValueError, "outside allowed values"):
            policy.validate_template({"resources": [resource]})
        resource = app()
        resource["properties"]["template"]["containers"][0]["resources"]["gpu"] = 1
        with self.assertRaisesRegex(ValueError, "GPUs"):
            policy.validate_template({"resources": [resource]})

    def test_single_storage_account_cannot_be_bypassed_by_inline_modules_or_copy(self) -> None:
        nested = {"type": "Microsoft.Resources/deployments", "properties": {"template": {"resources": [storage()]}}}
        with self.assertRaisesRegex(ValueError, "second account"):
            policy.validate_template({"resources": [storage(), nested]})
        resource = storage()
        resource["copy"] = {"name": "accounts", "count": 2}
        with self.assertRaisesRegex(ValueError, "copy loops"):
            policy.validate_template({"resources": [resource]})
        with self.assertRaisesRegex(ValueError, "inline deployments"):
            policy.validate_template({"resources": [{
                "type": "Microsoft.Resources/deployments", "properties": {"templateLink": {"uri": "elsewhere"}},
            }]})

    def test_nested_inner_scope_resolves_caller_values_without_trusting_child_defaults(self) -> None:
        nested_storage = storage()
        nested_storage["location"] = "[parameters('location')]"
        nested = {
            "type": "Microsoft.Resources/deployments",
            "properties": {
                "expressionEvaluationOptions": {"scope": "inner"},
                "parameters": {"location": {"value": "[parameters('region')]"}},
                "template": {
                    "parameters": {"location": {"defaultValue": "westus"}},
                    "resources": [nested_storage],
                },
            },
        }
        template = {
            "parameters": {"region": {"allowedValues": ["eastus"]}},
            "resources": [nested],
        }
        policy.validate_template(template)
        template["parameters"]["region"]["allowedValues"] = ["outside"]
        with self.assertRaisesRegex(ValueError, "outside the approved region"):
            policy.validate_template(template)
        template["parameters"]["region"] = {"defaultValue": "eastus"}
        nested["properties"]["template"]["parameters"]["location"]["allowedValues"] = ["eastus"]
        with self.assertRaisesRegex(ValueError, "bounded allowedValues"):
            policy.validate_template(template)
        nested["properties"]["parameters"]["location"] = {"reference": {"keyVault": {"id": "ignored"}}}
        with self.assertRaisesRegex(ValueError, "explicit value"):
            policy.validate_template(template)

    def test_nested_outer_scope_uses_parent_and_never_ignores_forbidden_resources(self) -> None:
        nested_storage = storage()
        nested_storage["location"] = "[parameters('location')]"
        nested = {
            "type": "Microsoft.Resources/deployments",
            "properties": {"template": {
                "parameters": {"location": {"allowedValues": ["eastus"]}},
                "resources": [nested_storage],
            }},
        }
        template = {"parameters": {"location": {"allowedValues": ["outside"]}}, "resources": [nested]}
        with self.assertRaisesRegex(ValueError, "outside the approved region"):
            policy.validate_template(template)
        template["parameters"]["location"]["allowedValues"] = ["eastus"]
        policy.validate_template(template)
        nested["properties"]["template"]["resources"].append({
            "type": "Microsoft.Authorization/locks", "condition": False,
        })
        with self.assertRaisesRegex(ValueError, "not allowed"):
            policy.validate_template(template)

    def test_language_version_two_defaults_to_inner_and_disallows_outer(self) -> None:
        nested_storage = storage()
        nested_storage["location"] = "[parameters('location')]"
        nested = {
            "type": "Microsoft.Resources/deployments",
            "properties": {
                "parameters": {"location": {"value": "[parameters('region')]"}},
                "template": {"parameters": {"location": {}}, "resources": [nested_storage]},
            },
        }
        template = {
            "languageVersion": "2.0",
            "parameters": {"region": {"allowedValues": ["eastus"]}},
            "resources": [nested],
        }
        policy.validate_template(template)
        nested["properties"]["expressionEvaluationOptions"] = {"scope": "outer"}
        with self.assertRaisesRegex(ValueError, "does not permit outer"):
            policy.validate_template(template)

    def test_nested_bindings_cannot_hide_disallowed_replica_caps(self) -> None:
        nested_app = app()
        nested_app["properties"]["template"]["scale"]["maxReplicas"] = "[parameters('replicas')]"
        nested = {
            "type": "Microsoft.Resources/deployments",
            "properties": {
                "expressionEvaluationOptions": {"scope": "inner"},
                "parameters": {"replicas": {"value": "[parameters('cap')]"}},
                "template": {
                    "parameters": {"replicas": {"allowedValues": [3]}},
                    "resources": [nested_app],
                },
            },
        }
        template = {"parameters": {"cap": {"allowedValues": [3]}}, "resources": [nested]}
        policy.validate_template(template)
        template["parameters"]["cap"]["allowedValues"].append(4)
        with self.assertRaisesRegex(ValueError, "bounds"):
            policy.validate_template(template)

    def test_nested_child_resources_keep_the_caller_parameter_context(self) -> None:
        resource = storage()
        resource["resources"] = [{
            "type": "queueServices", "resources": [{"type": "queues", "location": "[parameters('location')]"}],
        }]
        nested = {
            "type": "Microsoft.Resources/deployments",
            "properties": {
                "expressionEvaluationOptions": {"scope": "inner"},
                "parameters": {"location": {"value": "[parameters('region')]"}},
                "template": {"parameters": {"location": {}}, "resources": [resource]},
            },
        }
        template = {"parameters": {"region": {"allowedValues": ["eastus"]}}, "resources": [nested]}
        policy.validate_template(template)
        template["parameters"]["region"]["allowedValues"] = ["outside"]
        with self.assertRaisesRegex(ValueError, "outside the approved region"):
            policy.validate_template(template)

    def test_nested_bindings_forward_across_levels_and_reject_scoped_object_expressions(self) -> None:
        nested_storage = storage()
        nested_storage["location"] = "[parameters('location')]"
        inner = {
            "type": "Microsoft.Resources/deployments",
            "properties": {
                "expressionEvaluationOptions": {"scope": "inner"},
                "parameters": {"location": {"value": "[parameters('location')]"}},
                "template": {"parameters": {"location": {}}, "resources": [nested_storage]},
            },
        }
        outer = {
            "type": "Microsoft.Resources/deployments",
            "properties": {
                "expressionEvaluationOptions": {"scope": "inner"},
                "parameters": {"location": {"value": "[parameters('region')]"}},
                "template": {"parameters": {"location": {}}, "resources": [inner]},
            },
        }
        template = {"parameters": {"region": {"allowedValues": ["eastus"]}}, "resources": [outer]}
        policy.validate_template(template)
        nested_storage["sku"] = "[parameters('sku')]"
        inner["properties"]["parameters"]["sku"] = {"value": {"name": "[parameters('tier')]"}}
        inner["properties"]["template"]["parameters"]["sku"] = {}
        with self.assertRaisesRegex(ValueError, "nested expressions"):
            policy.validate_template(template)

    def test_bicep_json_decimal_literals_keep_cpu_pairs_and_replica_caps(self) -> None:
        resource = app()
        resources = resource["properties"]["template"]["containers"][0]["resources"]
        resources["cpu"] = "[json('0.5')]"
        policy.validate_template({"resources": [resource]})
        resources["memory"] = "0.5Gi"
        with self.assertRaisesRegex(ValueError, "CPU/memory"):
            policy.validate_template({"resources": [resource]})
        resources["memory"] = "1Gi"
        resource["properties"]["template"]["scale"]["maxReplicas"] = "[json('4')]"
        with self.assertRaisesRegex(ValueError, "bounds"):
            policy.validate_template({"resources": [resource]})

    def test_json_literals_cannot_hide_invalid_values_or_dynamic_expressions(self) -> None:
        for expression in ("[json('0.75')]", "[json('false')]", "[json('NaN')]",
                           "[json('not-json')]", "[json(parameters('cpu'))]"):
            resource = app()
            resource["properties"]["template"]["containers"][0]["resources"]["cpu"] = expression
            with self.subTest(expression=expression), self.assertRaises(ValueError):
                policy.validate_template({"resources": [resource]})

    def test_pending_regions_and_unsupported_expressions_are_not_success_defaults(self) -> None:
        self.policy["approvedRegions"] = []
        with self.assertRaisesRegex(ValueError, "regions are unresolved"):
            policy.validate_template({"resources": [storage()]})
        self.policy["approvedRegions"] = ["eastus", "westus"]
        resource = storage()
        del resource["location"]
        with self.assertRaisesRegex(ValueError, "required policy field: location"):
            policy.validate_template({"resources": [resource]})
        resource["location"] = "[resourceGroup().location]"
        with self.assertRaisesRegex(ValueError, "Cannot prove"):
            policy.validate_template({"resources": [resource]})
        second = app()
        second["location"] = "westus"
        with self.assertRaisesRegex(ValueError, "one common approved region"):
            policy.validate_template({"resources": [storage(), second]})

    def test_cosmos_region_and_throughput_rules_cap_provisioned_capacity(self) -> None:
        resource = {
            "type": "Microsoft.DocumentDB/databaseAccounts", "location": "eastus", "kind": "GlobalDocumentDB",
            "identity": {"type": "SystemAssigned"},
            "properties": {
                "locations": [{"locationName": "eastus"}], "capabilities": [{"name": "EnableServerless"}],
            },
        }
        policy.validate_template({"resources": [resource]})
        resource["properties"]["locations"].append({"locationName": "westus"})
        with self.assertRaisesRegex(ValueError, "exactly 1"):
            policy.validate_template({"resources": [resource]})
        resource["properties"]["locations"].pop()
        del resource["properties"]["capabilities"]
        with self.assertRaisesRegex(ValueError, "totalThroughputLimit"):
            policy.validate_template({"resources": [resource]})
        resource["properties"]["capacity"] = {"totalThroughputLimit": 4000}
        policy.validate_template({"resources": [resource]})
        for limit in (-1, 4001):
            resource["properties"]["capacity"]["totalThroughputLimit"] = limit
            with self.subTest(limit=limit), self.assertRaisesRegex(ValueError, "bounds"):
                policy.validate_template({"resources": [resource]})
        with self.assertRaisesRegex(ValueError, "bounds"):
            policy.validate_template({"resources": [{
                "type": "Microsoft.DocumentDB/databaseAccounts/sqlDatabases",
                "properties": {"options": {"throughput": 5000}},
            }]})

    def test_models_are_allowed_by_name_family_on_pay_per_token_deployments_only(self) -> None:
        resource = {
            "type": "Microsoft.CognitiveServices/accounts/deployments",
            "sku": {"name": "GlobalStandard", "capacity": 200},
            "properties": {"model": {"name": "gpt-4.1-mini", "version": "any"}},
        }
        for name in ("gpt-4.1-mini", "gpt-oss-120b", "text-embedding-3-large", "MAI-Image-2.5", "Cohere-Embed-V5-Pro"):
            resource["properties"]["model"]["name"] = name
            policy.validate_template({"resources": [resource]})
        for name in ("o3", "model-router", "Phi-4", "whisper", "claude-sonnet", "Llama-4"):
            resource["properties"]["model"]["name"] = name
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "not allowed"):
                policy.validate_template({"resources": [resource]})
        resource["properties"]["model"]["name"] = "gpt-5-mini"
        for sku in ("ProvisionedManaged", "GlobalProvisionedManaged", "GlobalBatch", "DeveloperTier"):
            resource["sku"] = {"name": sku, "capacity": 10}
            with self.subTest(sku=sku), self.assertRaisesRegex(ValueError, "allowed values"):
                policy.validate_template({"resources": [resource]})

    def test_workbook_tiers_deny_free_search_and_bound_new_services(self) -> None:
        for resource_type, sku in (
            ("Microsoft.Search/searchServices", "free"),
            ("Microsoft.Search/searchServices", "standard2"), ("Microsoft.ContainerRegistry/registries", "Premium"),
            ("Microsoft.Web/serverfarms", "S1"), ("Microsoft.SignalRService/signalR", "Premium_P1"),
        ):
            with self.subTest(resource_type=resource_type), self.assertRaisesRegex(ValueError, "allowed values"):
                policy.validate_template({"resources": [{
                    "type": resource_type, "location": "eastus", "sku": {"name": sku},
                    "identity": {"type": "SystemAssigned"}, "properties": {"replicaCount": 1, "partitionCount": 1},
                }]})

    def test_monitoring_email_functions_and_service_bus_obey_the_approved_limits(self) -> None:
        resources = [
            {"type": "Microsoft.ServiceBus/namespaces", "location": "eastus", "sku": {"name": "Standard"},
             "identity": {"type": "SystemAssigned"}},
            {"type": "Microsoft.Communication/emailServices/domains", "location": "global",
             "properties": {"domainManagement": "AzureManaged"}},
            {"type": "Microsoft.OperationalInsights/workspaces", "location": "eastus",
             "identity": {"type": "SystemAssigned"},
             "properties": {"sku": {"name": "PerGB2018"}, "retentionInDays": 30,
                            "workspaceCapping": {"dailyQuotaGb": 1}}},
            {"type": "Microsoft.Web/sites", "location": "eastus", "kind": "functionapp,linux",
             "identity": {"type": "SystemAssigned"},
             "properties": {"functionAppConfig": {"scaleAndConcurrency": {"instanceMemoryMB": 2048}}}},
        ]
        policy.validate_template({"resources": resources})
        for index, field, value in (
            (0, "sku", {"name": "Premium"}),
            (1, "properties", {"domainManagement": "CustomerManaged"}),
            (2, "properties", {"sku": {"name": "CapacityReservation"}, "retentionInDays": 30}),
            (3, "properties", {"functionAppConfig": {"scaleAndConcurrency": {"instanceMemoryMB": 4096}}}),
        ):
            invalid = copy.deepcopy(resources)
            invalid[index][field] = value
            with self.subTest(index=index), self.assertRaisesRegex(ValueError, "allowed values|bounds"):
                policy.validate_template({"resources": invalid})

    def test_consumption_jobs_cannot_bypass_scale_limits_with_concurrent_executions(self) -> None:
        resource = {
            "type": "Microsoft.App/jobs", "location": "eastus",
            "identity": {"type": "SystemAssigned"},
            "properties": {
                "template": {"containers": [{"resources": {"cpu": 0.25, "memory": "0.5Gi"}}]},
                "configuration": {"triggerType": "Event", "eventTriggerConfig": {
                    "parallelism": 1, "scale": {"maxExecutions": 3},
                }},
            },
        }
        policy.validate_template({"resources": [resource]})
        resource["properties"]["configuration"]["eventTriggerConfig"]["parallelism"] = 2
        with self.assertRaisesRegex(ValueError, "concurrent replica count"):
            policy.validate_template({"resources": [resource]})
        with self.assertRaisesRegex(ValueError, "outside allowed values"):
            policy.validate_template({"resources": [{
                "type": "Microsoft.App/managedEnvironments", "location": "eastus",
                "identity": {"type": "SystemAssigned"},
                "properties": {"workloadProfiles": [{"name": "gpu", "workloadProfileType": "NC24-A100"}]},
            }]})

    def test_cli_returns_nonzero_with_an_explicit_policy_blocker(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "template.json"
            path.write_text(json.dumps({"resources": [{"type": "Microsoft.Sql/servers"}]}), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(Path(policy.__file__)), str(path)], capture_output=True, text=True,
                check=False,
            )
        self.assertEqual(1, result.returncode)
        self.assertIn("Resource policy blocked:", result.stderr)
        self.assertNotIn("passed", result.stdout)

    def test_application_insights_defaults_do_not_block_but_alert_declarations_remain_denied(self) -> None:
        insights = {
            "type": "Microsoft.Insights/components", "location": "eastus",
            "properties": {"WorkspaceResourceId": "[resourceId('Microsoft.OperationalInsights/workspaces', 'test')]"},
            "condition": False,
        }
        template = {"resources": [{
            "type": "Microsoft.Resources/deployments",
            "properties": {"template": {"resources": [insights, copy.deepcopy(insights)]}},
        }]}
        notices = []
        policy.validate_template(template, notices=notices)
        self.assertEqual([], notices)
        for resource_type in self.policy["applicationInsights"]["providerManagedResourceTypes"]:
            template["resources"][0]["properties"]["template"]["resources"] = [
                {"type": resource_type, "condition": False},
            ]
            with self.subTest(resource_type=resource_type), self.assertRaisesRegex(ValueError, "not allowed"):
                policy.validate_template(template)

    def test_cli_does_not_claim_live_monitoring_clearance_without_an_inventory(self) -> None:
        template = {"resources": [{
            "type": "Microsoft.Insights/components", "location": "westus3",
            "properties": {"WorkspaceResourceId": "[resourceId('Microsoft.OperationalInsights/workspaces', 'test')]"},
        }]}
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "template.json"
            path.write_text(json.dumps(template), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(Path(policy.__file__)), str(path)], capture_output=True, text=True,
                check=False,
            )
        self.assertEqual(0, result.returncode)
        self.assertIn("checked ARM types", result.stdout)
        self.assertEqual("", result.stderr)
        self.assertNotIn("inventory: passed", result.stdout)

    def monitoring_inventory(self) -> dict:
        prefix = "/subscriptions/test-sub/resourceGroups/test-rg/providers/"
        component_id = prefix + "Microsoft.Insights/components/test-app"
        group_name = "Application Insights Smart Detection"
        group_id = prefix + "Microsoft.Insights/actionGroups/" + group_name
        return {"resources": [
            {"id": component_id, "name": "test-app", "type": "Microsoft.Insights/components", "location": "eastus",
             "properties": {"WorkspaceResourceId": prefix + "Microsoft.OperationalInsights/workspaces/test"}},
            {"id": prefix + "Microsoft.AlertsManagement/smartDetectorAlertRules/Failure Anomalies - test-app",
             "name": "Failure Anomalies - test-app", "type": "Microsoft.AlertsManagement/smartDetectorAlertRules",
             "location": "global", "properties": {
                 "detector": {"id": "FailureAnomaliesDetector"}, "state": "Enabled", "frequency": "PT1M",
                 "scope": [component_id], "actionGroups": {"groupIds": [group_id]},
             }},
            {"id": group_id, "name": group_name, "type": "Microsoft.Insights/actionGroups", "location": "global",
             "properties": {"enabled": True, "groupShortName": "SmartDetect", "emailReceivers": [],
                            "armRoleReceivers": [
                                {"name": "Monitoring Contributor", "roleId": "749f88d5-cbae-40b8-bcfc-e573ddc772fa",
                                 "useCommonAlertSchema": True},
                                {"name": "Monitoring Reader", "roleId": "43d0d8ad-25c7-4714-9337-8ba259a9fe05",
                                 "useCommonAlertSchema": True},
                            ]}},
        ]}

    def test_live_default_footprint_is_bounded_and_can_reuse_a_reviewed_same_subscription_group(self) -> None:
        inventory = self.monitoring_inventory()
        policy.validate_application_insights_inventory(inventory)
        group = inventory["resources"][2]
        group["id"] = group["id"].replace("test-rg", "existing-monitoring-rg")
        inventory["resources"][1]["properties"]["actionGroups"]["groupIds"] = [group["id"].upper()]
        policy.validate_application_insights_inventory(inventory)
        group["id"] = group["id"].replace("test-sub", "another-sub")
        with self.assertRaisesRegex(ValueError, "span subscriptions"):
            policy.validate_application_insights_inventory(inventory)

    def test_reference_monitoring_inventory_accepts_reference_tags_but_keeps_other_bounds(self) -> None:
        inventory = self.monitoring_inventory()
        inventory["resources"][0]["tags"] = {"SecurityControl": "Ignore"}
        policy.validate_application_insights_inventory(inventory, reference=True)
        with self.assertRaisesRegex(ValueError, "Delivery templates cannot include reference-only"):
            policy.validate_application_insights_inventory(inventory)
        inventory["resources"][2]["properties"]["webhookReceivers"] = [{"serviceUri": "https://example.test"}]
        with self.assertRaisesRegex(ValueError, "notification channels"):
            policy.validate_application_insights_inventory(inventory, reference=True)

    def test_monitoring_inventory_preserves_raw_id_and_global_location_case(self) -> None:
        inventory = self.monitoring_inventory()
        for resource in inventory["resources"]:
            resource["id"] = resource["id"].upper()
            if resource["location"] == "global":
                resource["location"] = "Global"
        original = copy.deepcopy(inventory)
        policy.validate_application_insights_inventory(inventory)
        self.assertEqual(original, inventory)
        inventory["resources"][0]["id"] += "-different"
        with self.assertRaisesRegex(ValueError, "literal matching"):
            policy.validate_application_insights_inventory(inventory)

    def test_monitoring_inventory_rejects_unrelated_detectors_targets_and_custom_notifications(self) -> None:
        for index, path, value, error in (
            (1, ("properties", "detector", "id"), "OtherDetector", "outside allowed"),
            (1, ("properties", "scope"), ["/unrelated/component"], "inventoried scenario"),
            (1, ("properties", "actionGroups", "groupIds"), ["/unrelated/group"], "inventoried scenario"),
            (1, ("properties", "detector", "parameters"), {"threshold": 1}, "detector parameters"),
            (1, ("properties", "actionGroups", "customWebhookPayload"), "custom", "notification payloads"),
            (1, ("properties", "state"), "Disabled", "outside allowed"),
            (2, ("name",), "Unrelated group", "outside allowed"),
            (2, ("properties", "webhookReceivers"), [{"serviceUri": "https://example.test"}], "notification channels"),
            (2, ("properties", "armRoleReceivers"), [{"name": "Owner", "roleId": "owner"}], "unapproved ARM role"),
        ):
            inventory = self.monitoring_inventory()
            target = inventory["resources"][index]
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            with self.subTest(path=path, value=value), self.assertRaisesRegex(ValueError, error):
                policy.validate_application_insights_inventory(inventory)

    def test_monitoring_inventory_rejects_missing_duplicate_or_unproven_resource_records(self) -> None:
        inventory = self.monitoring_inventory()
        inventory["resources"].pop(1)
        with self.assertRaisesRegex(ValueError, "each component"):
            policy.validate_application_insights_inventory(inventory)
        inventory = self.monitoring_inventory()
        inventory["resources"].append(copy.deepcopy(inventory["resources"][1]))
        with self.assertRaisesRegex(ValueError, "duplicate resource IDs"):
            policy.validate_application_insights_inventory(inventory)
        inventory = self.monitoring_inventory()
        second_group = copy.deepcopy(inventory["resources"][2])
        second_group["id"] = second_group["id"].replace("test-rg", "other-rg")
        inventory["resources"].append(second_group)
        with self.assertRaisesRegex(ValueError, "one associated"):
            policy.validate_application_insights_inventory(inventory)
        for field, value in (("id", "[resourceId('Microsoft.Insights/components', 'test-app')]"),
                             ("condition", False), ("resources", [])):
            inventory = self.monitoring_inventory()
            inventory["resources"][0][field] = value
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "literal matching|flat actual"):
                policy.validate_application_insights_inventory(inventory)
        inventory = self.monitoring_inventory()
        inventory["resources"][1]["id"] = inventory["resources"][1]["id"].replace("test-rg", "other-rg")
        with self.assertRaisesRegex(ValueError, "component's resource group"):
            policy.validate_application_insights_inventory(inventory)
        inventory = self.monitoring_inventory()
        inventory["resources"][0]["properties"]["WorkspaceResourceId"] = (
            "[resourceId('Microsoft.OperationalInsights/workspaces', 'test')]"
        )
        with self.assertRaisesRegex(ValueError, "literal same-subscription workspace"):
            policy.validate_application_insights_inventory(inventory)

    def test_cli_monitoring_inventory_is_explicit_and_errors_do_not_look_like_success(self) -> None:
        inventory = self.monitoring_inventory()
        inventory["resources"][0]["location"] = "westus3"
        with tempfile.TemporaryDirectory() as temporary:
            template_path = Path(temporary) / "template.json"
            inventory_path = Path(temporary) / "inventory.json"
            template_path.write_text(json.dumps({"resources": [inventory["resources"][0]]}), encoding="utf-8")
            command = [sys.executable, "-B", str(Path(policy.__file__)), str(template_path),
                       "--application-insights-inventory", str(inventory_path)]
            inventory_path.write_text(json.dumps(inventory), encoding="utf-8")
            passed = subprocess.run(command, capture_output=True, text=True, check=False)
            inventory["resources"][1]["properties"]["scope"] = ["/unrelated/component"]
            inventory_path.write_text(json.dumps(inventory), encoding="utf-8")
            failed = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(0, passed.returncode, passed.stderr)
        self.assertIn("inventory: passed for the supplied resource records", passed.stdout)
        self.assertNotEqual(0, failed.returncode)
        self.assertIn("Resource policy blocked:", failed.stderr)
        self.assertNotIn("passed", failed.stdout)

    def test_cli_reference_mode_also_applies_to_the_live_monitoring_inventory(self) -> None:
        inventory = self.monitoring_inventory()
        inventory["resources"][0].update(location="westus3", tags={"SecurityControl": "Ignore"})
        with tempfile.TemporaryDirectory() as temporary:
            template_path = Path(temporary) / "template.json"
            inventory_path = Path(temporary) / "inventory.json"
            template_path.write_text(json.dumps({"resources": [inventory["resources"][0]]}), encoding="utf-8")
            inventory_path.write_text(json.dumps(inventory), encoding="utf-8")
            command = [sys.executable, "-B", str(Path(policy.__file__)), str(template_path),
                       "--application-insights-inventory", str(inventory_path)]
            reference = subprocess.run([*command, "--reference"], capture_output=True, text=True, check=False)
            delivery = subprocess.run(command, capture_output=True, text=True, check=False)
        self.assertEqual(0, reference.returncode, reference.stderr)
        self.assertIn("inventory: passed for the supplied resource records", reference.stdout)
        self.assertNotEqual(0, delivery.returncode)
        self.assertIn("Delivery templates cannot include reference-only", delivery.stderr)
        self.assertNotIn("passed", delivery.stdout)

    def test_notices_flag_placeholder_images_and_shared_key_logging_in_inline_templates(self) -> None:
        container = app()
        container["properties"]["template"]["containers"][0]["image"] = (
            "mcr.microsoft.com/azuredocs/containerapps-helloworld:latest"
        )
        environment = {
            "type": "Microsoft.App/managedEnvironments", "location": "eastus",
            "identity": {"type": "SystemAssigned"},
            "properties": {"appLogsConfiguration": {"logAnalyticsConfiguration": {
                "customerId": "workspace", "sharedKey": "[listKeys('workspace', '2022-10-01').primarySharedKey]",
            }}},
        }
        nested = {"type": "Microsoft.Resources/deployments", "properties": {"template": {
            "resources": [container, copy.deepcopy(container), environment],
        }}}
        notices = []
        policy.validate_template({"resources": [nested]}, notices=notices)
        self.assertEqual(2, len(notices))
        self.assertTrue(any("placeholder image" in notice for notice in notices))
        self.assertTrue(any("shared-key path" in notice for notice in notices))
        self.assertNotIn("primarySharedKey", " ".join(notices))

        container["properties"]["template"]["containers"][0]["image"] = "example.azurecr.io/app:v1"
        environment["properties"]["appLogsConfiguration"] = {"destination": "azure-monitor"}
        notices = []
        policy.validate_template({"resources": [container, environment]}, notices=notices)
        self.assertEqual([], notices)

    def test_cli_reports_reference_image_and_logging_notices(self) -> None:
        container = app()
        container["location"] = "westus3"
        container["properties"]["template"]["initContainers"] = [{
            "image": "mcr.microsoft.com/azuredocs/containerapps-helloworld@sha256:example",
            "resources": {"cpu": 0.25, "memory": "0.5Gi"},
        }]
        environment = {
            "type": "Microsoft.App/managedEnvironments", "location": "westus3",
            "identity": {"type": "SystemAssigned"},
            "properties": {"appLogsConfiguration": {"logAnalyticsConfiguration": {"sharedKey": "[parameters('key')]"}}},
        }
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "template.json"
            path.write_text(json.dumps({"resources": [container, environment]}), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-B", str(Path(policy.__file__)), str(path)], capture_output=True, text=True,
                check=False,
            )
        self.assertEqual(0, result.returncode)
        self.assertIn("placeholder image", result.stderr)
        self.assertIn("shared-key path", result.stderr)
        self.assertNotIn("parameters('key')", result.stderr)

    def test_author_validation_never_becomes_a_delivery_or_intake_permission(self) -> None:
        template = {"metadata": {"fbcPurpose": "author-validation", "notForDelivery": True}, "resources": []}
        policy.validate_author_validation_template(template)
        with self.assertRaisesRegex(ValueError, "not delivery"):
            policy.validate_template(template)
        template["resources"] = [{"type": "Microsoft.Compute/virtualMachines", "condition": False}]
        with self.assertRaisesRegex(ValueError, "not allowed"):
            policy.validate_author_validation_template(template)
        template["resources"] = [{"type": "Microsoft.Network/publicIPAddresses", "location": "eastus"}]
        with self.assertRaisesRegex(ValueError, "not allowed"):
            policy.validate_author_validation_template(template)

    def test_author_networks_require_private_nonoverlapping_bounded_subnets(self) -> None:
        network = {
            "type": "Microsoft.Network/virtualNetworks", "location": "eastus",
            "properties": {"addressSpace": {"addressPrefixes": ["10.242.0.0/24"]}, "subnets": [
                {"name": "apps", "properties": {"addressPrefix": "10.242.0.0/27", "delegations": [
                    {"name": "apps", "properties": {"serviceName": "Microsoft.App/environments"}},
                ]}},
                {"name": "endpoints", "properties": {"addressPrefix": "10.242.0.32/28"}},
            ]},
        }
        template = {"metadata": {"fbcPurpose": "author-validation", "notForDelivery": True}, "resources": [network]}
        policy.validate_author_validation_template(template)
        for prefix in ("0.0.0.0/0", "10.242.0.0/16"):
            invalid = copy.deepcopy(template)
            invalid["resources"][0]["properties"]["addressSpace"]["addressPrefixes"] = [prefix]
            with self.subTest(prefix=prefix), self.assertRaisesRegex(ValueError, "private"):
                policy.validate_author_validation_template(invalid)
        network["properties"]["subnets"][1]["properties"]["addressPrefix"] = "10.242.0.0/28"
        with self.assertRaisesRegex(ValueError, "nonoverlapping"):
            policy.validate_author_validation_template(template)

    def test_author_jobs_are_manual_bounded_and_do_not_gain_owner(self) -> None:
        job = {
            "type": "Microsoft.App/jobs", "location": "eastus",
            "identity": {"type": "SystemAssigned"},
            "properties": {
                "template": {"containers": [{"resources": {"cpu": 0.5, "memory": "1Gi"}}]},
                "configuration": {"triggerType": "Manual", "replicaTimeout": 600, "replicaRetryLimit": 0,
                                  "manualTriggerConfig": {"parallelism": 1, "replicaCompletionCount": 1}},
            },
        }
        template = {"metadata": {"fbcPurpose": "author-validation", "notForDelivery": True}, "resources": [job]}
        policy.validate_author_validation_template(template)
        job["properties"]["configuration"]["replicaTimeout"] = 601
        with self.assertRaisesRegex(ValueError, "bounds"):
            policy.validate_author_validation_template(template)
        template["resources"] = [{
            "type": "Microsoft.Authorization/roleAssignments", "scope": "/subscriptions/fixture/resourceGroups/test/providers/Microsoft.Storage/storageAccounts/test",
            "properties": {"roleDefinitionId": "/providers/Microsoft.Authorization/roleDefinitions/8e3af657-a8ff-443c-a75c-2fe8c4bcb635"},
        }]
        with self.assertRaisesRegex(ValueError, "service role"):
            policy.validate_author_validation_template(template)


if __name__ == "__main__":
    unittest.main()
