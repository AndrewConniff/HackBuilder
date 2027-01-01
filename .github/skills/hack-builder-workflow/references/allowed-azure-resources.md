# Allowed Azure resources for every FBC hack

## Authority and change boundary

This is the mandatory resource policy for **all** FBC reference scenarios, adaptations,
learner starters, coach solutions, Skillable packages and event deployments.
The source is the FBC workbook `FBC Azure Resources for Skillable.xlsx` (Policy Types, SKU Rules and Model Rules
through December 2026), synced by `scripts\sync_resource_policy.py`, with the owner decisions below.
It is not a scenario preference.

The [machine-readable constraints][constraints] are used by the local ARM checker.
This document also governs ownership, authentication, synthetic data and operational behavior
that a static resource/SKU check cannot prove.

- Deny unlisted services, resource types, SKUs and configurations. Allow only the listed
  minimum/recommended configurations, subject to the caps and decisions below.
- A hack prompt, saved brief, portal selection, imported manifest, reused scenario, historical
  example, architecture approval or deployment consent cannot override or amend this policy.
  Do not offer a per-hack exception, an override flag or an alternate policy supplied by a brief.
- Changes require an explicit request to maintain the FBC agentic solution's policy, like the
  request that created this file. Update this document, the machine-readable constraints,
  affected intake choices and focused tests together. Never edit policy just to make a hack pass.
- This policy limits the permitted design; it does not authorize provisioning, access grants,
  email, agent publication, policy assignment, purge or other destructive operations.
- Preserve stronger security, identity, residency and tenant requirements. If satisfying them
  needs an unlisted resource, report an incompatible design and stop the affected operation.
  Do not add a VM, Bastion, VNet, private endpoint, DNS zone, APIM, SQL Database, App Service
  or deployment script merely because an older skill/example uses one.
- Audit the complete transitive resource set, including AVM modules, child/extension resources,
  initialization scripts and both learner/reference modes. Existing resources are not an
  unreviewed route around the policy. Inline deployments cannot hide resources or link external
  templates. Only the reference wrapper below may cross from subscription to its reviewed group.
- Historical evidence stays unchanged. Existing scenarios are not grandfathered for further
  deployment or new composition; assess their current design against this policy.
  Retired IDs remain readable as historical catalog metadata, never as new intake permissions.

## Owner decisions and conflict resolution

| Topic | Binding interpretation |
| --- | --- |
| Workbook sync (Dec 31, 2026) | Types, SKUs and model families come from the workbook; its newer SKU Rules override older rows. |
| Search S1 and Registry Standard | Allowed (owner decision, December 31, 2026); templates default to Basic. |
| Free AI Search | Denied (owner decision, December 31, 2026). |
| Tenant and subscription setup | The workbook is what sets them up: assume its licences, settings, SKUs and models are available. |
| Policy Types "Decide" | Stay denied (SaaS, Marketplace terms, connection gateways, integration accounts, private networking). |
| Kind rule | All resource kinds are allowed (owner decision, December 9, 2026). |
| Analysis Services (6) | Denied; omit from hacks. |
| Service Fabric (7) | Denied; use Container Apps where suitable. |
| Prompt flow / ML workspaces (14) | Denied; use Agent Framework workflows where suitable. |
| Service Bus (5) | Basic and Standard allowed; select within scenario requirements. |
| Agent setup (13) | Basic default; standard only if security review requires data in the lab subscription. |
| Region | Dec 31, 2026 maintenance: any region except those blocked for the hack's resources; one region per hack. |
| Models | GPT, text-embedding, embed-v, Cohere-Embed and MAI names; pay-per-token SKUs; any quota capacity. |
| Starter default | Smallest set that runs the scenario: the allowed list is a ceiling, not a shopping list. |
| Identity | Managed identity on every resource that supports it. |
| Key Vault fallback | Only when keyless wiring would take too long; record the reason and keep the key in Key Vault. |
| Email domains (22) | Azure-managed only; the custom-domain suggestion does not override the deny rule. |
| GitHub plan (25) | Free only; the Team upgrade suggestion does not approve Team. |
| Publication | Human-reviewed instruction changes; publication still requires explicit task authorization. |
| Key Vault teardown | Disposable-lab settings do not grant permission to purge any vault. |
| Synthetic identities | Explicit December 22, 2026 policy maintenance permits intake-supplied fictional identities. |
| App Insights defaults | Dec 24, 2026: only provider-managed Failure Anomalies and its default action group. |
| Container Apps diagnostics | Dec 27, 2026: one environment setting to the scenario Log Analytics workspace. |
| Reference group creation | One reviewed group in a bounded subscription-scoped reference wrapper; never Skillable. |
| Reference validation tags | Dec 27, 2026: `SecurityControl: Ignore` on the test reference group and taggable resources; never delivery ARM. |
| Learner access | May be administered separately by the target environment; builder-managed assignments remain restricted below. |

Default model deployments: the newest full GPT (Sol tier or untiered release) that Foundry agents can use,
per region, capacity 50 (about 50,000 TPM), and `text-embedding-3-small`, capacity 10, both GlobalStandard.
`python scripts\default_model.py` picks it from Azure's live catalog and `build_starter.py` pins it in the hack's
`infra\default-model.json`; never name a chat model in instructions or templates. The workbook sets up the
subscription, so assume these are available and report any real deployment error instead of checking quota.

Regions: hacks run worldwide. `python scripts\regions.py` derives each hack's blocked list from live Azure
availability ([region-map.json](../assets/region-map.json)); templates and `Deploy.ps1` refuse those regions.
Static Web Apps is offered in only a few regions, so adding it blocks all others.

### Updating the list from the workbook

An explicit request to maintain this policy runs the sync script, reviews the diff, then applies it:

```powershell
python scripts\sync_resource_policy.py "<path to FBC Azure Resources for Skillable.xlsx>"
python scripts\sync_resource_policy.py "<path to FBC Azure Resources for Skillable.xlsx>" --write
```

The script applies the owner exclusions and security constraints over the workbook. Update this document
and run `test_resource_policy.py` after writing. Never run it to make a hack pass.

## Resource and SKU register

Rows 1-25 keep their workbook numbers. The allowed list is a ceiling; starters deploy only what the scenario runs.
Non-Azure plans are still governed even though Azure Policy cannot enforce their subscription tier.

| No. | Service and permitted configuration | Deployment owner |
| --- | --- | --- |
| 1 | Storage: Standard_LRS only, one account, TLS 1.2 minimum. Blob is the default scenario data source. | Starter |
| 2 | Storage Queues (only when events are needed): reuse the Blob account. Tables and file shares: same account. | Starter |
| 3 | Event Grid: Basic/Premium topics, system/partner topics, namespaces (1-20 units); no domains. | Starter |
| 4 | Container Apps: Consumption by default (D4-D32, E4-E32, Flexible allowed); 0.25 or 0.5 vCPU, max 3 replicas. | Starter |
| 5 | Service Bus: Basic queues, or Standard for topics/subscriptions/rules; no Premium. | Starter |
| 6 | Analysis Services: denied by owner decision. | None |
| 7 | Service Fabric: denied by owner decision. | None |
| 8 | Cosmos DB: NoSQL, one region, serverless or provisioned up to 4,000 RU/s total; no multi-region writes. | Starter |
| 9 | AI Search: basic or standard (S1), 1 replica and 1 partition; basic default, S1 past 15 indexes. | Starter/learners |
| 10 | Key Vault: standard, RBAC, 7-day soft delete, purge protection off for disposable labs only; secrets allowed. | Starter |
| 11 | Foundry and AI services: F0, S0, S or S1 (all kinds), projects, connections, RAI policies. | Starter/learners |
| 12 | Models: gpt-, text-embedding-, embed-v-, Cohere-Embed-, MAI- on GlobalStandard, DataZoneStandard or Standard. | Starter/learners |
| 13 | Agent Service: account/project capability hosts; basic default, conditional standard. | Learners/starter |
| 14 | Prompt flow / Machine Learning workspaces and compute: denied by owner decision. | None |
| 15 | Automation: Free or Basic; runbooks, schedules, webhooks; no hybrid workers. | Starter/learners |
| 16 | Azure DevOps: Basic free only; prefer GitHub; no Azure billing account. | No automatic setup |
| 17 | User-assigned managed identity and federated identity credentials; no SKU. | Starter |
| 18 | Constrained role assignments: only service roles below; no unrestricted delegation. | Lab profile |
| 19 | Registry: Basic default or Standard (heavy image pushes); admin off unless an approved key path is used. | Starter |
| 20 | Log Analytics: PerGB2018, 30 days; template daily cap 1 GB; no commitment tiers. | Starter |
| 21 | Application Insights: workspace-based only; workbooks and alert rules allowed. | Starter |
| 22 | Communication Services Email: pay-as-you-go, Azure-managed domains only. | Starter |
| 23 | Logic Apps: Consumption workflows and API connections; Standard only on a WS1 plan; no integration accounts. | Learners |
| 24 | Functions: FC1 Flex, 512 or 2,048 MB; web apps on F1, D1 or B1; no Elastic Premium or Standard+ plans. | Learners |
| 25 | GitHub Free with Actions; OIDC to the managed identity; no stored Azure secrets. | Learners/instructors |
| New | API Management Consumption, Developer or BasicV2 (BasicV2 when MCP servers are exposed). | Learners |
| New | Azure Bot F0/S1 (single tenant or user-assigned MSI); SignalR and Web PubSub Free or Standard_S1. | Learners |
| New | Static Web Apps Free/Standard; Bing grounding; Playwright workspaces; session pools. | Learners |

The starter deploys the Foundry account; learners create projects. For agent-only hacks the
[agents foundation](../../../../reusable%20templates/azure-foundation/README.md#agent-only-hacks)
also creates the project, models and connections. Learners use basic Agent Service setup; the starter handles
standard setup when its review condition is met.

For Container Apps, scale to zero normally; one minimum replica is recommended only during live sessions.
Keep jobs bounded; do not use jobs to bypass container limits. No GPU or confidential-computing profiles.

AI Search excludes Free, S2 and higher, storage-optimized and serverless tiers. Cosmos DB excludes additional regions,
multi-region writes, unlimited throughput and APIs other than NoSQL. Key Vault excludes Premium and Managed HSM.
Provisioned (PTU), batch and developer model deployments are denied, as are o-series, model-router,
computer-use, Phi/Microsoft-, whisper, tts, sora and other publishers' models. Every `gpt-*` name is allowed;
gpt-oss still can't deploy because it needs Managed Compute.

Standard Agent Service, when its security-review condition is satisfied, may use only the
Storage, Cosmos DB and Search configurations in this register.

## Resource types

The exact allowed ARM type names and field constraints are in [the JSON policy][constraints].
Parent permission never implies permission for every child type. Types that services create themselves
(deployment records, Smart Detection action group and alert, web publishing-credential policies) are listed
as `providerCreatedTypes` for Azure Policy; builder templates never declare the alert or action group.
Excluded types and their reasons are listed as `excludedTypes`.

Unlisted supporting resources require a deliberate policy edit, even if they are cheap or
normally generated automatically. A pre-existing Skillable resource group is deployment scope,
not permission to create another group or other out-of-list infrastructure.

### Reference-validation resource group

For an azd/Bicep reference only, the owner explicitly authorized a subscription-scoped template
to declare one reviewed `Microsoft.Resources/resourceGroups` resource and deploy one inline
resource-group-scoped workload module into that same group. Its resource group and workload must
use the chosen region; its module must depend on the group and use incremental mode. This also
supports retries into the same group; it does not authorize assuming all changes are nondestructive.
The reference group must include the literal tag `SecurityControl: Ignore`; other literal tags may be
included to preserve its reviewed existing tags. Conditions and other extra properties remain disallowed.
For an existing group, inspect the actual tags and preview the exact changes before any authorized write;
resource-group deployment replaces tags, so do not silently delete or replace unrelated tags.
For group-scoped references, the existing group is not declared in the template: verify its tag separately
and do not treat a successful template check as proof that the group is tagged.
An existing-group reference remains supported. Separate author-only creation of an empty group remains
possible only with explicit matching write authorization.

The tag applies to azd reference validation, not portable ARM delivery templates. The default delivery
checker rejects `SecurityControl` tags, including unprovable tag-object expressions. A compiled reference
template is still a reference and retains its tags; compilation is not a delivery export.
This tag distinction does not expand the resource or SKU allowlist. The existing limits continue to be
checked for reference artifacts unless changed through explicit policy maintenance. The tag decision
does not authorize Azure writes or override tenant security requirements.

Microsoft documents [subscription Bicep deployments](
https://learn.microsoft.com/azure/azure-resource-manager/bicep/deploy-to-subscription) and the separate
[azd group-scoped option](https://learn.microsoft.com/azure/developer/azure-developer-cli/resource-group-scoped-deployments).
[What-if requirements and limitations](https://learn.microsoft.com/azure/azure-resource-manager/templates/deploy-what-if)
include deployment-equivalent Azure permissions and incomplete nested previews. These documents do not grant consent.

The exception does not add resource groups to the general resource allowlist, allow cross-group or
cross-subscription workloads, or permit group creation in Skillable templates or initialization scripts.
Skillable challenger and coach ARM templates remain resource-group scoped and target their supplied
existing group. All other resource, SKU and security restrictions remain unchanged.
The exact subscription, group, region and operations must be reviewed; policy maintenance or preview
consent is not deployment consent. Workload deployment, role grants, publication and teardown retain
their separate authorization boundaries.

### Container Apps diagnostic settings

On December 27, 2026, the owner explicitly requested central policy maintenance to permit the missing
Container Apps platform-log route. Allow `Microsoft.Insights/diagnosticSettings` only within these bounds:

- At most one declaration in each scenario template, counting inline/nested and conditional declarations.
  Scope it to a scenario-owned `Microsoft.App/managedEnvironments` resource in the same resource group.
  This does not allow diagnostic settings on other services, individual container apps or subscriptions.
- Send only to the scenario's existing same-resource-group Log Analytics workspace. Use explicit
  `resourceId(type, name)` expressions for `scope` and `workspaceId`; names may use ordinary ARM expressions.
  Cross-group/subscription forms, literal externally supplied IDs and indirect/unproven ID expressions
  fail the static checker. Verify actual target ownership and resolved IDs before deployment.
- Require `logAnalyticsDestinationType: 'Dedicated'` and exactly one enabled entry each for
  `ContainerAppConsoleLogs` and `ContainerAppSystemLogs`. No category groups, duplicate categories or custom logs.
  An optional single enabled `AllMetrics` entry is permitted.
- No Storage, Event Hub, partner destinations or other destination properties. No keys or credentials.
  Entry retention policies must be absent or exactly `{enabled: false, days: 0}`; the workspace's existing
  30-day retention and daily ingestion cap continue to govern storage and cost.
- Configure the environment's log destination as `azure-monitor` and explicitly declare this setting
  through the reviewed Bicep/azd deployment. Unlike the Application Insights defaults below, this setting
  is not provider-managed-only and is not assumed to appear automatically.
- Include the route, log content, ingestion costs and resource scope in the deployment review.
  Do not emit credentials, protected fixtures or sensitive account data into console logs.
  After authorized deployment, verify the actual setting, destination, categories and arriving system/console logs.
  Static validation does not prove resource ownership, ingestion, effective permissions or runtime success.
  The Dedicated requirement applies to the submitted template, not an exact provider readback contract.
  A null selector with the correct route, workspace and enabled categories is a pending observation:
  continue independent deployment and verify actual console ingestion after the app runs.
  Diagnostic changes can take up to 90 minutes; system logs depend on a natural platform event.
  Do not normalize null to Dedicated or mark unobserved ingestion passed. Repair actual routing errors in IaC.

This maintenance permits local policy-compliant authoring and validation, not Azure writes, deployment,
additional permissions, scenario suitability, event rollout or publication. Other diagnostics remain denied.
It does not change historical evidence or approval fingerprints. Workspace caps and identity/security rules remain intact.

Microsoft documents the required setting in [Container Apps logging options][container-apps-logs]
and the extension-resource schema in [Diagnostic Settings ARM/Bicep reference][diagnostic-settings-schema].

[container-apps-logs]: https://learn.microsoft.com/azure/container-apps/log-options
[diagnostic-settings-schema]: https://learn.microsoft.com/azure/templates/microsoft.insights/diagnosticsettings

### Application Insights provider-managed monitoring

On December 24, 2026, the owner explicitly authorized central policy maintenance to permit the
Application Insights Failure Anomalies rule and its associated default action group.
[Microsoft documents their automatic creation][failure-anomalies]. This resolves the prior conflict between
permitted workspace-based Application Insights and its expected out-of-template resources.
It authorizes no deployment, resource change, notification configuration, role grant or directory operation.

- Permit `Microsoft.AlertsManagement/smartDetectorAlertRules` only for the provider-created
  `Failure Anomalies - <component-name>` rule: global location, `FailureAnomaliesDetector`, enabled,
  `PT1M` frequency, one scenario Application Insights component scope and one associated default group.
  At most one rule per component; no custom detector parameters or notification payloads.
- Permit `Microsoft.Insights/actionGroups` only for the global, enabled
  `Application Insights Smart Detection` group associated with those rules, at most one group per
  scenario inventory. Only the documented Monitoring Reader/Monitoring Contributor ARM-role receivers
  are permitted, at most one of each. These are notification recipients, not permission grants.
  No custom email, webhook, SMS, automation, function or other notification channels.
  The receiver role IDs follow Microsoft's [Monitor built-in role definitions][monitor-roles].
- The rule stays in its component's resource group. Components belong to one scenario group;
  the associated default group must be in the same subscription. If Azure reuses a default group
  in another group, review its exact ID and existing configuration within authorized reads;
  do not adopt, change or delete unrelated notifications or grant new permissions.
- These types are **provider-managed only**. Do not declare them in reference, starter, coach,
  Skillable ARM, initialization scripts or conditional/nested templates. The ordinary compiled-template
  checker continues to reject such declarations; this is not an alert-service allowlist.
- Include the expected footprint and notification behavior in the existing architecture/deployment review.
  Do not block before provisioning solely because these now-permitted defaults do not yet exist.
  Do not deploy probes, disable Application Insights/monitoring or delete alerts to make the policy pass.
  Reuse matching actual consent; review only genuinely new scope, costs or restrictions.
- After authorized provisioning, inventory actual IDs, types, scopes, detector and receiver properties.
  Unexpected resources, duplicate rules/groups, custom channels, denied reads or unverified configuration
  block completion and suitability approval. A compiled template or what-if is not this runtime proof.
  Preserve historical evidence and approvals; maintenance does not rewrite a recorded blocked result.

Use the existing checker with a JSON object whose `resources` array contains the full resource records from
actual authorized reads of each component, its rule and default group:

```powershell
python scripts\resource_policy.py <compiled-reference.json> --reference `
  --application-insights-inventory <actual-monitoring-inventory.json>
```

The optional inventory check validates only the supplied records, not their collection, completeness in Azure,
authorization or correspondence with deployed outputs. The scenario agent must independently verify those
against the reviewed target. Do not use generated or assumed records as live evidence.

[failure-anomalies]: https://learn.microsoft.com/azure/azure-monitor/alerts/proactive-failure-diagnostics
[monitor-roles]: https://learn.microsoft.com/azure/role-based-access-control/built-in-roles/monitor

## Identity, data and operations

Every resource that supports a managed identity declares one in the initial resource request, and the
machine-readable rules enforce it (only Free Static Web Apps, which cannot hold one, is exempt).
Workloads use that identity by default. When a specific keyless connection would take materially longer to build
(for example a connector or tool that only accepts keys, or a manual multi-step grant), store the key in Key Vault,
reference it from the app or connection, and record the reason in the requirements record. Never commit it.
Preserve schema-supported identity types and attach actual user-assigned identities where selected.
Use scoped grants separately; enabling an identity grants no data access by itself.
Key Vault vaults, Application Insights components and Email Services do not expose an assignable identity
in the reviewed schemas; workload access still uses managed identity. Do not invent identity properties on
these resources or ordinary child/extension resources.
Reconcile all architecture-required declarations, roles, settings and dependencies during Creation review.
Provider-created IDs and the explicitly permitted monitoring footprint are documented outputs/behaviors,
not permission to assume missing projects, agents, diagnostics, grants or support resources appear by default.
Apply the workflow's [delayed-observation exceptions](../SKILL.md#deployment-completion-and-delayed-observations):
successful provisioning can coexist with pending observations without blocking unrelated deployment.
No exception authorizes a denied operation, missing required dependency or weaker security.

### Separately approved author-validation networking

The owner's explicit maintenance approval adds a shared **author-validation** capability,
not a per-hack exception. The `resourceTypes` delivery allowlist and portal service choices
are unchanged. Delivery checks reject `metadata.fbcPurpose: author-validation`, even when
an artifact contains otherwise permitted types. Never ship these artifacts in a lab package.

Use `python scripts\author_validation.py <author-only-arm.json>` for this separate scope.
It reads the same canonical constraints, requires `notForDelivery: true`, rejects nested
deployments and unlisted types, and bounds declarations. Networking is limited to one
private IPv4 VNet no larger than /24, two nonoverlapping subnets (one delegated Container
Apps subnet at least /27), one NSG, one Blob private endpoint and its DNS group,
and one `privatelink.blob.core.windows.net` zone/link. An initialization job is manual,
single-replica, no automatic retries, and at most 600 seconds. Setup uses only the listed
resource-scoped service roles; broad Owner/Contributor and RBAC delegation are not added.

The canonical policy separately records expected provider-managed NIC, Blob connection,
DNS A record, Standard load balancer and at most two Standard public IPs. These are not
permission to declare such infrastructure directly. Inventory actual generated resources
in the explicitly approved environment infrastructure group and stop on unexpected types,
counts or SKUs. The service-created group's exact name requires scoped approval; arbitrary
group creation in ARM remains denied. Monitoring-resource discrepancies remain visible;
only the separate December 24, 2026 default Application Insights exception above is permitted.

This capability authorizes no cloud operation by itself. Obtain explicit target,
networking, setup identity/roles, runner-publication and initialization approval, retain
stronger tenant controls, and run exact-artifact Azure validation/what-if before deployment.
Do not use exclusion tags, policy exemptions, public-network enablement, shared keys,
VMs, VPNs or other unlisted infrastructure. Keep the delivery ARM and application unchanged
and record private-path acceptance separately from the final public-network deployment.

Use synthetic data and fake events only. Supplied intake datasets may contain their own
fictional company and person identities; preserve those identities and their provenance.
When creating additional identities not supplied in the intake, use the repository
company/person catalogs. Never treat fictional contact details as permission to contact anyone.
Storage holds synthetic JSON/CSV/documents and RAG sources; Container Apps hosts the synthetic
front end and event generators. Foundry owns agents, RAG, memory and supported actions.
No real email is sent merely because an email resource is permitted.

Prefer managed identity and narrowly scoped access. Shared key access, registry admin access
and other key paths are off unless the approved design explicitly uses that permitted path.
Never commit keys, connection strings, credentials, webhook tokens or signed trigger URLs.
One approved identity option is not a requirement to share an overprivileged identity.

| Service | Keyless access roles / service-native access |
| --- | --- |
| Blob | Storage Blob Data Contributor (write), Storage Blob Data Reader (read) |
| Queue | Storage Queue Data Contributor, Message Sender or Message Processor |
| Event Grid | EventGrid Data Sender; delivery identity gets target-service access |
| Container Apps | AcrPull and the data roles on called services |
| Service Bus | Azure Service Bus Data Sender / Data Receiver |
| Cosmos DB | Cosmos DB Built-in Data Contributor via sqlRoleAssignments; Cosmos DB Operator for setup |
| Search | Search Index Data Contributor / Data Reader; Search Service Contributor for index creation |
| Key Vault | Key Vault Secrets User / Secrets Officer |
| Foundry/models | Foundry User (formerly Azure AI User); Cognitive Services OpenAI User as applicable |
| Agent standard setup | Project identity: Blob Data Contributor, Cosmos DB Operator and required Search roles |
| Automation | Foundry User and the Storage/Cosmos roles needed to read feedback |
| User-assigned identity | Managed Identity Operator to attach the identity |
| Registry | AcrPull for apps, AcrPush for builders/CI |
| Monitoring | Log Analytics Reader; Monitoring Metrics Publisher for supported ingestion |
| Email | Contributor or a narrower custom role on the Communication Services resource |
| Logic Apps | Logic App Contributor for builders; workflow identity gets target data roles |
| Functions | Storage Blob Data Owner for host storage and necessary target data roles |
| GitHub | OIDC federated identity with Foundry User on the target project |

The lab profile may preassign needed roles or use conditioned Role Based Access Control
Administrator rights limited to the listed necessary roles. This does not approve unrestricted
Owner, User Access Administrator, arbitrary role definitions or grant scopes.
Keep workload, learner and deploying-user permissions separate. If the deployment-user access
contract cannot be satisfied within lab-profile permissions, report that conflict rather than broaden rights.

Learner permissions may instead be administered by the target environment through its separate
access process. The service-role list above constrains assignments made by FBC Builder; it does
not prescribe the externally managed learner roles. External management does not authorize the
builder to create or alter those grants, bypass tenant controls, or change the allowed resource
types, SKUs, caps or ownership. Record the responsible access owner and required learner operations
without treating the stated arrangement as evidence that access exists. Verify effective access
before learners need it; missing or unverified access blocks the affected learner operation or
event acceptance, not independent reference preparation. Builder-managed workload and
deployment-user assignments remain subject to the restrictions above.

The machine-readable learner-access entry describes this ownership boundary. The ARM checker
does not inspect external assignments or establish effective access; review roles, scopes and
initialization scripts separately.

Include content safety, tracing and monitoring in every challenge. Use the approved Foundry
capabilities plus Application Insights and Log Analytics, not an unlisted separate AI account.
For feedback-driven instruction updates, prefer GitHub Free/Actions with OIDC: Automation drafts a PR,
a human reviews it, then an explicitly authorized workflow publishes an agent version.
The workbook's direct-runbook alternative is only for a deliberately selected no-version-control flow;
it never authorizes autonomous publication.

Verify model versions, regional availability and quota
before deployment, including the planned scale of up to 300 learners.
Workbook estimates and dates are planning inputs, not verified present-day service facts.
Keep teardown explicit and scoped to a confirmed disposable lab; never purge automatically.

## Validation and enforcement limits

Before deployment and before review/composition, compile the actual Bicep to ARM and run:

```powershell
python scripts\resource_policy.py <compiled-reference.json> --reference
python scripts\resource_policy.py <compiled-delivery-template.json>
```

The reference option accepts an existing-group template or the bounded subscription wrapper;
it never authorizes Azure operations or changes delivery validation. The default checker remains
mandatory for starter/coach and Skillable templates, including all inline modules.
The checker uses only the repository policy: no prompt override or alternate-policy flag.
It rejects unlisted resource types, forbidden SKUs, checked cap violations and unresolved
policy-constrained values. Constrained ARM parameters need bounded `allowedValues`;
a safe default with an unrestricted override is not proof of compliance.
Literal `json('...')` expressions are decoded before checking the same type, CPU/memory
and numeric bounds; this supports Bicep's fractional CPU output without granting exceptions.
Dynamic `json(...)` arguments and unsupported expressions fail explicitly, never as assumed-safe values.

Skillable delivery build/validation runs the same check automatically against its single
ARM template, including both modes and conditional resources. A condition is not an exemption.
Local checks do not prove Azure API validity, role/ownership correctness, every runtime script's
behavior, synthetic-data provenance, quota, security-review decisions or actual cloud enforcement.
Review those requirements separately using the existing workflow gates.
Azure-side denial requires Skillable/tenant Azure Policy assignment and RBAC outside this local edit;
the editable checkout is not a tamper-proof security boundary.

[constraints]: ../assets/allowed-azure-resources.json
