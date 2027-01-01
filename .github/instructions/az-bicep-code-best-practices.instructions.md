---
description: "Infrastructure as Code best practices for Azure Bicep templates using Azure Developer CLI (azd) with a focus on Azure Verified Modules (AVM) and policy compliance."
applyTo: "**/*.bicep, **/azure.yaml"
---

# Bicep Development Best Practices

The [allowed-resource policy](../skills/hack-builder-workflow/references/allowed-azure-resources.md)
overrides all examples below, including resource types, regions, roles and security settings.
Unlisted infrastructure, extension resources and weaker security are not authorized by these examples.
Apply the [reusable support and creation contract](
../skills/hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Reuse the existing Azure foundation; compile changed IaC and inspect diagnostics, policy and wiring.
Separate lint receipts and scenario-owned local test suites are not gates.
Reconcile every architecture-required resource, managed identity, role, setting and producer/consumer dependency
with the actual compiled template and reviewed installers. Include managed identity in each supported resource's
initial request; do not assume defaults or add unsupported identity fields to Key Vault/Application Insights.
Apply [delayed-observation exceptions](
../skills/hack-builder-workflow/SKILL.md#deployment-completion-and-delayed-observations):
pending logging/readiness observations do not block unrelated deployment or justify unchanged reprovisioning.

## Quick Reference

| Rule              | Standard                                                                    |
| ----------------- | --------------------------------------------------------------------------- |
| Region            | A `region` input; any region not in `blocked-regions.json`                  |
| Resource group    | Reference wrapper or reviewed existing group; see below                     |
| Unique suffix     | `var uniqueSuffix = uniqueString(resourceGroup().id)` in main.bicep         |
| AVM first         | Prefer Azure Verified Modules; use the documented policy-safe fallback below |
| Tags              | See the [reference tagging rules](../skills/az-scenario-bicep/SKILL.md)    |

## Naming Conventions

### Resource Patterns

| Resource   | Max | Pattern                        | Example                  |
| ---------- | --- | ------------------------------ | ------------------------ |
| Storage    | 24  | `st{project}{env}{suffix}`     | `stcontosodev7xk2`       |
| Key Vault  | 24  | `kv-{project}-{env}-{suffix}`  | `kv-contoso-dev-fbc123`  |
| SQL Server | 63  | `sql-{project}-{env}-{suffix}` | `sql-contoso-dev-fbc123` |

### Identifiers

Use lowerCamelCase for parameters, variables, resources, modules.

## Unique Names (CRITICAL)

```bicep
// main.bicep - Generate once, pass to ALL modules
var uniqueSuffix = uniqueString(resourceGroup().id)

module keyVault 'modules/key-vault.bicep' = {
  params: { uniqueSuffix: uniqueSuffix }
}

// Every module must accept uniqueSuffix and use it in resource names
var kvName = 'kv-${take(projectName, 10)}-${environment}-${take(uniqueSuffix, 6)}'
```

## Resource Group Scope

For new azd references, use a subscription-scoped entrypoint declaring the reviewed group and
one resource-group-scoped inline workload module, within the
[reference exception](../skills/hack-builder-workflow/references/allowed-azure-resources.md#reference-validation-resource-group).
Pass the same resolved group name to both, depend on the group, use incremental mode and validate the
compiled entrypoint with `python scripts\resource_policy.py <compiled-reference.json> --reference`.
Existing group-scoped references remain supported; do not silently retarget an active scenario.
The subscription deployment's location is the deployment-record location and must be explicitly reviewed.

Skillable delivery must instead use a separate resource-group-scoped ARM template for its supplied existing group.
Never include `Microsoft.Resources/resourceGroups` or a `Microsoft.Resources/tags` extension in that template.
Resource-group tag changes must not replace existing tags or bypass the policy or tenant security controls.

## Parameters

```bicep
@description('Azure region to deploy to. Regions listed in blocked-regions.json are refused.')
@metadata({ azd: { type: 'location' } })
param region string

var blockedRegions = loadJsonContent('blocked-regions.json')
var location = contains(blockedRegions, toLower(region)) ? fail('This hack cannot be deployed to ${region}. Blocked regions: ${join(blockedRegions, ', ')}') : toLower(region)

@description('Unique suffix for resource naming.')
@minLength(5)
param uniqueSuffix string
```

Use `location` for every regional resource and pass it into modules. The policy check rejects a region input
without this guard or with a stale list.

## Security Defaults (MANDATORY)

> [!IMPORTANT]
> The security settings below are baseline defaults. Discovered Azure Policy
> See `bicep-policy-compliance.instructions.md`.

```bicep
// Storage
supportsHttpsTrafficOnly: true
minimumTlsVersion: 'TLS1_2'
allowBlobPublicAccess: false
allowSharedKeyAccess: false  // Policy may require this

```

## Deployer Data Plane Access (MANDATORY)

> [!IMPORTANT]
> When a resource uses RBAC for data plane authorization, the deploying user
> has **no data plane access by default**. You MUST assign explicit role assignments.

Every `main.bicep` must accept the deployer's identity and assign data plane roles:

```bicep
@description('Principal ID of the deployer (azd auto-provides via AZURE_PRINCIPAL_ID)')
@minLength(1)
param principalId string
```

In `main.bicepparam`:

```bicep
param principalId = readEnvironmentVariable('AZURE_PRINCIPAL_ID')
```

Resolve the principal from the confirmed CLI context and require it; do not silently
omit required assignments when the principal is missing. Use only scoped roles permitted
by the [resource policy](../skills/hack-builder-workflow/references/allowed-azure-resources.md#identity-data-and-operations)
and verify the deployment-user access matrix. If that matrix cannot be satisfied with
permitted roles, report the conflict rather than assigning a broader role.

## Diagnostic Settings Pattern

The central policy permits one explicit `Microsoft.Insights/diagnosticSettings` declaration per scenario
for a scenario-owned Container Apps managed environment and its same-group Log Analytics workspace.
Follow the [bounded diagnostic-settings rules](
../skills/hack-builder-workflow/references/allowed-azure-resources.md#container-apps-diagnostic-settings):
both enabled console/system log categories, Dedicated tables, optional AllMetrics, no other destinations.
Use direct same-group `resourceId(type, name)` expressions so the checker can prove the resource scopes.
This is not permission for arbitrary diagnostics or Azure writes. Do not disable required logging or use
an unapproved shared-key path as a substitute. Validate actual ingestion after authorized deployment.

## Module Outputs (MANDATORY)

```bicep
// Every module must output BOTH ID and Name
output resourceId string = resource.id
output resourceName string = resource.name
output principalId string = resource.identity.principalId
```

## Azure Verified Modules (AVM)

Check for an applicable AVM first. If its compiled resource set necessarily contains
policy-forbidden resources, including conditional declarations, or it cannot meet stronger
security requirements, document the pinned module, observed conflict and evidence.
A direct Bicep declaration may then be used only for a resource already permitted by policy,
without weakening security. A checker limitation or an unbounded parameter is not itself
permission to bypass validation.

```bicep
// ✅ Use AVM for Key Vault
module keyVault 'br/public:avm/res/key-vault/vault:0.11.0' = {
  params: { name: kvName, location: location, tags: tags }
}
```

### AVM Fallback Workflow

1. **Check AVM availability**: Use `mcp_bicep_list_avm_metadata` or https://aka.ms/avm/index
2. Use a pinned applicable AVM when its compiled output satisfies policy and security.
3. If no applicable AVM exists, or its compiled output has the documented conflict above,
   use a direct declaration for the permitted resource and document the reason.
4. Build and validate the actual complete compiled template against the central policy.
   The fallback grants no policy exception and does not permit ignoring conditional resources.

## Patterns to Avoid

| Anti-Pattern           | Problem          | Solution                             |
| ---------------------- | ---------------- | ------------------------------------ |
| Hardcoded names        | Collisions       | Use `uniqueString()` suffix          |
| Missing `@description` | Poor docs        | Document all parameters              |
| Explicit `dependsOn`   | Unnecessary      | Use symbolic references              |
| Resource ID for scope  | BCP036 error     | Use `existing` + names               |
| S1 for zone redundancy | Policy blocks    | Use P1v3+                            |
| `RequestHeaders`       | ARM error        | Use `RequestHeader` (singular)       |
| WAF policy hyphens     | Validation fails | `wafpolicy{name}` alphanumeric only  |
| Raw Bicep (no AVM)     | Policy drift     | Use AVM modules or document fallback |

## Zone Redundancy SKUs

| SKU       | Zone Redundancy  | Use Case            |
| --------- | ---------------- | ------------------- |
| S1/S2     | ❌ Not supported | Dev/test            |
| P1v3/P2v3 | ✅ Supported     | Production          |
| P1v4/P2v4 | ✅ Supported     | Production (latest) |

## Azure.YAML

The AZD framework requires an azure.yaml file in the root of the \scenario\{project}\ folder with the following content:

```yaml
name: tdd-azd-{project}
metadata:
  template: tdd-azd-{project}@1.0.0
infra:
  provider: bicep
```

## Validation Commands

```bash
bicep build main.bicep
python scripts\resource_policy.py <compiled-reference.json> --reference
# After explicit authorization and parameter resolution, for a subscription-scoped reference:
az deployment sub what-if --location <reviewed-location> --template-file main.bicep --parameters main.bicepparam
```

## 🚀 To Actually Deploy

```bash
# Navigate to project directory
cd generated-scenarios/{project-name}

# Initialize azd environment (first time only)
azd init

# Preview infrastructure changes
azd provision --preview

# Deploy infrastructure
azd up
```

> [!TIP]
> Use `azd down` to tear down all deployed resources when the demo is complete.
