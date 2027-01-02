---
name: az-scenario-bicep
description: >
  Use when planning or generating governance-aware AVM-first Bicep, azd wiring,
  identity/RBAC, policy checks or local infrastructure validation for a reference.
  Used by az-05-bicep after architecture; deployment is a separate authorized task.
---

# Reference infrastructure

Build sheet: read the scenario's saved `build-sheet.json` first
([rules](../hack-builder-workflow/references/delegation-contract.md#build-sheet)).
Take the deployment template, parameter file and missing modules from the sheet's `deployment`, and extend
`reusable templates/azure-foundation` instead of writing infrastructure from scratch.
Do not repeat the lookup; for anything else use the
[lookup map](../hack-builder-workflow/references/lookup-map.md).

Follow the [delegation contract](../hack-builder-workflow/references/delegation-contract.md).
Own contracted infra/azure.yaml and infrastructure scripts, not application files or shared progress.
Application owns src/tests/data and app scripts; it returns azure.yaml wiring proposals for serialized integration.
Parallel work is allowed after architecture completes with disjoint files; diagram images are not prerequisites.
Apply the [reusable support and creation contract](
../hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).

Enforce the [mandatory resource policy](../hack-builder-workflow/references/allowed-azure-resources.md)
across the entire compiled resource set, including AVM dependencies and child resources.
Run `python scripts\resource_policy.py <compiled-reference.json> --reference` after build and before deployment/review.
No prompt exception, safe parameter default or older example overrides the policy.
Apply the [documented AVM-first fallback](../az-consolidated/SKILL.md#avm-first-policy):
record the actual conflict before using a direct declaration for a permitted resource,
and validate the complete compiled output without relaxing policy or security.

Before writing new infrastructure, run `python scripts\known_issues.py --services <ids>` for the designed
services and apply every `blocker` and `rework` action in the first version. After `az bicep build`, run
`python scripts\known_issues.py --template <compiled-reference.json>` and fix every `TEMPLATE:` line.
The full list is in [known resource issues](../hack-builder-workflow/references/known-resource-issues.md).

Before writing new infrastructure, consult the
[FBC Foundry design/Bicep library](../../../Design%20Patterns/FBC%20Foundry/README.md) and the selected design's
reuse decision. Adapt only fitting, portable modules; preserve provenance and validate their current transitive
resources against policy. Reuse does not transfer targets, parameters, approvals or deployment evidence.
Do not create a new generic module framework or add optional services merely to populate the library.

Application Insights can automatically create a Failure Anomalies alert rule and an associated action group
outside the compiled template. The central December 24, 2026 policy permits only the
[bounded provider-managed default footprint](
../hack-builder-workflow/references/allowed-azure-resources.md#application-insights-provider-managed-monitoring).
Include that expected footprint and its notification behavior in the deployment review; do not block before
provisioning solely because these permitted defaults have not yet been observed.
Do not declare the alert/group in IaC, or delete/disable monitoring to pass. After authorized deployment,
inventory the actual resources and run the policy check with `--application-insights-inventory`.
Unexpected types/configurations or missing verification block completion, not a reason to weaken security.
See [Microsoft's alert-creation documentation](
https://learn.microsoft.com/azure/azure-monitor/alerts/proactive-failure-diagnostics).

For Container Apps platform logs, the December 27, 2026 central policy permits one explicit environment
diagnostic setting to the scenario's same-group Log Analytics workspace. Follow the
[bounded diagnostic-settings contract](
../hack-builder-workflow/references/allowed-azure-resources.md#container-apps-diagnostic-settings).
Configure `azure-monitor`, both console/system log categories and Dedicated tables without shared keys.
Unlike the Application Insights defaults, declare this setting in the reviewed IaC and validate its compiled
scope and destination. Do not assume automatic creation or live ingestion; other diagnostics remain denied.
Keep Dedicated in the submitted template. A null destination-selector readback is pending evidence, not proof
that logging failed and not a blocker for unrelated deployment. Apply the workflow's
[delayed-observation exceptions](../hack-builder-workflow/SKILL.md#deployment-completion-and-delayed-observations).
Verify console ingestion after the app runs; system logs need a natural platform event.
Repair actual wrong destinations/categories or missing declarations rather than waiving them.

Apply the workflow's same bounded exception for the reviewed Foundry parent `armFeatures` omission prediction.
Keep the full delta and warn; do not require a provider attestation or invent flag preservation/legal acceptance.
Retain managed identity/keyless configuration and verify the actual parent and child project after deployment.

Before returning implementation, reconcile the architecture's resource/configuration inventory with the actual
compiled graph: API/SKU, explicit supported managed identity, exact scoped grants and principal types, settings,
producer outputs and consumer dependencies. Include identity in the initial request, not a later manual repair.
Do not rely on defaults to create required projects, agents, diagnostics or grants, or add unsupported identity
properties to resources without that capability. Use `principalType` on new role assignments to avoid a known
principal-replication race. No new local scenario-test suite or separate lint receipt is required.

## Reference tagging

Require `SecurityControl: 'Ignore'` for every azd reference deployment validation on the resource group
and each scenario resource that supports tags. A missing required tag blocks the affected validation;
do not assume that the tag changes the effective Azure policy or grants permission to bypass it.

Normal `tags` properties on permitted reference resources are not `Microsoft.Resources/tags` extension
resources; use the normal properties where supported. A subscription reference wrapper must include the
literal group tag and preserve other reviewed existing group tags. For group-scoped references, verify and
apply the group tag separately within authorized scope; the compiled workload cannot prove it.
The separate author-validation networking capability still forbids exclusion tags.
Do not silently replace existing tags or override stronger tenant controls. Where the required group tag
cannot be applied through an authorized approach, report the blocker instead of claiming partial success.

Never include this tag in ARM export packages for delivery, including Skillable challenger and coach templates.
ARM compiled from the reference Bicep is still the reference deployment, not that portable export;
do not claim a Bicep compilation automatically removes the tag. Verify each delivery template separately.
See [Azure tag template behavior](
https://learn.microsoft.com/azure/azure-resource-manager/management/tag-resources-templates).

## RBAC reconciliation and verification

Carry the architecture's required workload and deploying-user permissions into an implementation
inventory: principal, operation, role definition, exact resource scope, assignment mechanism,
installation order and verification. Include the app's managed identity and its Foundry project
operations explicitly; do not assume an account-level OpenAI role grants project agent operations.
Confirm the needed role against current official guidance and the complete role definition, including
actions, data actions, wildcards, exclusions and scope. Use only roles allowed by the resource policy;
avoid assuming an exact-string search proves a permission is absent. Account for the full privileges
of a role, not just the missing action.

Implement each required grant once through policy-compliant Bicep or, where necessary, a separately
reviewed installation step wired into the authorized lifecycle. For Bicep use stable assignment IDs;
for existing deployments inspect actual assignments within authorized scope, including inherited
assignments, conditions and applicable denies, before choosing whether to reuse or create a grant.
Do not treat matching names, principal client IDs, or a proposed assignment as proof of effective access.
On an assignment conflict, reconcile the actual principal, role definition, scope and assignment ID;
never delete or omit a required grant merely to make provisioning pass. If equivalence, policy compliance
or authority cannot be established, leave the affected operation blocked and report the evidence.

Any non-Bicep installer must use actual deployment outputs rather than stale resource-name assumptions,
have a read-only verification mode and fail explicitly when a required assignment is missing or cannot
be inspected. Verify CLI argument combinations and error handling. Include its precise grants and
authorization in the deployment review; an ARM what-if cannot show non-ARM role writes.
Inspect missing/existing/conflicting assignment handling, exact principal/role/scope and lifecycle ordering
in Creation review; do not create scenario-owned local test gates. Report static evidence separately
from authorized live verification: confirm effective access and the actual managed-identity Foundry
operation after deployment. A successful build, provision or role-list query alone does not prove access.

## Implementation and evidence

Complete and report architecture before creating or changing infrastructure; do not wait for rendered diagrams.
Inspect existing implementation read-only where needed; reconcile material design changes before implementing them.
Apply [builder-owned resource-group targets](
../hack-builder-workflow/SKILL.md#builder-owned-resource-group-targets) before authoring deployment wiring.
Resolve the exact group locally instead of requiring a user-supplied name; preserve an existing reviewed target.
Keep the group name and environment consistent in IaC, azd configuration, review and what-if commands.
For new azd references, wire the planned group's creation into the reviewed deployment lifecycle.
Use a subscription-scoped entrypoint with one group and one inline, group-scoped workload module as
bounded by the [reference exception](
../hack-builder-workflow/references/allowed-azure-resources.md#reference-validation-resource-group).
Keep the reviewed group name, workload module target, azd environment and deployment parameters consistent.
Use the resource-group scope within the workload for resource names and scoped roles. Preserve existing
group-scoped references unless the user reviews a material change. Naming and local configuration do not
authorize Azure writes. The separate Skillable ARM export remains group-scoped and never creates a group.

1. Read requirements, architecture, region evidence, Bicep/Foundry instructions,
   consolidated patterns and the applicable artifact templates.
1. Discover governance only within authorized Azure scope. Verify current AVM
   module metadata, schemas and versions. Never invent policy/capacity evidence.
1. Persist `04-implementation-plan.md`, then implement `infra/` and `azure.yaml`
   for new references with managed identity, least privilege, secure networking and documented
   parameters/outputs. Follow the [reference deployment method](
   ../hack-builder-workflow/SKILL.md#reference-deployment-method) for existing ARM-only references.
   Retain historical evidence, user changes and existing deployed resource names.
1. Wire real project/model/app outputs, runtime fixture installation and hooks.
   For Container Apps, export `AZURE_CONTAINER_REGISTRY_ENDPOINT` from
   `registry.properties.loginServer`; the registry name is not its login endpoint.
   Before deployment, inspect each `azure.yaml` Container Apps service against its planned resource:
   its `azd-service-name` tag must equal the service key. Trace the selected azd deployment strategy end to end,
   including registry output, pull identity and scoped role, image publication and the first revision.
   The image and pull access must exist when the revision needs them; resolve circular provision/publish
   dependencies within the reviewed design. Do not silently use a public image, expand access or weaken
   networking as a bootstrap. Record what was locally verified and what requires authorized live validation;
   a compiled template or a successful registry output alone does not prove image pull.
   Inspect the actual compiled template and deployment scripts during Creation review:
   reject sample/placeholder images, verify intended registry and managed-identity pull wiring,
   and trace initial/reprovision ordering without overwriting a working image.
   Record exact commands and results in the implementation or deployment summary. A static check cannot
   prove Azure image publication or a pull; keep those as live checks after the authorized deployment.
   The policy check warns on the known Azure hello-world image and explicit Container Apps logging shared keys;
   it does not detect every placeholder, indirect expression or logging path. Inspect the actual platform and
   application log paths, including provider-generated resources and keys.
   An unapproved shared-key path or unlisted required diagnostic resource blocks deployment, not monitoring.
   Integrate the application specialist's returned wiring proposal serially through the conductor.
   Apply [sample application accounts and Azure resource access](
   ../hack-builder-workflow/SKILL.md#sample-application-accounts-and-azure-resource-access).
   Provision separate least-privilege workload managed-identity and deploying-admin RBAC assignments,
   including the data-plane roles needed for complete initialization and acceptance.
   Resolve the deployer's object ID automatically, make assignments idempotent and include ARM assignments in what-if.
   Implement the complete [deployment-user full scenario access](
   ../hack-builder-workflow/SKILL.md#deployment-user-full-scenario-access) matrix from architecture:
   administrative control-plane roles plus full data-plane roles/service-native grants for every component.
   Reader-only grants are insufficient for components the user must manage; workload roles remain separate.
   Capture non-ARM grants in installation automation and the deployment review, and wire user-credential
   access probes into post-deployment validation. Missing grant authority is an explicit completion blocker.
   Sample local-account setup needs no Entra registration, Graph application write or admin consent.
   Follow the workflow's
   [scenario-owned application identity setup](../hack-builder-workflow/SKILL.md#scenario-owned-application-identity-setup).
   Generate idempotent identity setup/verification and deployment configuration wiring for required registrations.
   Distinguish directory operations from ARM/Bicep what-if; plan their authorization and real ID capture
   without asking the user to supply IDs for objects that this solution is intended to create.
   Treat solution-created IDs, endpoints and installation receipts as deployment outputs, not user inputs.
   Wire their producer/consumer ordering in the azd lifecycle:
   authorized identity setup, output capture,
   dependent provisioning/configuration, then real authentication tests. Verify current supported resource
   providers/hooks before choosing the mechanism; ARM Bicep does not automatically manage Graph objects.
   Local-only scaffolding must remain buildable without pre-existing tenant objects.
1. Implement only policy-permitted
   [private-workload management access](../hack-builder-workflow/SKILL.md#private-workload-management-access)
   from the completed design. Do not generate management VMs, Bastion, VPNs or other unlisted dependencies.
   Preserve private-only requirements; report an incompatible design rather than inventing a network workaround.
   Keep separately approved author-validation networking out of reference/delivery workload templates.
   Wire the selected permitted publishing/initialization path into the lifecycle and review its scope/cost.
   Cloud reachability and effective identity/data access are Azure acceptance, not local-emulator prerequisites.
1. Return implementation evidence for the conductor's Creation review;
   return material design changes to the conductor.
1. Run `az bicep build` and the compiled resource-policy check on final changed artifacts.
   Inspect compiler diagnostics; no separate mandatory lint receipt or scenario test suite is required.
   A successful compile, policy check or what-if alone is not runtime acceptance.
   Prepare what-if commands/targets; Azure execution needs its own authorization.
   Record exact results and blockers before proceeding.
   Follow the workflow's [task-continuity contract](../hack-builder-workflow/SKILL.md#display-only-progress)
   after partial infrastructure checkpoints; a passing foundation is not a completed reference or a task handoff.

The [preserved infrastructure procedure](./references/historical-bicep.md)
retains governance and implementation detail. Historical roles, tool declarations
and handoffs are not active instructions. Perform the contracted infrastructure task yourself;
return authorized deployment preparation to the conductor for `az-07-deployment` under the
[workflow phase](../hack-builder-workflow/SKILL.md). Do not delegate or deploy from this task.
