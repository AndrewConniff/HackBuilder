---
name: az-azure-deploy
description: "Deployment patterns, azd usage, rollback procedures, and post-deployment validation for Azure infrastructure projects."
compatibility: Works with Claude Code, GitHub Copilot, VS Code, and any Agent Skills compatible tool.
license: MIT
metadata:
  author: petender
  version: "1.0"
  category: azure-deployment
---

# Azure Deploy Skill

Deployment patterns and procedures for Azure infrastructure provisioned
via Bicep templates and the Azure Developer CLI (azd). Covers the full
deployment lifecycle: pre-flight checks, execution strategies, post-deployment
validation, rollback, and cleanup.

## Bounded deployment execution and scope

`az-07-deployment` executes the preparation-only or authorized deployment task issued by the conductor.
Follow the [delegation contract](../hack-builder-workflow/references/delegation-contract.md).
Return scope/results to the conductor; do not delegate, rewrite infra/app files or update shared progress.
Read the
[workflow contract](../hack-builder-workflow/SKILL.md) and
[preserved deployment detail](./references/historical-deployment.md) as needed.
Historical personas, tool declarations and handoffs are inactive.
Apply the [reusable support and creation contract](
../hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).

Deployment consent does not override the [mandatory resource policy](
../hack-builder-workflow/references/allowed-azure-resources.md).
Require the compiled-template resource check and the non-ARM policy review before provisioning.
Do not introduce forbidden infrastructure through setup/publishing scripts or recovery steps.

Default to **reference** scope. Never require a hack contract or manifest for
root reference deployment. A separate explicit event-deployment request and
validated packages are prerequisites for event scope. Require an application
URL only if the starter actually includes a deployed application.

For event scope, verify both audiences against the confirmed [learner and coach provisioning inventory](
../hack-builder-workflow/SKILL.md#learner-and-coach-provisioning-inventory).
Install and test every preprovided support app, synthetic dataset, loader and access dependency for coach and each team.
Do not defer those dependencies to undocumented learner work or apply historical blanket Foundry-omission guidance.
Preserve the intended incomplete agent exercises; working support behavior is not proof of completed learner agents.

The portal only hands off to VS Code and visualizes progress. Perform authorized readiness/what-if in that session.
Return exact targets, actual what-if, cost and required directory operations
for the conductor's deployment scope review.
**Approve Azure deployment scope** authorizes only the reviewed installation; do not ask again for in-scope retries.
Preparation-only tasks perform no cloud writes; deployment tasks require the current review-bound deployment decision.
Honor existing explicit local-only or otherwise restricted instructions.
Do not execute Azure operations outside recorded scope/permission.
Include source upload, registry/image, permissions, cloud build/rollout ordering and cost in this same review.
After actual approval, build once on that path or reuse a reviewed unchanged image, without per-command approvals.
Use `scripts\remote_container_build.py` to prepare or execute the recorded build; `--execute` checks existing approval.
Keep its passed, current-source evidence under `remoteBuild` in `deployment-result.json`.
Do not roll out after a failed/unverified build or unreviewed image. A plan/assessment is not build success.
Local scenario test suites are not gates; verify real behavior after deployment.
Apply the workflow's [delayed-observation exceptions](
../hack-builder-workflow/SKILL.md#deployment-completion-and-delayed-observations).
After successful provisioning, logging/telemetry propagation does not block independent authorized rollout.
Return sourced, evidence-backed `deferredChecks` and relay the helper's `userMessages` in chat, including the
expected wait and manual validation. Do not redeploy unchanged settings just to force a readback or table.
Access/readiness waits stop only their real consumers; failed producers, denials and security errors are not waived.
The registry build operation needs actual authorization beyond merely having registry push access.
List initialization-host dependencies separately; remote compilation does not move local hooks automatically.
Apply [authorization continuity and consolidated review](
../hack-builder-workflow/SKILL.md#authorization-continuity-and-consolidated-review).
Reuse actual matching grants; a later read-only grant is not itself a revocation.
Agent-written summaries or derived authorization files cannot revoke user consent.
Prepare local repair proposals and costs before asking; defer unauthorized cloud operations, not local preparation.
Review only missing authority or material additions, including any new private execution host and incremental cost.
In a noninteractive job, persist **decision required** and stop if consent,
authentication or target details are missing; never infer a decision from
`--no-ask-user` or tool-permission flags.

### Failed deployment and portal retry

Distinguish an in-scope retry inside the current authorized task from a failed/blocked task returned to the conductor.
Apply [phase persistence and repair](
../hack-builder-workflow/references/delegation-contract.md#phase-persistence-and-repair).
Continue evidence-based in-scope diagnosis, repair and retries until deployment acceptance passes, without another
routine approval. Bound individual waits/backoff, not the number of useful repairs; never repeat an unchanged
failure indefinitely or bypass denials. A correctable failure is not itself a reason to end the task.
For a returned failure, preserve the actual azd error and partial-resource observations, and provide a concrete
repair proposal. The conductor delegates owner repairs and performs Creation review of affected changes.
A failed/blocked return alone does not revoke unchanged fingerprint-bound authority: reuse current same-scope
consent. Changed scope/security/cost/targets, infrastructure or explicit review artifacts require a fresh affected
review. If explicit `details.retry` is supplied, that new review requires exact current consent; never infer it.
If repair is still blocked by permissions, policy or capacity, report the blocker; do not offer a success-shaped
retry review. Scope expansion always needs its explicit current review and real host/Azure permissions.

After repairing a platform failure that another scenario could hit, add it to
[known-issues.json](../hack-builder-workflow/assets/known-issues.json) with its evidence, then run
`python scripts\known_issues.py --write-doc`, so the next design avoids it.

Apply [sample application accounts and Azure resource access](
../hack-builder-workflow/SKILL.md#sample-application-accounts-and-azure-resource-access).
Sample login uses local app accounts; no Entra admin-consent step is part of the default installation.
Generate separate private participant/coach access files and verify they are excluded from public outputs.
Install the reviewed workload managed-identity and deploying-admin RBAC assignments before dependent
ingestion, initialization and acceptance. A role-assignment denial is a scoped blocker, not a key-auth fallback.
When migrating an existing sample, deploy working application authentication before disabling platform
authentication; never expose an unauthenticated transition or trust formerly platform-injected headers.

For explicitly required non-default directory integrations only, apply the workflow's
[scenario-owned application identity setup](../hack-builder-workflow/SKILL.md#scenario-owned-application-identity-setup)
before deployment depends on SPA/API client IDs. Reuse the recorded registration choice and approved
installation plan. Run authorized scenario-local setup, capture verified IDs automatically and feed azd outputs.
Do not introduce another installer-choice decision or assume tenant-administrator involvement without evidence.
ARM what-if does not cover directory mutations; include them in the consolidated scope review rather than
interpreting read-only preparation as write permission. Honor an explicitly selected administrator-managed route.
Solution-created client/object IDs, endpoints and installation receipts are deployment outputs, not user inputs.
Do not request them through portal business decisions. Execute the approved producer step, retain and validate
its structured outputs, then supply dependent azd configuration automatically.
Before creation, distinguish pending identity-dependent checks from independent read-only preparation.
Missing generated IDs alone must not force an administrator handoff, manual receipt or local-only fallback.
Real authorization/policy failures remain explicit blockers; never fabricate IDs or bypass directory restrictions.

For private services, consume the architecture's
[private-workload management access](../hack-builder-workflow/SKILL.md#private-workload-management-access).
Run publishing, initialization and acceptance from the designed connected execution host.
Install the reviewed human browser/CLI administration path as well as unattended automation.
Verify operator entry and the deploying user's private resource/data access; a successful Run Command is not enough.
Record the private host and sign-in steps in the operator runbook without publishing credentials.
Validate real DNS/TLS and authenticated data-plane access there, not only local route metadata.
Do not mark an absent designed execution path as a routine user workstation prerequisite: report the design gap,
propose its consolidated repair/cost and obtain any missing scope authorization before creating management resources.
Do not reopen public service access or bypass a host denial to make deployment succeed.

> [!CAUTION]
> **MANDATORY DEPLOYMENT POLICY**
>
> 1. **Respect scope and gates**: Follow the FBC Builder workflow contract.
>    Attempt `azd up` only for the authorized reference or event scope after
>    authentication, policy, preflight and user-confirmation gates pass.
>    Tooling blockers (missing CLI, extension errors, auth issues) must be resolved
>    or escalated to the user — never used as a reason to autonomously skip deployment.
> 2. **Agent owns in-scope repairs**: Diagnose failures, correct generated configuration/code and retry
>    within the reviewed installation scope. Retain errors and results; do not ask permission for each repair.
>    A failed attempt does not itself revoke matching deployment authority. Reuse an existing explicit grant
>    for an in-scope retry, while respecting actual user restrictions and host, tenant or Azure denials.
>    Never delete unrelated resources, weaken security or expand permissions as a repair.
> 3. **Escalate real blockers**: Stop only when existing authority cannot resolve the observed failure,
>    or a material departure from the approved design needs a decision. Do not call a failed deployment successful.

---

## 1. Deployment Strategy Selection

Use the workflow's [reference deployment method](
../hack-builder-workflow/SKILL.md#reference-deployment-method): Bicep through `azd up` or `azd provision`
for initial provisioning, retries and reconciliation in reference and event scope. `azd deploy` publishes application code;
it does not replace infrastructure provisioning. Verify the selected azd environment and reviewed target
before every attempt.

Never bypass azd with `az deployment group create`, `az deployment sub create`,
`New-AzResourceGroupDeployment`, other PowerShell template deployment cmdlets or equivalent REST/SDK writes,
including in hooks. A compiled Bicep JSON template is not the Skillable export and is not a direct
FBC deployment route. Never execute the Skillable export or its wrapper for an actual FBC deployment.
Bicep build, policy checking, authorized `validate`, `what-if` and deployment
operation reads remain valid. Approved non-template setup and image publication remain distinct.
An ARM-only reference must follow the workflow's migration boundary; do not fabricate azd wiring.

After a partial failure, inspect authorized deployment operations and resource state, retain the exact error,
and repair Bicep, ordering or azd configuration within the reviewed scope. For a provider conflict, wait for
the in-flight operation to settle before retrying through azd; if it persists, report the blocker.
Preserve the reviewed target, environment and parameters, preview material changes, and do not duplicate
resources or weaken security. Record actual commands and outcomes, including failures, in the deployment summary.

---

## 2. Azure Developer CLI (azd) Patterns

### First-Time Setup

```powershell
# Verify azd is installed
azd version

# Initialize environment (first time only)
cd generated-scenarios/{project}
azd init

# Set environment name
azd env new {project}-{env}
azd env set AZURE_LOCATION {validated-region}
```

### azd up — Full Deployment

`azd up` provisions infrastructure AND deploys application code in one step:

```powershell
cd generated-scenarios/{project}

# Interactive mode (prompts for subscription, location)
azd up

# Non-interactive mode (CI/CD or automated runs)
azd up --no-prompt
```

### azd provision — Infrastructure Only

When you only need to deploy Bicep templates without application code:

New references use the policy-bounded subscription wrapper and one reviewed group. The module
and azd parameter values must target that same group; verify the exact deployed template and
target in the review. Skillable ARM remains a separate group-scoped delivery artifact.
An authorized subscription what-if may be attempted before group creation, but absent or unresolved
nested changes are not a successful full preview. What-if can require deployment-equivalent Azure
permissions; a preview request is not authorization to write.

For a resource-group-scoped template, `azd provision --preview` may offer to create a missing group
during initialization before ARM what-if runs. This is an Azure write, even though what-if itself is a preview.
The [azd 1.41 provider](https://github.com/Azure/azure-dev/blob/d277f37ccfe19749cae4b21bd72fc0fbf19c4f5c/cli/azd/pkg/infra/provisioning/bicep/bicep_provider.go#L328-L332)
and [resource-group prompt](https://github.com/Azure/azure-dev/blob/d277f37ccfe19749cae4b21bd72fc0fbf19c4f5c/cli/azd/pkg/prompt/prompter.go#L291-L367)
show this behavior. Verify the installed version and target; never allow creation under read-only consent.
Reuse matching existing write authorization or obtain the narrowly scoped missing authorization first.

```powershell
# Preview changes before provisioning
azd provision --preview

# Provision infrastructure
azd provision
```

### azd deploy — Application Only

When infrastructure exists and you need to push application code:

```powershell
azd deploy
```

For a Container Apps service, verify the registry endpoint from the scenario
root with the intended azd environment selected before publishing:

```powershell
$registryEndpoint = azd env get-value AZURE_CONTAINER_REGISTRY_ENDPOINT
az acr show --name <registry-name> --resource-group <resource-group> --query loginServer -o tsv
```

The values must match. If the azd value is missing or differs, inspect the
`AZURE_CONTAINER_REGISTRY_ENDPOINT` Bicep output and the selected azd environment.
Do not assume the registry name is a usable endpoint or rely on a one-off local
environment edit as the only fix. If correcting the output requires provisioning,
review the resulting changes and stay within existing authorization before retrying
the application deployment.

### azure.yaml Structure

The `azure.yaml` file must be in `generated-scenarios/{project}/` root:

```yaml
name: tdd-azd-{project}
metadata:
  template: tddazd-{project}@1.0.0
infra:
  provider: bicep
  path: ./infra
```

> [!IMPORTANT]
> The `infra.path` must point to the directory containing `main.bicep`.
> For this project, that's `./infra` (relative to `generated-scenarios/{project}/`).

### azd Environment Variables

| Variable                | Purpose               | Example             |
| ----------------------- | --------------------- | ------------------- |
| `AZURE_LOCATION`        | Default Azure region  | `eastus2`           |
| `AZURE_SUBSCRIPTION_ID` | Target subscription   | `xxxxxxxx-xxxx-...` |
| `AZURE_ENV_NAME`        | Environment name      | `dev`               |
| `AZURE_RESOURCE_GROUP`  | Target resource group | `rg-funcsbweb-dev`  |

Set via:

```powershell
azd env set AZURE_LOCATION {validated-region}
azd env set AZURE_ENV_NAME dev
```

---

## 3. What-If Analysis

### Interpreting What-If Results

| Change Type   | Symbol       | Meaning                               | Action                        |
| ------------- | ------------ | ------------------------------------- | ----------------------------- |
| **Create**    | `+` (green)  | New resource will be created          | Review for expected resources |
| **Delete**    | `-` (red)    | Resource will be removed              | Verify this is intentional    |
| **Modify**    | `~` (purple) | Existing resource will be updated     | Check which properties change |
| **No Change** | `=` (gray)   | Resource exists, no updates needed    | Expected for idempotent runs  |
| **Deploy**    | `!` (yellow) | Resource type doesn't support what-if | Manual verification needed    |

### What-If Best Practices

- Always run what-if before the first deployment to a new environment
- Compare resource counts against the implementation plan
- Flag any unexpected DELETE operations — these may indicate naming changes
- Resources showing `Deploy` (unsupported) need manual validation post-deployment

---

## 4. Post-Deployment Validation

### Resource Existence Check

```powershell
# List all resources in the group
az resource list --resource-group {rg-name} --output table

# Count resources (compare against implementation plan)
az resource list --resource-group {rg-name} --query "length(@)"
```

### Provisioning State Check

```powershell
az resource list `
  --resource-group {rg-name} `
  --query "[].{Name:name, Type:type, State:provisioningState}" `
  --output table
```

All resources should show `Succeeded`. Any `Failed` or `Creating` states require investigation.

### Service-Specific Health Checks

| Service       | Command                                                                                                                 | Expected    |
| ------------- | ----------------------------------------------------------------------------------------------------------------------- | ----------- |
| App Service   | `az webapp show --name {n} --resource-group {rg} --query "state" -o tsv`                                                | `Running`   |
| Function App  | `az functionapp show --name {n} --resource-group {rg} --query "state" -o tsv`                                           | `Running`   |
| Service Bus   | `az servicebus namespace show --name {n} --resource-group {rg} --query "provisioningState" -o tsv`                      | `Succeeded` |
| Key Vault     | `az keyvault show --name {n} --query "properties.provisioningState" -o tsv`                                             | `Succeeded` |
| Storage       | `az storage account show --name {n} --resource-group {rg} --query "provisioningState" -o tsv`                           | `Succeeded` |
| SQL Server    | `az sql server show --name {n} --resource-group {rg} --query "state" -o tsv`                                            | `Ready`     |
| Cosmos DB     | `az cosmosdb show --name {n} --resource-group {rg} --query "provisioningState" -o tsv`                                  | `Succeeded` |
| Container App | `az containerapp show --name {n} --resource-group {rg} --query "properties.provisioningState" -o tsv`                   | `Succeeded` |
| Container Env | `az containerapp env show --name {n} --resource-group {rg} --query "properties.provisioningState" -o tsv`               | `Succeeded` |
| Log Analytics | `az monitor log-analytics workspace show --workspace-name {n} --resource-group {rg} --query "provisioningState" -o tsv` | `Succeeded` |

### Deployment Outputs

```powershell
az deployment group show `
  --resource-group {rg-name} `
  --name {deployment-name} `
  --query "properties.outputs" -o json
```

---

## 5. Rollback Procedures

### Full Rollback (Delete Everything)

```powershell
# Using azd
azd down --force --purge

# Using Azure CLI
az group delete --name {rg-name} --yes --no-wait

# Purge Key Vault soft-deleted vaults (if purge protection is off)
az keyvault purge --name {kv-name} --location {location}
```

### Partial Rollback (Specific Resources)

```powershell
# Delete a specific resource
az resource delete --ids {resource-id}

# Redeploy only failed resources (phased approach)
azd provision
```

### Rollback Decision Tree

```text
Deployment failed?
├── All resources failed
│   └── az group delete (full cleanup)
├── Some resources failed
│   ├── Fix template → redeploy
│   └── Delete failed resources → redeploy
└── Deployment succeeded but misconfigured
    ├── Fix parameters → redeploy (idempotent)
    └── az group delete → redeploy from scratch
```

> [!WARNING]
> Key Vault with purge protection enabled cannot be purged for 7-90 days
> (depending on `softDeleteRetentionInDays`). Plan Key Vault names carefully
> to avoid naming collisions during re-deployments.

---

## 6. Common Deployment Errors

> [!IMPORTANT]
> If a repair fails, diagnose its result and continue with the next evidence-based repair.
> Return cross-owner fixes or genuine external blockers to the conductor for coordinated recovery.
> Request a decision only when genuinely needed; do not ask users to choose a budget or region.
> Never silently skip deployment or generate a dry-run summary.

| Error | Diagnose and repair | Escalate only for |
| --- | --- | --- |
| `AuthorizationFailed` | Check exact identity, scope and required role | Missing authority or actual denial |
| `InvalidTemplateDeployment` | Bicep owner repairs, builds/lints and revalidates | Required design/scope decision |
| `QuotaExceeded` | Verify exact quota/capacity in the approved target | External capacity; no silent target change |
| `ResourceGroupNotFound` | Reconcile reviewed group creation through Bicep/azd | Missing creation authority |
| `DeploymentFailed` (nested) | Inspect failed operations; route root cause to its owner | Genuine external blocker |
| `NameNotAvailable` | Owner reconciles naming and partial state | Material scope change; preserve owned resources |
| `ResourceProviderNotRegistered` | Check registration and existing authority | Missing registration authority |
| `MissingSubscriptionRegistration` | Same registration diagnosis | Missing registration authority |
| `LinkedAuthorizationFailed` | Check identity, ordering, propagation and scope | Missing cross-scope authority |
| `Conflict` | Inspect existing operation/state; wait with backoff or repair ordering | Persistent external blocker |
| Azure CLI/extension failure | Reuse verified tooling; diagnose the exact fault | Shared installation/repair consent |
| Bicep CLI missing | Recheck the selected environment and Azure CLI component | Coordinated authorized setup |

### Detailed Error Investigation

```powershell
# List all deployment operations (shows individual resource failures)
az deployment operation group list `
  --resource-group {rg-name} `
  --name {deployment-name} `
  --query "[?properties.provisioningState=='Failed'].{Resource:properties.targetResource.resourceName, Error:properties.statusMessage.error.message}" `
  --output table
```

---

## 7. Cleanup Patterns

### Demo Teardown

```powershell
# Preferred: azd handles all cleanup including purge-protected resources
azd down --force --purge

# Alternative: delete resource group
az group delete --name {rg-name} --yes --no-wait
```

### Selective Cleanup

```powershell
# Remove specific resources while keeping others
az resource delete --resource-group {rg-name} --name {resource-name} --resource-type {type}
```

> [!TIP]
> Always use `azd down` when possible — it handles soft-deleted resources
> (Key Vault, API Management, Cognitive Services) that `az group delete` doesn't purge.
