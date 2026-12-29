# Allowed Azure resources for every FBC hack

## Authority and change boundary

This is the mandatory resource policy for **all** FBC reference scenarios, adaptations,
learner starters, coach solutions, Skillable packages and event deployments.
The source is the supplied November 10, 2026 workbook, with the owner's explicit
November 24, 2026 maintenance decisions below. It is not a scenario preference.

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
| Additions 17-25 | All nine explicitly approved, within the workbook's listed limits. |
| Analysis Services (6) | Denied; omit from hacks. |
| Service Fabric (7) | Denied; use Container Apps where suitable. |
| Prompt flow / ML workspaces (14) | Denied; use Agent Framework workflows where suitable. |
| Service Bus (5) | Basic and Standard allowed; select within scenario requirements. |
| Agent setup (13) | Basic default; standard only if security review requires data in the lab subscription. |
| Approved region | `westus3`, authorized through explicit central-policy maintenance; one common workload region per hack. |
| Exact model version | `gpt-5-mini` / `2025-08-07`; GlobalStandard; 1,000 TPM per capacity unit (verified below). |
| Email domains (22) | Azure-managed only; the custom-domain suggestion does not override the deny rule. |
| GitHub plan (25) | Free only; the Team upgrade suggestion does not approve Team. |
| Authentication | Individual service entries override the workbook's general keys/identity statement. |
| Publication | Human-reviewed instruction changes; publication still requires explicit task authorization. |
| Key Vault teardown | Disposable-lab settings do not grant permission to purge any vault. |
| Synthetic identities | Explicit December 22, 2026 policy maintenance permits intake-supplied fictional identities. |
| App Insights defaults | Dec 24, 2026: only provider-managed Failure Anomalies and its default action group. |
| Container Apps diagnostics | Dec 27, 2026: one environment setting to the scenario Log Analytics workspace. |
| Reference group creation | One reviewed group in a bounded subscription-scoped reference wrapper; never Skillable. |
| Reference validation tags | Dec 27, 2026: `SecurityControl: Ignore` on the test reference group and taggable resources; never delivery ARM. |
| Learner access | May be administered separately by the target environment; builder-managed assignments remain restricted below. |

The owner-approved region/model pairing is listed in Microsoft's
[Global Standard availability table](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability#global-standard).
Documented availability is not proof of live subscription quota. This maintenance does not
approve any excluded resource type, source security relaxation or Skillable ACP change.

Read-only Azure subscription metadata verified the exact model/version in `westus3` on
November 25, 2026 (UTC). Its AIServices model catalog entry exposes the GlobalStandard SKU,
usage name `OpenAI.GlobalStandard.gpt-5-mini`, and rate-limit counts of 1 request and
1,000 tokens per 60 seconds per capacity unit. The matching regional usage entry explicitly
labels its unit "One Thousand Tokens Per Minute - gpt-5-mini - GlobalStandard".
The central `modelCapacityTpm` entry therefore records 1,000 TPM per unit for this approved SKU.
Capacity 10 means 10,000 TPM; capacity 50 reaches the unchanged 50,000 TPM limit.
This conversion does not reserve capacity, prove application behavior or authorize deployment.
Check live target quota separately; other model/version conversions remain unverified.

These remaining inputs are unresolved:

- **Additional regions:** no regions besides `westus3` are approved. Resolve additions through
  explicit policy maintenance, not a hack prompt. Global service metadata locations do not
  authorize a workload region.
- **Remaining exact model versions:** `gpt-4.1-mini`, `gpt-4.1`, `gpt-5` and
  `text-embedding-3-small` still have no approved versions. Do not invent versions or treat
  current availability as approval. Resolve additions through a policy edit; use `GlobalStandard`, at most
  50,000 TPM per deployment. Approximately 10,000 TPM is the minimum planning configuration,
  not a reservation or proof of quota.
- **Other model TPM conversions:** verify authoritative model/SKU rate-limit metadata before
  recording any additional `modelCapacityTpm` entry. Do not infer it from source capacity or
  assume every model has the same conversion. Unrecorded conversions remain blocked.
- **Cosmos autoscale cap:** the workbook says at least 3,000 RU/s per project for standard
  agent setup, but supplies no numeric maximum account-throughput limit. That is not a
  3,000 RU/s upper cap. Provisioned autoscale stays blocked until a policy edit sets the cap
  and reconciles current service requirements. Single-region serverless remains permitted.

Continue independent local preparation while these are unresolved. Do not claim a deployable
or policy-compliant complete hack when a required configuration remains blocked.

## Resource and SKU register

Every row retains its workbook number. Non-Azure plans are still governed even though Azure Policy
cannot enforce their subscription tier.

| No. | Service and permitted configuration | Deployment owner |
| --- | --- | --- |
| 1 | Blob: one StorageV2 account, Standard_LRS, Hot; TLS 1.2 minimum. | Starter |
| 2 | Storage Queues: reuse the same account as Blob; no second account/SKU. | Starter |
| 3 | Event Grid: Basic custom/system topics and event subscriptions only; no namespaces or domains. | Starter |
| 4 | Container Apps: Consumption only; 0.25 vCPU/0.5 GiB or 0.5 vCPU/1 GiB; maximum 3 replicas. | Starter |
| 5 | Service Bus: Basic queues, or Standard for topics/subscriptions; no Premium. | Starter |
| 6 | Analysis Services: denied by owner decision (workbook had conditional D1). | None |
| 7 | Service Fabric: denied by owner decision (workbook had conditional Basic/3 nodes). | None |
| 8 | Cosmos DB: NoSQL, single region, serverless; provisioned autoscale pending a numeric cap. | Starter |
| 9 | AI Search: basic or standard (S1), exactly 1 replica and 1 partition. | Starter or learners |
| 10 | Key Vault: standard, RBAC, 7-day soft delete, purge protection off for disposable labs only. | Starter |
| 11 | Foundry: AIServices/S0, direct child projects/connections; approved regions only. | Starter/learners |
| 12 | Models: approved names AND exact versions, GlobalStandard, maximum 50,000 TPM each. | Starter or learners |
| 13 | Agent Service: account/project capability hosts; basic default, conditional standard. | Learners/starter |
| 14 | Prompt flow / Machine Learning workspaces and compute: denied by owner decision. | None |
| 15 | Automation: Basic cloud runbooks/schedules/webhooks; no hybrid workers. | Starter or learners |
| 16 | Azure DevOps: Basic free only; prefer GitHub; no Azure billing account. | No automatic setup |
| 17 | User-assigned managed identity and federated identity credentials; no SKU. | Starter |
| 18 | Constrained role assignments: only service roles below; no unrestricted delegation. | Lab profile |
| 19 | Registry: Basic/Standard; no Premium; admin off unless an approved key path is used. | Starter |
| 20 | Log Analytics: PerGB2018, 30 days, explicit daily cap at most 5 GB (minimum plan: 1 GB). | Starter |
| 21 | Application Insights: workspace-based only, no classic components. | Starter |
| 22 | Communication Services Email: pay-as-you-go, Azure-managed domains only. | Starter |
| 23 | Logic Apps: Consumption workflows only; no Standard workflow apps or integration accounts. | Learners |
| 24 | Functions: FC1 Flex Consumption, 512 or 2,048 MB; no Premium/Dedicated plans or web apps. | Learners |
| 25 | GitHub Free with Actions; OIDC to the managed identity; no stored Azure secrets. | Learners or instructors |

The starter deploys the Foundry account; learners create projects.
Learners use basic Agent Service setup; the starter handles standard setup when its review condition is met.

For Container Apps, scale to zero normally; one minimum replica is recommended only during live sessions.
Keep jobs on Consumption and bound their execution scale as well; do not use jobs to bypass container limits.
No Dedicated workload profiles or GPUs.

AI Search excludes Free, S2, S3, L1, L2 and Serverless. Cosmos DB excludes additional regions,
multi-region writes and APIs other than NoSQL. Key Vault excludes Premium and Managed HSM.
Foundry excludes other Cognitive Services kinds and SKUs. Provisioned model throughput
and other model deployment SKUs are denied.

Standard Agent Service, when its security-review condition is satisfied, may use only the
Storage, Cosmos DB and Search configurations in this register; it cannot resolve the pending
Cosmos cap by assumption. Record the review and the required in-subscription storage decision.

## Resource types

The exact allowed ARM type names and field constraints are in [the JSON policy][constraints].
Parent permission never implies permission for every child type. In particular:

- Storage: account, blob service/containers and queue service/queues only.
- Event Grid: topics, system topics and event subscriptions.
- Container Apps: managed environments, container apps and jobs.
- Service Bus: namespaces, queues, topics and topic subscriptions.
- Cosmos DB: database accounts, SQL databases/containers and SQL data-role assignments.
- Foundry: AIServices accounts, direct projects/connections, deployments and capability hosts.
- Automation: accounts, runbooks, schedules and webhooks, not hybrid workers.
- Identity: user-assigned identities/federated credentials and constrained Azure role assignments.
- Monitoring: Log Analytics workspaces and workspace-based Application Insights, the bounded Container Apps
  diagnostic setting below, and the narrowly bounded provider-managed default alert footprint; not arbitrary alerts.
- Email: communication services, email services and Azure-managed email domains.
- Logic/Functions: Consumption workflows, FC1 serverfarms and function apps only.

Unlisted supporting resources require a deliberate policy edit, even if they are cheap or
normally generated automatically. A pre-existing Skillable resource group is deployment scope,
not permission to create another group or other out-of-list infrastructure.

### Reference-validation resource group

For an azd/Bicep reference only, the owner explicitly authorized a subscription-scoped template
to declare one reviewed `Microsoft.Resources/resourceGroups` resource and deploy one inline
resource-group-scoped workload module into that same group. Its resource group and workload must
use the approved region; its module must depend on the group and use incremental mode. This also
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
