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
| Same foundation | Optional Key Vault (`requiredSecretNames`) and `scenario-events` queue (`includeQueue`) |
| `infra\coach.bicep` | Optional coach direct project with SystemAssigned identity, approved model, app project access |
| `infra\viewer.bicep` | Authenticated viewer, actual immutable registry image and managed-identity configuration |
| `infra\agents.bicep` | Agent-only hacks: see below |

`lifecycle.app.json` and `lifecycle.agents.json` list each step's producers and consumers; assembly copies the
fitting one to `lifecycle.json`, which Creation review validates for missing producers and first-run cycles.

## Agent-only hacks

When participants only build agents, assemble `agent-foundation` (or `build_starter.py <slug> --mode agents`).
`agents.bicep` becomes `infra/main.bicep` and provides a Foundry account and project with managed identities,
`gpt-5-mini` and `text-embedding-3-small` deployments, a private Blob data container with its project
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

The learner baseline includes the Foundry **account**, but no completed project, model, agent or exercise.
Only the separate coach phase creates its project/model. Basic Agent Service setup is the intended starting point;
no standard setup dependencies, capability host, tool or agent is invented by these templates.
Coach agents/tools and effective project access still require real, scenario-owned initialization and acceptance.
The model is exactly policy-approved `gpt-5-mini` / `2025-08-07`, GlobalStandard, no automatic version upgrade.
Capacity values 10–50 represent 10,000–50,000 TPM for this model, not reserved quota.

The viewer uses 0.25 vCPU / 0.5 GiB, minimum zero and maximum three replicas, HTTPS ingress on port 8080.
Its `viewer` service tag matches that service key if integrated with azd. The example `azure.yaml` provisions
**foundation only**; it deliberately does not invoke an app service or fabricate the first revision.
Keep the existing lifecycle; call the separate consumer phase only after its producers complete.

## Producer-before-consumer deployment contract

1. Review the exact target, operations, role grants, source upload/build costs and any required secrets.
   Verify deployment-user control-plane administration and role-assignment authority before any writes.
   For a reference, separately verify the existing group has `SecurityControl: Ignore`, preserving other tags.
1. Provision foundation first: storage/containers, identities, registry, monitoring, environment, Foundry parent
   and scoped roles. Wait for effective RBAC; ARM completion alone does not prove access.
1. Build or reuse a **real immutable image** in the actual output registry using the [cloud build recipe][build].
   Do not roll out a placeholder image. ACR Tasks eligibility/authority is separate from AcrPush.
1. Consume actual foundation outputs to upload synthetic data and initialize app accounts with the existing
   initializer on its authorized host. Its dependencies are the published app, .NET 10 runtime and existing CLI
   sign-in, not local Docker or a new coordinator. Keep generated private access guides off the build host/image.
   If the app URL does not exist yet, supply the final viewer URL alongside those private guides after rollout;
   never reset an existing account store just to add a URL.
1. For a coach only, deploy `coach.bicep` **after the parent account and its identity exist**.
   Its explicit model-before-project dependency serializes child writes to the shared account.
   Consume the actual project endpoint/model outputs in the existing real agent/tool initializer.
   Verify its operations.
   The deployer's foundation Foundry User assignment is inherited by the project; control-plane rights are separate.
   Grant a project identity only the reviewed target-service roles its particular tools need.
1. Deploy the viewer after image, pull/data/telemetry roles, account state and data are ready.
   Supply `imageRepository` and the real 64-character `imageDigest` without `sha256:`; both have no defaults.
   The URI always uses the foundation registry's actual login server and the app UAMI for AcrPull.
   Length checks are not proof that the digest exists or can be pulled.
1. For the connected coach action, supply **both** actual project endpoint and actual initialized agent name to
   the viewer phase. Both absent deliberately leaves the action unconfigured; partial settings fail in the app.
   If agents are initialized later, reapply this same viewer phase with the same image digest and actual settings.
   Reprovisioning foundation never changes a running app's image. Preserve the existing digest on configuration updates.
1. Verify app sign-in, role boundary, data display, actual managed-identity agent invocation, image pull and monitoring.
   A homepage, compilation, image build or list of role assignments is not those runtime checks.

No phase creates directory registrations, sets shared CLI defaults, performs Azure queries, uploads source or
deploys merely because it was assembled/exported. Existing scenario consent, validation and suitability gates remain.

## Identity, secrets and configuration

No Blob shared keys, registry admin credentials, anonymous data access or local-auth telemetry fallback.
Workload RBAC is separate from deploying-human RBAC, at the resource/container scopes below.
Assignments use stable IDs; reconcile actual equivalent/inherited assignments before authorized deployment.

| Principal | Role | Exact scope |
| --- | --- | --- |
| App UAMI | Storage Blob Data Reader | `scenario-data` container |
| App UAMI | Storage Blob Data Contributor | Each account/session-key container |
| App UAMI | AcrPull | Foundation registry |
| App UAMI | Monitoring Metrics Publisher | Application Insights component |
| App UAMI, coach only | Foundry User | Coach project |
| App UAMI, genuine secrets only | Key Vault Secrets User | Optional vault |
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
workspace IDs and `APPLICATIONINSIGHTS_CONNECTION_STRING`. The latter is **non-secret routing metadata**:
Application Insights has local authentication disabled, and the app explicitly supplies its MI credential.
The viewer passes these outputs by provider references into ordinary app environment settings.
Do not introduce a vault or a key fetch to carry them. Agent names/endpoints are also ordinary configuration,
but become available only after their actual producer succeeds; no invented endpoint/agent IDs are emitted.
The coach endpoint output alone is not a configured agent; combine it with the initializer's actual agent name
before using the existing output-to-app configuration adapter.

## Reference and portable exports

`export.py` compiles the canonical phase, derives explicit audience boundaries and invokes the **existing**
`scripts\resource_policy.py`. It does not maintain a divergent ARM template or save resolved parameter values.
It requires an already installed Bicep compiler (PATH or the existing Azure CLI compiler location) and Python.
It never installs tools and refuses to replace an output file. Supply the canonical checker path explicitly
when using an assembled source copy.

Reference output retains literal `SecurityControl: Ignore` resource tags. Delivery output removes that tag
from the compiled literal tag object; dynamic/unproven tag expressions are rejected, not silently accepted.
Learner exports reject the coach phase and constrain viewer agent settings to empty. Coach exports may use
all three phases. Each export is self-contained, group-scoped ARM with no linked templates or group creation.
The phases intentionally remain separate deployment operations so images/data/agents can be produced between them.
A Skillable package must still integrate its one reviewed delivery template and ordered installation contract;
these phase exports alone are not a complete Skillable package or completed coach solution.

From the repository root, use an existing session evidence directory outside source for compiled outputs:

```powershell
$out = 'C:\Work\SessionEvidence'
az bicep build --file "reusable templates\azure-foundation\infra\main.bicep" `
  --outfile "$out\foundation-reference.json"
az bicep lint --file "reusable templates\azure-foundation\infra\main.bicep"
python scripts\resource_policy.py "$out\foundation-reference.json" --reference
python "reusable templates\azure-foundation\export.py" --audience learner --phase foundation `
  --output "$out\foundation-learner.json" --policy-checker scripts\resource_policy.py
python "reusable templates\azure-foundation\export.py" --audience learner --phase viewer `
  --output "$out\viewer-learner.json" --policy-checker scripts\resource_policy.py
python "reusable templates\azure-foundation\export.py" --audience coach --phase coach `
  --output "$out\coach-delivery.json" --policy-checker scripts\resource_policy.py
```

Also compile/lint `viewer.bicep` and `coach.bicep` and export/check each actual audience/phase being delivered.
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
No workspace shared key or Application Insights local-auth fallback is used.
The app's Microsoft OpenTelemetry exporter separately uses Monitoring Metrics Publisher and its MI.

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
