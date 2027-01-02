---
name: az-azure-validate
description: "Pre-deployment and post-deployment validation patterns for Azure infrastructure. Covers authentication, template linting, what-if analysis, resource provider checks, and health verification."
compatibility: Works with Claude Code, GitHub Copilot, VS Code, and any Agent Skills compatible tool.
license: MIT
metadata:
  author: petender
  version: "1.0"
  category: azure-validation
---

# Azure Validate Skill

Pre-deployment and post-deployment validation gates that ensure Azure
infrastructure is ready for deployment and correctly provisioned afterward.
Executed by `az-08-validation` for authorized live-validation; the conductor owns Creation review.
Follow the [delegation contract](../hack-builder-workflow/references/delegation-contract.md).
Own demo/evidence, inspect other components read-only and return defects to their owners through the conductor.
Do not delegate, deploy, rewrite infrastructure/application files or update shared progress.
Use the [workflow contract](../hack-builder-workflow/SKILL.md). Initial portal
preparation grants no cloud authority. Before requesting it, reconcile actual earlier
user responses in the existing scenario conversation and reuse matching scoped grants.
Prepare Azure check/what-if commands without running them unless the user explicitly
authorizes that scope; an actual local-only restriction remains binding.
Missing consent in noninteractive mode means persist the blocker and stop.

Use the [prerequisite guide](../../../PREREQUISITES.md) to prepare shared tools before workers start.
The baseline provides the **Azure CLI Bicep component**, not a standalone `bicep` executable.
Use `az bicep build/lint` below. If a prerequisite is missing, report the exact gap and stop for coordinated setup;
do not install shared SDKs or repair PATH from a scenario worker.

---

## 1. Pre-Deployment Validation Gates

Apply the [reusable support and creation contract](
../hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
The conductor performs one schema/architecture/policy-and-wiring Creation review under stage key
`local-validation` and file `local-validation.json`, with `executionOwner: "conductor"` and `checksRequired: false`.
Evidence-backed passed assessments may replace command checks only for requirements, architecture,
application and Creation review. Do not dispatch a separate local-validation specialist or require local
mocked/unit/integration/client/UI scenario tests, SDK, Docker or Checkov.
Compile/policy commands still require real execution evidence. Reuse unchanged component evidence.
Build the app once on the authorized cloud path or reuse a reviewed unchanged image, then verify after deployment.
Live-validation depends on deployment and both diagrams; diagram rendering does not block Bicep/application.
Retain effective deployer/workload access, real Foundry/business/error and explicit network/data acceptance.
Apply the [delayed-observation exceptions](
../hack-builder-workflow/SKILL.md#deployment-completion-and-delayed-observations).
Do not make log-ingestion latency or a null diagnostic destination selector a global deployment gate.
Record pending telemetry separately with sourced wait/manual-check instructions and relay `userMessages` in chat.
Container Apps diagnostic changes can take up to 90 minutes; system logs require a natural platform event.
Noncritical monitoring observations may remain pending with explicit limitations. Required functional/access
checks may not be deferred into a passing suitability receipt. Wrong routing, denials and actual failures need repair.

First enforce the [repository resource policy](
../hack-builder-workflow/references/allowed-azure-resources.md) against the compiled ARM template:
`python scripts\resource_policy.py <compiled-reference.json> --reference`.
Use the default checker without `--reference` for Skillable delivery templates.
This is a local hard gate, not live Azure Policy enforcement. Unresolved regions, versions,
caps and unprovable constrained expressions block the affected deployment.
Review script-created resources, ownership, authentication and synthetic data separately.

Independent pre-deployment checks must pass before their dependent operation.
Generated IDs/endpoints, account/image existence and logs are checked after their producer; disclose ordering
in the deployment review rather than making them circular readiness prerequisites.

> [!CAUTION]
> **GATE FAILURE POLICY**: A failed required check still blocks its dependent operation.
> Diagnose and repair generated code/configuration within existing authority before requesting user input.
> Continue independent local preparation, including a proposed repair and its cost, without another approval.
> Apply [authorization continuity and consolidated review](
> ../hack-builder-workflow/SKILL.md#authorization-continuity-and-consolidated-review).
>
> Reuse actual matching grants; a later read-only grant is not itself a revocation.
> A user's confirmation of a specific readiness request covers its stated target and reads; a later what-if-only
> grant does not revoke it. Do not infer consent for Entra operations, deployment writes or other targets.
> Agent-written summaries and derived receipts are not user restrictions.
> When missing authority, a material scope change or an observed external denial remains, present one focused
> review with the exact failed operation, affected scope, proposed remediation and incremental/total cost.
> Never offer to skip a required security or acceptance check, assume unknown availability, or bypass a denial.

Perform authorized readiness and what-if checks before the deployment review where possible. If read authority
is missing, request the remaining same-target Azure checks together; keep Entra and write operations separate.
Report stale or unknown evidence, denied reads and actual Azure ineligibility distinctly.

### Gate Sequence

```text
Gate 1: Authentication    → az login / azd auth status
Gate 2: Subscription      → correct subscription selected
Gate 3: Template          → compilation, policy and schema/wiring review
Gate 4: Parameters        → required params resolve to concrete values
Gate 5: Resource Providers → all needed providers registered
Gate 6: What-If           → semantic review of changes, deletes, RBAC and limitations
```

---

## 2. Gate 1 — Authentication Check

### Azure CLI

```powershell
# Check if logged in
$account = az account show 2>$null | ConvertFrom-Json
if (-not $account) {
    Write-Error "Not authenticated. Run 'az login' first."
    exit 1
}
Write-Host "Authenticated as: $($account.user.name)"
Write-Host "Tenant: $($account.tenantId)"
```

### Azure Developer CLI

```powershell
# Check azd authentication
azd auth login --check-status
```

### Expected Output

| Field                      | Check                                |
| -------------------------- | ------------------------------------ |
| `user.name` or `user.type` | Non-empty; matches expected identity |
| `tenantId`                 | Matches the target tenant            |
| `state`                    | `Enabled`                            |

> [!WARNING]
> Service principal authentication (`user.type: "servicePrincipal"`) may have
> restricted permissions compared to interactive login. Verify RBAC before proceeding.

---

## 3. Gate 2 — Subscription Context

### Verify Correct Subscription

Reuse a successful System identity report as the selected target. Compare it with the current Azure CLI/azd
context and the authorized scenario target; do not ask for confirmation again when they match.
The System report does not authorize Azure reads, changes or deployment.

```powershell
# Show current subscription
az account show --query "{Name:name, SubscriptionId:id, State:state}" -o table

# List all available subscriptions
az account list --query "[].{Name:name, SubscriptionId:id, IsDefault:isDefault}" -o table
```

If the contexts conflict, report the mismatch and ask which target is intended. Never change shared CLI defaults
automatically; use explicit scope for authorized operations after the mismatch is resolved.

### Validation Checks

| Check                       | Command                                                          | Expected                |
| --------------------------- | ---------------------------------------------------------------- | ----------------------- |
| Subscription state          | `az account show --query "state" -o tsv`                         | `Enabled`               |
| Spending limit              | `az account show --query "spendingLimit" -o tsv`                 | Not `On` for production |
| Subscription ID matches env | Compare `az account show --query "id"` with `azd env get-values` | Match                   |

> [!IMPORTANT]
> Verify the subscription before deploying, but do not repeat a matching target decision.
> Missing or conflicting identity and missing deployment authorization remain blockers.

---

## 4. Gate 3 — Template Validation

### Bicep Build (Syntax Check)

```powershell
# Build main template (transpiles to ARM JSON)
az bicep build --file generated-scenarios/{project}/infra/main.bicep

```

Check the exit code and diagnostics from `az bicep build`; output alone is not a success/failure signal.
Compile the changed entrypoint and transitive modules once; reuse unchanged evidence.
Surface errors and assess warnings explicitly. Separate lint execution is optional maintenance, not a receipt gate.

### Bicep Lint (Best Practice Check)

```powershell
# Lint the main template
az bicep lint --file generated-scenarios/{project}/infra/main.bicep
```

Linting checks against `bicepconfig.json` rules. Common lint warnings:

| Rule                                  | Severity | Meaning                                                |
| ------------------------------------- | -------- | ------------------------------------------------------ |
| `no-unused-params`                    | Warning  | Parameter defined but not used                         |
| `no-unused-vars`                      | Warning  | Variable defined but not used                          |
| `secure-parameter-default`            | Error    | Secure param has a default value                       |
| `adminusername-should-not-be-literal` | Warning  | Admin username is hardcoded                            |
| `no-hardcoded-env-urls`               | Warning  | Uses `management.azure.com` instead of `environment()` |

### ARM Template Validation API

Application Insights' [bounded provider-managed defaults](
../hack-builder-workflow/references/allowed-azure-resources.md#application-insights-provider-managed-monitoring)
are allowed by central policy and need not exist before provisioning. Do not declare them in ARM or treat
their expected automatic creation as an unlisted-resource blocker. After separately authorized provisioning,
collect actual component/rule/group records and validate with
`resource_policy.py <compiled-reference.json> --reference --application-insights-inventory <inventory.json>`.
Verify those records against reviewed targets and deployed outputs; never substitute a static check for live proof.
Unexpected configurations or unverified reads still block completion.

```powershell
# Validate against Azure Resource Manager (without deploying)
az deployment group validate `
  --resource-group {rg-name} `
  --template-file generated-scenarios/{project}/infra/main.bicep `
  --parameters generated-scenarios/{project}/infra/main.bicepparam
```

This calls the ARM validation endpoint which checks:

- Template schema validity
- Parameter type correctness
- Resource API version availability
- Cross-resource reference resolution

---

## 5. Gate 4 — Parameter Validation

### Check Required Parameters

```powershell
# Extract parameters from the Bicep file
az bicep build --file generated-scenarios/{project}/infra/main.bicep --stdout | `
  ConvertFrom-Json | `
  Select-Object -ExpandProperty parameters | `
  ForEach-Object { $_.PSObject.Properties } | `
  Select-Object Name, @{N='Type';E={$_.Value.type}}, @{N='Default';E={$_.Value.defaultValue}} | `
  Format-Table
```

### Verify .bicepparam File

```powershell
# Ensure the parameter file exists
Test-Path generated-scenarios/{project}/infra/main.bicepparam

# Verify it references the correct template
Get-Content generated-scenarios/{project}/infra/main.bicepparam | Select-Object -First 1
# Expected: using 'main.bicep'
```

### Common Parameter Issues

| Issue                      | Symptom                             | Fix                                    |
| -------------------------- | ----------------------------------- | -------------------------------------- |
| Missing required parameter | `The parameter 'X' is required`     | Add to `.bicepparam` file              |
| Wrong type                 | `Expected type 'string', got 'int'` | Correct the value type                 |
| Invalid allowed value      | `Not in allowed values list`        | Check `@allowed()` decorator           |
| Secure param in plain text | Lint error                          | Use Key Vault reference or `@secure()` |

### Resolve Deployment Parameters Before Azure Calls

First resolve [builder-owned resource-group targets](
../hack-builder-workflow/SKILL.md#builder-owned-resource-group-targets) using the shared local target helper.
A new resource-group name is builder-owned configuration, not a required business answer.
Preserve actual reviewed targets and local azd settings; do not ask the user to invent a name.
If the planned group does not exist, keep an existing group-scoped validation/what-if pending as an
installation dependency and disclose it in the consolidated review. For a policy-compliant subscription
reference wrapper, attempt subscription what-if only within its actual authorized scope, with the reviewed
group name and concrete parameters. It can fail or omit nested changes while the group is absent.
Never mark omitted, ignored or unresolved changes as passed. Never create a group under read-only authority
or report the dependency as a missing user input.

Inspect the compiled template and the exact parameter source used by the planned command.
Resolve every required parameter, including environment-variable references and placeholders
in JSON parameter files, before running ARM validation or what-if. Raw `az deployment` commands
do not expand azd substitutions such as `${AZURE_PRINCIPAL_ID}`. Do not pass unresolved,
empty, placeholder, or invented values and do not claim a dependent check passed.

For a `principalId` parameter used to grant the signed-in deployment user access, confirm the
Azure CLI and azd identities match the authorized target, then resolve that user's Entra object
ID through an already-authorized read-only identity lookup (for example,
`az ad signed-in-user show --query id --output tsv`). This directory read is separate from ARM
what-if authorization. If it is not authorized or is denied, keep only the dependent exact-template
what-if pending and request the narrowly scoped read permission in the consolidated review; never
ask the user to copy an ID the authenticated tooling can resolve. Do not use the workload identity
or a service principal as a substitute for the intended human administrator.

Before Gate 6, verify that each required value is concretely supplied to the exact ARM command
or generated parameter file, and that its subscription, resource group, region, template and
principal match the reviewed scenario target. Use azd only when its selected environment actually
provides the needed values; an absent environment or unresolved parameter file is not a successful
preflight. Stop before the cloud call if any required input remains unresolved.

---

## 6. Gate 5 — Resource Provider Registration

### Check Required Providers

Every Azure service requires its resource provider to be registered in the subscription.

```powershell
# Check if a specific provider is registered
az provider show --namespace Microsoft.Web --query "registrationState" -o tsv

# Check multiple providers at once
$providers = @(
    "Microsoft.Web",
    "Microsoft.ServiceBus",
    "Microsoft.Storage",
    "Microsoft.KeyVault",
    "Microsoft.OperationalInsights",
    "Microsoft.Insights",
    "Microsoft.App",
    "Microsoft.ManagedIdentity",
    "Microsoft.Authorization"
)

foreach ($p in $providers) {
    $state = az provider show --namespace $p --query "registrationState" -o tsv 2>$null
    Write-Host "$p : $state"
}
```

### Register Missing Providers

```powershell
# Register a provider (takes 1-5 minutes)
az provider register --namespace Microsoft.Web --wait

# Batch register
$providers | ForEach-Object {
    Write-Host "Registering: $_"
    az provider register --namespace $_ --wait
}
```

### Common Resource Providers by Service

| Azure Service           | Resource Provider               |
| ----------------------- | ------------------------------- |
| App Service / Functions | `Microsoft.Web`                 |
| Service Bus             | `Microsoft.ServiceBus`          |
| Key Vault               | `Microsoft.KeyVault`            |
| Storage                 | `Microsoft.Storage`             |
| Log Analytics           | `Microsoft.OperationalInsights` |
| Application Insights    | `Microsoft.Insights`            |
| Container Apps          | `Microsoft.App`                 |
| Managed Identity        | `Microsoft.ManagedIdentity`     |
| Role Assignments        | `Microsoft.Authorization`       |
| Cosmos DB               | `Microsoft.DocumentDB`          |
| SQL Server              | `Microsoft.Sql`                 |
| Event Hubs              | `Microsoft.EventHub`            |
| API Management          | `Microsoft.ApiManagement`       |
| Cognitive Services      | `Microsoft.CognitiveServices`   |

---

## 7. Gate 6 — What-If Analysis

### Run What-If

Run Gate 6 only after Gate 4 has verified concrete parameter values for this exact
template invocation. A successful local build or a parameter file containing environment
variable placeholders does not prove ARM received valid values.
Select the command matching the actual template scope and confirmed subscription. Azure what-if may
require the same Azure permissions as deployment, even though what-if does not itself deploy resources.
Authorization to preview is not permission to deploy; an azd preview can separately perform initialization
writes. Review actual `Ignore`, unresolved nested-resource and provider limitations, not just error counts.
Azure CLI versions before 2.75.0 do not show what-if diagnostics for unanalyzed parts; without
adequate diagnostics and independently verified coverage, an apparently complete preview is not proof.
If the exact workload changes cannot be evaluated, keep the dependent readiness gate pending.

```powershell
# Resource group scoped
az deployment group what-if `
  --resource-group {rg-name} `
  --template-file generated-scenarios/{project}/infra/main.bicep `
  --parameters generated-scenarios/{project}/infra/main.bicepparam

# Subscription scoped
az deployment sub what-if `
  --location {reviewed-deployment-record-location} `
  --template-file generated-scenarios/{project}/infra/main.bicep `
  --parameters generated-scenarios/{project}/infra/main.bicepparam
```

### What-If Validation Criteria

| Check                             | Pass Criteria                                                         |
| --------------------------------- | --------------------------------------------------------------------- |
| No unexpected `Delete` operations | Zero resources being deleted (unless intentional)                     |
| Resource count matches plan       | Number of `Create` operations aligns with `04-implementation-plan.md` |
| No `Error` status resources       | All resources can be evaluated                                        |
| Region correctness                | Resources deploy to the expected region                               |

### Automated What-If Parsing

```powershell
# Save what-if output for analysis
$whatif = az deployment group what-if `
  --resource-group {rg-name} `
  --template-file generated-scenarios/{project}/infra/main.bicep `
  --parameters generated-scenarios/{project}/infra/main.bicepparam `
  --no-pretty-print 2>&1

# Check for destructive changes
if ($whatif -match "Delete") {
    Write-Warning "DESTRUCTIVE CHANGES DETECTED - Review before proceeding"
}
```

---

## 8. Post-Deployment Validation

### Private management access acceptance

Apply [private-workload management access](
../hack-builder-workflow/SKILL.md#private-workload-management-access) separately to human and automation paths.
Private Blob containers do not require a private management network or local Azure emulation.
Check the permitted deployed data/access path, not an invented management VM/Bastion topology.
Explicit private-only requirements remain binding; incompatible delivery resources must have blocked design,
not become a new validation prerequisite. Keep author-only networking separate from delivery acceptance.
Within authorized Azure scope, prove the actual required operations:

- The operator's documented browser/CLI path reaches the required service and performs an authenticated operation.
- CLI/SDK resource administration and safe data-plane read/write/manage probes succeed using the deploying user's
  own Azure credentials, not the workload managed identity. Apply the full access matrix below.
- Publishing/initialization and real backend agent calls succeed through their separate workload identity path.
- Anonymous/wrong-role data access is denied as designed. Test outside-network denial only when the permitted
  design requires it; record denial as a negative case, not a successful allowed-path test.

Record host, principal, endpoint/operation, timestamp, result and disposable-data cleanup without secrets.
DNS/TLS success or a provisioned resource alone does not establish operator access.
An expected negative test does not excuse a backend agent-call 403.
Missing or unverified human administration blocks reference completion and suitability review.

### Deployment-user full scenario access acceptance

Apply the hard [deployment-user full scenario access](
../hack-builder-workflow/SKILL.md#deployment-user-full-scenario-access) requirement.
Verify every row of the architecture's deployment-user access matrix using the confirmed user's
Microsoft Entra credentials and the documented management-network path.
Check effective control-plane administrative permissions and perform real data-plane list/read and safe
create/update/delete probes with disposable data, including IoT Hub device registry/twin access when selected.
Check service-native grants as well as Azure RBAC; a role-assignment listing alone does not prove usable access.
Record the principal, resource scope, operation, result and test-data cleanup in the deployment summary.
Use bounded retries for propagation; denied, unverified or incomplete user access blocks reference completion
and suitability review. Never substitute workload-identity success, service keys or app sign-in for these checks.
Run separate workload managed-identity acceptance too; user administration rights must not be copied to workloads.

### Agentic business workflow acceptance

Read the confirmed [pattern contract](../az-scenario-requirements/references/agentic-patterns.md).
Within authorized deployment scope, invoke the real app/Foundry path and verify the
industry/unit business result, selected roles, route/handoff/aggregation decisions,
state, grounding/tools, deterministic controls and action receipts.
Test one coordination-specific failure and applicable approval/recovery behavior
against the contract's numeric limits or explicit pass/fail conditions.
Retain correlated, redacted traces and exact results in the deployment summary;
set `checks.agenticWorkflow` only after these checks pass. Provisioning, local tests
and a plausible final answer alone do not prove this behavior.

### Resource Provisioning State

All resources must reach `Succeeded` state:

```powershell
# Check all resources in the group
$resources = az resource list `
  --resource-group {rg-name} `
  --query "[].{Name:name, Type:type, State:provisioningState}" -o json | ConvertFrom-Json

$failed = $resources | Where-Object { $_.State -ne "Succeeded" }
if ($failed) {
    Write-Error "Resources not in Succeeded state:"
    $failed | Format-Table
} else {
    Write-Host "All $($resources.Count) resources provisioned successfully."
}
```

### Deployment Output Capture

```powershell
# Get deployment outputs (endpoints, keys, connection strings)
az deployment group show `
  --resource-group {rg-name} `
  --name {deployment-name} `
  --query "properties.outputs" -o json
```

### Connectivity Validation

```powershell
# Test App Service endpoint
$url = az webapp show --name {app-name} --resource-group {rg-name} --query "defaultHostName" -o tsv
Invoke-WebRequest -Uri "https://$url" -Method Head -UseBasicParsing

# Test Function App endpoint
$url = az functionapp show --name {func-name} --resource-group {rg-name} --query "defaultHostName" -o tsv
Invoke-WebRequest -Uri "https://$url" -Method Head -UseBasicParsing
```

---

## 9. Validation Report Format

Generate a structured validation report for the deployment summary:

```markdown
## Validation Results

| Gate               | Status  | Details                         |
| ------------------ | ------- | ------------------------------- |
| Authentication     | ✅ PASS | user@contoso.com, Tenant: xxxx  |
| Subscription       | ✅ PASS | Visual Studio Enterprise (xxxx) |
| Template Build     | ✅ PASS | 0 errors, 0 warnings            |
| Template Lint      | ⚠️ WARN | 2 warnings (non-blocking)       |
| Parameters         | ✅ PASS | All required params provided    |
| Resource Providers | ✅ PASS | 7/7 registered                  |
| What-If            | ✅ PASS | 12 creates, 0 deletes           |
```

### Status Legend

| Status  | Meaning            | Blocks Deployment?                  |
| ------- | ------------------ | ----------------------------------- |
| ✅ PASS | Gate passed        | No                                  |
| ⚠️ WARN | Non-critical issue | No (but document in summary)        |
| ❌ FAIL | Critical issue     | **Yes** — must fix before deploying |

---

## 10. Common Validation Failures

> [!IMPORTANT]
> Repair in-scope technical failures directly. Escalate only missing authority, a material design change,
> a genuine business decision or an observed external blocker. Report all related unresolved items together.
> Do not install shared tools, change shared defaults or register providers without applicable authorization.

| Failure | Agent-owned next action | Escalation boundary |
| --- | --- | --- |
| Missing/mismatched sign-in or target | Reuse CLI metadata; identify the actual mismatch | User sign-in/target choice |
| Bicep compilation error | Repair generated source and rerun local build/lint | Required design change |
| Missing/broken CLI component | Report remedy; continue independent local work | Host setup permission |
| Missing parameter | Resolve configuration or capture generated output | Genuine missing input |
| Provider not registered | Include registration in scope; execute only if authorized | Missing registration authority |
| Unexpected what-if deletes | Repair naming/source errors and rerun within authority | Intentional destructive change |
| Resource still Creating | Inspect authorized logs/status; use bounded waits | Actual allocation/service failure |
| Forbidden access | Inspect authorized RBAC/network evidence; check propagation | Missing rights or scope |
| Endpoint 404/503 | Diagnose startup/configuration and repair within scope | External blocker or material change |
| No private execution host | Prepare local design/cost; defer unauthorized discovery | New host/network scope |
