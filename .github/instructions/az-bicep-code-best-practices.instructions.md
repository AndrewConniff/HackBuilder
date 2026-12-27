---
description: "Infrastructure as Code best practices for Azure Bicep templates using Azure Developer CLI (azd) with a focus on Azure Verified Modules (AVM) and policy compliance."
applyTo: "**/*.bicep, **/azure.yaml"
---

# Bicep Development Best Practices

The [allowed-resource policy](../skills/hack-builder-workflow/references/allowed-azure-resources.md)
overrides all examples below, including resource types, regions, roles and security settings.
Unlisted infrastructure, extension resources and weaker security are not authorized by these examples.

## Quick Reference

| Rule              | Standard                                                                    |
| ----------------- | --------------------------------------------------------------------------- |
| Region            | The policy-approved region; currently `westus3`                             |
| Resource group    | The reviewed existing resource group; see below                             |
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

Use the reviewed existing resource group and the policy's resource-group scope.
Do not create a resource group or a `Microsoft.Resources/tags` extension in a delivery template:
neither type is on the current allowlist. Creating an author-validation group is a separate,
explicitly authorized operation subject to the policy. Resource-group tag changes must not
replace existing tags or bypass the policy or tenant security controls.

## Parameters

```bicep
@description('Azure region for all resources.')
@allowed(['westus3'])
param location string = 'westus3'

@description('Unique suffix for resource naming.')
@minLength(5)
param uniqueSuffix string
```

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

`Microsoft.Insights/diagnosticSettings` is not currently allowlisted and must not
be deployed unless the central policy is explicitly maintained.
Do not disable required logging or use an unapproved shared-key path as a substitute.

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
bicep lint main.bicep
az deployment group what-if --resource-group rg-example --template-file main.bicep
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
