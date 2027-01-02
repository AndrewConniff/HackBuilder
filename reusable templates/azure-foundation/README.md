# Reusable Azure support baseline

Schema/policy-prepared component, not a deployed or runtime-verified scenario.
Use the same support infrastructure and [authenticated business viewer][app] across hacks.
Change scenario data, branding and the real Foundry model/agents/tools, not the support implementation.
Follow the [resource policy][policy] and [design library][library]; neither reuse nor compilation grants consent.

## Architecture and ownership

All Bicep entry points target one existing, reviewed resource group and take a `region` input. Any Azure region
works except those in `infra\blocked-regions.json`; pass the same region to every phase. The azd foundation reads
`AZURE_LOCATION`.
They create no subscription resources, groups, networking, Azure Tables or deployment scripts.
Stable names derive from that group's ID; do not move individual phases to a different group.

| Phase | Supplied resources and settings |
| --- | --- |
| `infra\main.bicep` | One Hot Standard_LRS StorageV2 account, three private Blob containers, app UAMI, Basic ACR (`registrySku`) |
| Same foundation | PerGB2018 workspace, 30 days, 1 GB/day; workspace-based Application Insights |
| Same foundation | Consumption ACA environment, `azure-monitor`, one scoped Dedicated console/system diagnostic route |
| Same foundation | AIServices/S0 Foundry parent with SystemAssigned identity, project management on, local auth off |
| Same foundation | Foundry project, pinned chat and `text-embedding-3-small` models, data and tracing connections; `includeProject` false keeps the models on the account and leaves the project to learners |
| Same foundation | Optional AI Search (`includeSearch`), Key Vault (`requiredSecretNames`) and `scenario-events` queue (`includeQueue`) |
| `infra\foundry-project.bicep` | Shared Foundry module used by both app and agent hacks |
| `infra\coach.bicep` | Coach's own template: the full finished solution in the coach's resource group |
| `infra\viewer.bicep` | Authenticated viewer; `main.bicep` includes it once `imageDigest` is supplied |
| `infra\agents.bicep` | Agent-only hacks: see below |
| `deploy\` | `deploy_hack.py` (one-command finish), `foundry_setup.py`, `answer_check.py` (coach) |

`lifecycle.app.json` and `lifecycle.agents.json` list each step's producers and consumers; assembly copies the
fitting one to `lifecycle.json`, which Creation review validates for missing producers and first-run cycles.

## One command after the template

`azd up` runs `deploy\deploy_hack.py` as its postprovision hook (Skillable `Initialize.ps1` runs the same script).
It uploads `data\participant`, creates the spec's agent with File Search (CSV and Excel are converted to JSON),
builds the app image with ACR Tasks, creates the sign-in accounts and rolls the app out with the image and agent
name. In an azd folder (reference, coach or event) the hook stores them with `azd env set` (`FBC_IMAGE_DIGEST`,
`FBC_IMAGE_REPOSITORY`, `FBC_DISPLAY_NAME`, `FBC_AGENT_NAME`, bound in `main.parameters.json`) and runs a second
`azd provision`; the guard variable `FBC_HOOK_PHASE=rollout` stops that run repeating the hook. Direct template
deployment is not allowed there. A delivered Skillable package has no azd project, so the same script redeploys its
`azuredeploy.json`. It is safe to rerun. Learner packages have no agent instructions, so no agent is created for them.
The Foundry project identity gets Storage Blob Data Contributor at account scope (agent file upload needs it), with a
condition that excludes the reserved `coach-protected` and `challenge-heldback` containers.

Data introduced later sits in `data\challenge-NN` with an `Upload-Data.ps1`, which runs
`deploy_hack.py --challenge N`. The coach (and `azd up`) uses `--all-challenges` to load everything at once.

## Agent-only hacks

When participants only build agents, assemble `agent-foundation` (or `build_starter.py <slug> --mode agents`).
`agents.bicep` becomes `infra/main.bicep` (and `coach-agents.bicep` becomes the coach's `infra/coach.bicep`)
and provides a Foundry account and project with managed identities,
chat and `text-embedding-3-small` deployments, a private Blob data container with its project
connection, Application Insights tracing, the deployer and project role assignments, and (with `includeSearch`)
a basic AI Search service and connection. `searchSku` can be set to `standard` (S1). No app, registry or container
environment is created.
Foundry's tracing connection accepts only the Application Insights connection string, so ingestion local auth
stays on in this template; everything else is keyless.

Store supplied JSON, CSV, Excel and other **files** in the `scenario-data` container, never Azure Table Storage.
The viewer shows every file there; no per-scenario JSON conversion is needed.
Preserve original supplied files/identities and do not place coach answers or protected evaluation inputs there.
Accounts and session protection use separate `app-accounts` and `app-session-keys` private containers.
Private containers are not private-network isolation. Preserve stronger network requirements as explicit blockers.

The learner baseline follows `learnerStarts` in the spec: `agent` (default) is the account, models, a project and a bare
starter agent that the deploy step creates (no tools, no data); `project` is the project without an agent; `account` leaves
the project to learners (export with `--learners-create-project`), and the app identity gets Foundry User on the account so
it can call whatever they create. `learnerConnects: code` ships a stub `FoundryAgentClient` to learners only
(`reusable templates/dotnet-hack-app/learner-variants`). The coach template always has everything.
The chat model comes from `infra\default-model.json`: the newest full GPT per region, pinned by
`build_starter.py` (`python scripts\default_model.py` picks it). GlobalStandard, no automatic version upgrade.
Capacity values 10–50 represent about 10,000–50,000 TPM, not reserved quota; the default is 50.

The viewer uses 0.25 vCPU / 0.5 GiB, minimum zero and maximum three replicas, HTTPS ingress on port 8080.
Its `viewer` service tag matches that service key if integrated with azd. The example `azure.yaml` provisions
**foundation only**; it deliberately does not invoke an app service or fabricate the first revision.
Keep the existing lifecycle; call the separate consumer phase only after its producers complete.

## Producer-before-consumer deployment contract

`deploy_hack.py` performs steps 3–5 in order; the manual sequence below is the fallback and review record.

1. Review the exact target, operations, role grants, source upload/build costs and any required secrets.
   Verify deployment-user control-plane administration and role-assignment authority before any writes.
   For a reference, separately verify the existing group has `SecurityControl: Ignore`, preserving other tags.
1. Provision the foundation template first: storage, identities, registry, monitoring, Foundry account, project,
   models, connections and scoped roles. Wait for effective RBAC; ARM completion alone does not prove access.
1. Upload synthetic data and create the spec's agent.
1. Build a **real immutable image** in the output registry (ACR Tasks, see the [cloud build recipe][build]).
   ACR Tasks eligibility/authority is separate from AcrPush. Initialize app accounts once; keep the private
   access guides off the build host/image and never reset an existing account store.
1. Redeploy the template with `imageDigest` (64 characters, no `sha256:`) and the agent name, which adds the viewer.
1. Verify app sign-in, role boundary, data display, actual managed-identity agent invocation, image pull and monitoring.
   A homepage, compilation, image build or list of role assignments is not those runtime checks.

No phase creates directory registrations, sets shared CLI defaults or deploys merely because it was
assembled/exported. Existing scenario consent, validation and suitability gates remain.

## Identity, secrets and configuration

No Blob shared keys, registry admin credentials or anonymous data access.
Workload RBAC is separate from deploying-human RBAC, at the resource/container scopes below.
Assignments use stable IDs; reconcile actual equivalent/inherited assignments before authorized deployment.

| Principal | Role | Exact scope |
| --- | --- | --- |
| App UAMI | Storage Blob Data Reader | `scenario-data` container |
| App UAMI | Storage Blob Data Contributor | Each account/session-key container |
| App UAMI | AcrPull | Foundation registry |
| App UAMI | Foundry User | Project |
| App UAMI, genuine secrets only | Key Vault Secrets User | Optional vault |
| Project identity | Storage Blob Data Reader | `scenario-data` container |
| Deploying human | Storage Blob Data Contributor | Storage account |
| Deploying human | AcrPush | Registry |
| Deploying human | Managed Identity Operator | App UAMI |
| Deploying human | Log Analytics Reader | Workspace |
| Deploying human | Foundry User | Foundry parent (inherited by projects) |
| Deploying human, genuine secrets only | Key Vault Secrets Officer | Optional vault |

These are not full control-plane administration or unrestricted role delegation. The target's access owner must
supply and verify permitted administration/build/assignment authority; missing authority is a blocker.
No broad Owner/Contributor or additional build role is silently added. Foundry User includes broad project
data actions and a listkeys action; local auth remains disabled and no code calls listkeys.

Key Vault has seven-day soft delete and purge protection off **only for reviewed disposable labs**.
Never purge automatically. With no genuine required secrets, leave `requiredSecretNames` empty: no vault or
vault roles are provisioned. If required, initialize the named secrets through the separately authorized
data-plane operation after the actual vault URI and roles exist. No secret values enter parameters or outputs.
The viewer's optional `secretReferences` maps `{name, environmentVariable, secretName}` to ACA Key Vault
references using that same vault and UAMI. Do not override built-in identity/endpoint/telemetry settings,
store non-secret configuration in secrets, or use these references for a service-key fallback.

Foundation outputs include actual `APP_*_BLOB_URI`, `AZURE_CLIENT_ID`, registry/environment/Foundry IDs,
workspace IDs and `APPLICATIONINSIGHTS_CONNECTION_STRING`. Telemetry uses the connection string as an ordinary
app setting (no publisher role or vault). The viewer passes outputs by provider references into app settings.
Agent names/endpoints are also ordinary configuration, available only after their producer succeeds.

## Reference and portable exports

`export.py` compiles the canonical template, derives explicit audience boundaries and invokes the **existing**
`scripts\resource_policy.py`. It does not maintain a divergent ARM template or save resolved parameter values.
It requires an already installed Bicep compiler (PATH or the existing Azure CLI compiler location) and Python.
It never installs tools and refuses to replace an output file. Supply the canonical checker path explicitly
when using an assembled source copy.

Reference output retains literal `SecurityControl: Ignore` resource tags. Delivery output removes that tag
from the compiled literal tag objects; dynamic/unproven tag expressions are rejected, not silently accepted.
Learner exports constrain agent settings to empty and refuse the coach template, which is the full solution.
Every learner team and the coach deploy into their own resource groups; no Azure resources are shared.
Each export is self-contained, group-scoped ARM with inline
modules and no group creation. `python scripts\package_skillable.py <slug>` exports each audience from the
scenario's own Bicep and builds the complete Skillable repository.

From the repository root, use an existing session evidence directory outside source for compiled outputs:

```powershell
$out = 'C:\Work\SessionEvidence'
az bicep lint --file "reusable templates\azure-foundation\infra\main.bicep"
python "reusable templates\azure-foundation\export.py" --audience reference --phase foundation `
  --output "$out\foundation-reference.json" --policy-checker scripts\resource_policy.py
python "reusable templates\azure-foundation\export.py" --audience learner --phase foundation `
  --output "$out\foundation-learner.json" --policy-checker scripts\resource_policy.py
```

Inspect all parameters for the destination; the azd foundation parameter file contains environment substitutions
only, not saved source-target values. No what-if or deployment was performed during this maintenance.

## Schema and AVM fallback evidence

Public official evidence reviewed December 30, 2026 UTC. Source pin for all AVM observations:
Azure/bicep-registry-modules revision `7b4a47f359bdbf8b41889abf59be2aceecd1bce5`.
These are exact source-revision pins with observed version **families**, not invented registry patch tags.
The checker counts conditional declarations, so setting optional inputs false does not remove these conflicts.

| AVM candidate under `avm/res` | Observed family | Denied declarations in pinned source |
| --- | --- | --- |
| `storage/storage-account` | 0.33 | Locks, diagnostics, private endpoints |
| `managed-identity/user-assigned-identity` | 0.6 | Locks |
| `container-registry/registry` | 0.13 | Locks, unsupported registry children |
| `operational-insights/workspace` | 0.16 | Locks, workspace diagnostics, unsupported workspace children |
| `insights/component` | 0.8 | Locks, component diagnostics, linked storage |
| `app/managed-environment` | 0.17 | Locks, certificates, private endpoints |
| `app/container-app` | 0.23 | Locks, app auth-config, app diagnostics |
| `key-vault/vault` | 0.15 | Locks, vault diagnostics, key/secret children, private endpoints |
| `cognitive-services/account` | 0.19 | Locks, commitment plans, Defender settings, diagnostics, private endpoints |

See the [pinned official AVM source tree][avm]. Already-permitted types use the documented direct fallback,
not a policy exception. The optional direct Foundry project/model use the same parent-module assessment.
The separately bounded environment diagnostics use the [official extension schema][diagnostics].

Bicep schema-tool evidence: Storage `2025-06-01`, UAMI `2024-11-30`, ACR `2025-11-01`, RBAC `2022-04-01`;
workspace and ACA `2025-07-01`; Application Insights `2020-02-02`; diagnostics `2021-05-01-preview`;
Key Vault `2025-05-01`; Foundry account/project/deployment `2025-06-01`.
All resource fields were compiled against the installed Bicep type catalog.
Foundry parent SystemAssigned identity precedes the optional direct project, as in the
[current Foundry resource guidance][foundry]. Allowed model/version/region remain policy choices, not live capacity.
New role definitions were inspected in the full official [AI][ai-roles], [monitoring][monitor-roles],
[identity][identity-roles] and [security][security-roles] registers, including wildcards and exclusions.

## Monitoring limitations and live smoke checks

This baseline declares the policy-required route: `azure-monitor`, one environment-scoped diagnostic setting,
same-group workspace, `Dedicated`, exactly enabled `ContainerAppConsoleLogs` and `ContainerAppSystemLogs`.
No workspace shared key is used. The app's Microsoft OpenTelemetry exporter uses the Application Insights
connection string.

**No live deployment establishes ingestion yet.**
After authorized deployment, read back the diagnostic setting and environment: scope/destination/categories
must match. Keep Dedicated in the template, but a null selector alone is pending evidence, not failed ingestion
or a blocker for independent deployment. Do not reinterpret it as verified Dedicated persistence.
The [deployment lessons][lessons] record exactly this unresolved provider outcome: a succeeded diagnostic write
still returned explicit null from two raw APIs. They also record a rejected Foundry `armFeatures` deletion
prediction involving legal/Responsible-AI flags. Those historical observations remain unchanged.
For an existing account, preserve reviewed actual state and stop on unsupported/unknown preview deltas;
do not declare undocumented fields or invent legal acceptance to force a retry through.
Then generate a safe app request and verify arriving records in `ContainerAppConsoleLogs`,
`ContainerAppSystemLogs` and workspace-based application telemetry (for example `AppRequests`).
Diagnostic changes can take up to 90 minutes; system rows require natural platform events.
Use direct app output/log streaming for immediate hack feedback and verify telemetry asynchronously.
Report pending checks, expected wait and manual validation visibly; do not redeploy unchanged settings in a loop.
Account for daily caps and explicit authorization failures without enabling shared keys.
Do not log credentials, request bodies, account state, protected fixtures or agent prompts/results.

Application Insights can create the policy-bounded provider-managed Failure Anomalies rule/default action group.
Include those notifications/costs in deployment review; do not declare/delete/disable them in this template.
After deployment, inventory and check their actual configuration using the existing
`--application-insights-inventory` route. Unexpected resources or denied/unverified reads block completion.
Also verify effective scoped deployer/workload access, expected anonymous denials, viewer sign-in/roles,
real image startup and an actual MI-authenticated agent action before claiming a working scenario.

[policy]: ../../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[library]: ../../Design%20Patterns/README.md
[app]: ../dotnet-hack-app/README.md
[build]: ../dotnet-hack-app/README.md#cloud-image-build
[avm]: https://github.com/Azure/bicep-registry-modules/tree/7b4a47f359bdbf8b41889abf59be2aceecd1bce5/avm/res
[diagnostics]: https://learn.microsoft.com/azure/templates/microsoft.insights/diagnosticsettings
[foundry]: https://learn.microsoft.com/azure/foundry/how-to/create-resource-template
[ai-roles]: https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/ai-machine-learning
[monitor-roles]: https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/monitor
[identity-roles]: https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/identity
[security-roles]: https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/security
[lessons]: ../../FBC-Deployment-Lessons.md
