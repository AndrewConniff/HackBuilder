---
name: az-scenario-architecture
description: >
  Use when designing the reference architecture, Azure SKUs, identity/data paths,
  agentic runtime patterns and allowed resource choices for a Foundry business scenario.
  Used by az-03-architecture in a bounded conductor task after completed requirements.
---

# Reference architecture

Build sheet: read the scenario's saved `build-sheet.json` first
([rules](../hack-builder-workflow/references/delegation-contract.md#build-sheet)).
Take the design patterns, resources and deployment plan from the sheet's `architecture` and `deployment` (made
by `foundry-agent-patterns/scripts/plan.py`); do not rerun the plan.
Do not repeat the lookup; for anything else use the
[lookup map](../hack-builder-workflow/references/lookup-map.md).

Follow the [delegation contract](../hack-builder-workflow/references/delegation-contract.md).
Own the contracted design outputs; return results, costs and unresolved blockers to the conductor.
Do not delegate, write shared progress or ask routine architecture approval.
Apply the [reusable support and creation contract](
../hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Prefer its common support baseline; the coach/reference adds Foundry configuration while learners build projects/agents.
Apply the [delayed-observation and explicit-creation contract](
../hack-builder-workflow/SKILL.md#deployment-completion-and-delayed-observations).
Inventory every selected asynchronous process with a sourced expected wait, real consumers, owner and manual check.
Avoid long waits in the timed learner path: preprovision, overlap independent work or choose a faster permitted
design without weakening security. Reconcile all required resources/settings/grants and supported managed
identities with their initial creation requests; do not assume they appear as provider defaults.

1. Read the imported requirements, any sibling `request.json`, and the mandatory allowed-resource policy.
   Do not ask users to choose, prioritize or reconfirm a budget or region, or present SKU as an architecture
   preference choice. Use supplied constraints without inventing a budget.
   The region is chosen at test deployment; prefer services available widely, and avoid any that
   `blocked-regions.json` would narrow sharply (such as Static Web Apps).
   Do not check subscription eligibility or quota in advance: the FBC workbook sets up the subscription.
   Cost remains part of the separately required deployment approval, not an architecture option.
1. Refine the requirements' policy-fit rows; do not restart the same assessment.
   Consult the [FBC Foundry design library](../../../Design%20Patterns/FBC%20Foundry/README.md) and any selected
   catalog source before designing from scratch. Reuse fitting designs/components with recorded provenance,
   evidence status and keep/change/remove differences. Old success is not current policy or target readiness.
   Prefer fewer services and the existing business-app template; justify each additional dependency by a requirement.
   Keep Creation review to schema/architecture/policy and wiring. Plan Azure business/security/identity/data
   acceptance in Azure, not as a local emulator, network recreation or custom privacy framework.
1. Leave `selectedRegion` null in `00-region-availability.json` until the user picks it at deployment
   ([subscription regional readiness](../hack-builder-workflow/SKILL.md#subscription-regional-readiness));
   no subscription availability or quota matrix.
1. Trace industry and any supplied business scope into personas, data ownership, app workflows,
   handoffs and acceptance. Units are optional; Generic means a workflow without unit targeting.
   For adaptations, source architecture is read-only guidance, not inherited
   deployment state, scopes, approvals or runtime evidence. Complete a fresh target design.
1. Reconcile the requirements' [learner and coach provisioning inventory](
   ../hack-builder-workflow/SKILL.md#learner-and-coach-provisioning-inventory) with the actual resource/data design.
   Confirm each audience's starting resources, support apps, fixtures, identities, setup and readiness checks in the
   existing deployment scope review. Include required support app hosting and initialization in cost and policy
   checks; do not assume learners will build a missing data-test app without an explicit task and usable instructions.
   This inventory does not create challenge plans or packages before suitability approval.
1. Before choosing services, run `python scripts\known_issues.py --services <ids>` (ids from the policy's
   `serviceIds`, plus `rbac`) and design around every `blocker` and `rework` entry. These are already
   researched; do not re-research them.
1. Use current Microsoft Foundry guidance and AVM metadata. Prefer the simplest
   design meeting business, identity, networking, residency and security requirements.
   Explain requested services that are unnecessary or unavailable; do not silently
   substitute them. Distinguish Basic/Standard requirements explicitly.
   Treat the application as a hackathon proof of concept: design only the workflows,
   components, initialization and operational behavior needed for confirmed acceptance.
   Do not add production-scale architecture or generic frameworks by default. Keep all required
   security, permissions, data isolation, recoverability and approval boundaries.
1. Review the selected [agentic pattern](../az-scenario-requirements/references/agentic-patterns.md)
   against the industry/unit outcome and simpler alternative. Define runtime roles,
   typed handoffs/state, permission boundaries, deterministic policies, human checkpoints,
   termination/budgets and failure recovery. Distinguish native Foundry features from
   app-hosted orchestration invoking Foundry; verify actual SDK/language and low-code support.
   Supporting Azure resources serve this behavior, not an architecture-only demonstration.
   Use [foundry-agent-patterns](../foundry-agent-patterns/SKILL.md) for the chosen pattern or combination. Record the page
   IDs, for example `P04 + K2 + P17`, in `02-architecture-assessment.md`. Take resources, roles, limits and the failure test
   from those pages, then check them against the allowed-resource policy. Do not search for build steps that a page holds.
1. Document resource/SKU choices, direct child Foundry project, real application
   invocation, data ownership, managed identity/RBAC, operations and cost.
   Apply [sample application accounts and Azure resource access](
   ../hack-builder-workflow/SKILL.md#sample-application-accounts-and-azure-resource-access):
   local app accounts, separate private participant/coach access guides, no consent-dependent Entra login,
   workload managed identities and scoped deploying-admin control/data-plane RBAC for full acceptance.
   Treat [deployment-user full scenario access](
   ../hack-builder-workflow/SKILL.md#deployment-user-full-scenario-access) as a hard design requirement.
   Record the deployment-user access matrix in `02-architecture-assessment.md` for every resource/data component,
   covering resource administration and full data read/write/manage access, not only app-required operations.
   Include IoT device registry/twin operations when applicable, exact scoped roles/grants, identity resolution,
   management-network reachability, grant authority and user-credential acceptance probes.
   Apply the workflow's
   [scenario-owned application identity setup](../hack-builder-workflow/SKILL.md#scenario-owned-application-identity-setup).
   Resolve necessary SPA/API registrations, ownership, scopes/roles, redirects and assignment policy here.
   Dedicated registrations are only for explicitly required non-default integrations, not sample-app login.
   Record directory installation permissions alongside Azure dependencies; do not defer routine identity
   implementation choices into repeated portal business decisions.
   Separate pre-existing integration inputs from deployment-generated outputs such as client IDs and endpoints.
   Plan dependency ordering so creation produces these values automatically; do not make new registrations'
   IDs or administrator receipts prerequisites for completing architecture or independent read-only preparation.
1. Distinguish private data from private networking. Private Blob containers with anonymous access disabled
   and managed-identity/RBAC access do not automatically require private endpoints.
   Apply
   [private-workload management access](../hack-builder-workflow/SKILL.md#private-workload-management-access)
   before implementation. Do not propose a management VM, Bastion or VPN: the current policy does not permit them.
   Preserve explicit private-only requirements and report any delivery-policy incompatibility early.
   Treat the separately approved author-validation capability as author-only, never a delivery workaround.
   Document usable human/automation paths and Azure acceptance only for the permitted design.
   Apply [authorization continuity and consolidated review](
   ../hack-builder-workflow/SKILL.md#authorization-continuity-and-consolidated-review):
   prepare a policy-permitted access-path repair and cost locally before requesting missing authority.
   Do not ask permission just to design or price it. Mark unauthorized discovery pending rather than querying,
   assuming an existing runner works, or blocking independent local preparation.
   Apply [setup versus hack architecture](
   ../hack-builder-workflow/SKILL.md#setup-architecture-versus-hack-architecture):
   document the complete setup/operator architecture separately from the hack/learner architecture.
   Do not preprovide the full management setup to learners by default or create a hack plan before approval.
   Post-approval composition may turn private access into a bounded challenge without removing coach access.
1. Decide the data timeline: which data exists at the start and which arrives in challenges 1–3. Record it with
   `"challenge": N` in `hack-spec.json` ([staged data](../hack-builder-workflow/SKILL.md#data-always-built-delivered-in-stages));
   the builder generates all of it from the supplied schemas.
1. Write `02-architecture-assessment.md` using the artifact template.
   Capture selected services and their purposes in the resource recommendations table, as well as alternatives,
   resource-policy compliance and unresolved decisions. Describe relationships in prose rather than drawing diagrams;
   the subsequent diagram specialist owns all diagrams, including embedded diagrams.
   For Application Insights, include the [permitted provider-managed default alert footprint](
   ../hack-builder-workflow/references/allowed-azure-resources.md#application-insights-provider-managed-monitoring)
   and its notification behavior in the reviewed scope. Do not invent a pre-provisioning policy blocker
   for those defaults; actual post-provisioning inventory remains required.
1. Perform the architecture validation gate below before reporting completion.
1. Persist decisions and return the design for architecture-dependent Bicep, application and diagrams work.
   This is the complete private reference architecture, not a learner starter.

## Architecture validation gate

Validate the actual proposed design, not just template headings or the presence of an inventory.
Record a traceability matrix in the assessment with requirement/source, selected design path,
applicable policy constraint, evidence, disposition (`pass`, `blocked` or `deferred`) and next action.

- Reconcile every mandatory input requirement with the completed brief. Do not discard a requirement because
  the brief omitted it. Trace each through entry point, processing, data access, external integrations,
  human decisions, outputs and failure/recovery behavior.
- Check the complete transitive resource inventory against the canonical policy document and JSON constraints:
  exact types, child/extension resources, SKUs, caps, region/model, ownership, authentication and operational
  restrictions. Include supporting connectors, connections, callback hosts, initialization and provider-generated
  dependencies. Permission for a parent service does not permit every connector or child resource.
- Check each public/private network setting against supplied security requirements and policy. Describe the
  actual operator, workload and automation access paths, DNS/reachability and authentication.
  Synthetic data, sample accounts and a public front end do not justify enabling public backend access,
  dropping private-access requirements or adding unlisted management infrastructure.
- For Teams or another required approval integration, verify current official support for the exact
  send/approve/callback path, connection resource types, authentication, tenant consent and licensing dependencies.
  Explain how the designated approver is authenticated and authorized, how the response returns to the app,
  and how an attributable receipt prevents unauthorized release. Cover rejection, timeout, duplicate callbacks
  and notification failure. A box labelled "Teams approval" is not evidence of a supported path.
  Do not substitute an in-app approval screen for explicitly required Teams approval without a user decision.
- Check consistency across resource recommendations, identity/access matrices, network choices, costs,
  learner/coach starting states and implementation handoff. Resolve contradictions before diagrams or Bicep.
  Use current official documentation for unresolved compatibility questions; reuse unchanged dated evidence.

Local policy and mandatory-requirement compatibility must pass before architecture is `completed`.
Return `blocked` for an incompatible or unverified essential design path; identify the conflicting requirement,
policy clause or missing support evidence and the narrow next action. Do not mark completion with these
conflicts hidden as limitations or defer their discovery to implementation. Continue independent local preparation.
Do not amend policy, weaken security or silently substitute services to obtain a passing result.

Live subscription quota, tenant permissions and runtime checks may remain explicitly `deferred` when they require
authorized reads or provisioned resources. Separate these from locally detectable incompatibilities; record
their owner and the later gate where they must pass. Do not claim deployment readiness or perform unauthorized probes.
Return evidence-backed assessments or exact commands/results for checks actually executed; design review is not a
runtime test. The compiled-reference resource-policy check remains required in the Bicep/validation stage;
do not generate infrastructure or fabricate compiled evidence merely to validate this design.

Read [preserved technical detail](./references/historical-architecture.md)
for assessment patterns. Its old roles, tool declarations and handoffs are
historical only. Execute the bounded architecture task using the
[workflow contract](../hack-builder-workflow/SKILL.md), without nested delegation.
