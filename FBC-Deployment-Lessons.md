# FBC Builder deployment lessons

## Scope and evidence cutoff

Scenario: `andrew-test-bob-2`.
Evidence cutoff: the sixth deployment continuation and the subsequent accepted blocked infrastructure result,
December 30, 2026 UTC (December 29 Pacific). The latter records observations at 05:30:37 UTC.

This is a retrospective, not another deployment stage or readiness audit.
It builds on the earlier investigations and the subsequent actual fourth, fifth and sixth outcomes.
The main infrastructure owner has returned. Its verified local repair and remaining blockers are included below.
No instructions, policies, code, approvals or workflow fingerprints were changed by this study.
Only this report and its session JSON companion were written.

## Bottom line

Make generation and integration correct earlier; run the real installed tool boundaries once;
reuse valid evidence; and check outputs after their producers.
Do not replace those improvements with fewer identity, permission, security or runtime controls.

Managed identity was not shown to be the problem to remove.
Azure rejected project creation because the generated Foundry parent account had **no managed identity**:
"To create projects, you must enable a managed identity on your resource."
The workload identity is separate, and its live access has not been tested.
Current [keyless requirements][identity] remain binding.

## Latest verified boundary

- **Locally repaired, not deployed:** `SystemAssigned` identity is now compiled on the same permitted Foundry parent.
  Recovery is rebound to the actual sixth failure. Build/lints, policy and 17 distinct focused methods passed.
  No extra identity resource, role, Graph call or authentication fallback was added.
  The parent verified 26 protected inputs and unchanged application source without repeating those executions.
- **Preview succeeded; safety comparison failed:** one actual native what-if returned
  3 Create, 17 Modify, 7 NoChange and 1 Ignore.
  Beyond the intended identity addition, it predicts deletion of `properties.armFeatures`,
  containing three existing TextAnalytics/ComputerVision legal/Responsible-AI acceptance flags.
  This is a rejected prediction, not an actual deletion or provisioning failure. No new Azure write followed.
- **Logging remains independently unresolved:** both raw APIs explicitly return the destination property as null.
  No supported repair or resource-specific null equivalence was established.
  The new preview stopped before the later logging gate; its offline tests are not a live pass.
  No current retry review is being requested while either provider-semantic blocker remains.

Evidence: [accepted blocked owner result][r], [identity/logging findings][repair]
and the deployment journal's **Local Foundry identity repair and unresolved provider semantics** section
(lines 1547-1588 of the [journal][journal]).

## What actually caused the repeated stops

Ranked qualitatively by demonstrated blocking effect, not invented time attribution:

1. **Generated omissions and incomplete integration.**
   The parent account identity was missing; it is now repaired locally but remains unapplied.
   Earlier, generated service paths were wrong;
   startup settings, ports, telemetry and initialization ordering needed late reconciliation.
   The earlier investigation established those startup issues; they were not audited again.
1. **Brittle validation contracts.**
   Interrupted recovery initially demanded outputs from a foundation that had never completed.
   Later, exact preview profiles blocked supported explicit-default preservation before new writes.
   Current payload pinning also exposes undocumented provider fields whose safety cannot be assumed.
1. **Installed vendor lifecycle behavior missed by local mocks.**
   Windows CLI argument handling, nested .NET discovery, source-mutating vendor initialization
   and Docker initialization during foundation provisioning were not all exercised up front.
1. **Actual provider behavior.**
   Concurrent Foundry child writes conflicted. Later, a diagnostic operation succeeded,
   but the required destination field still read back as null. New legal-flag preview semantics remain unproven.
1. **Review and reporting amplification.**
   Cross-owner returns triggered the existing new-review rule.
   Broad review fingerprints and an oversized receipt command added reconciliation work.
   These controls cannot be silently bypassed.
1. **Missing external acceptance inputs.**
   Original synthetic data, protected acceptance keys and numeric thresholds remain absent.
   They block original-data acceptance, but did not cause these provisioning errors.

Evidence: [first/second attempts][first], [third attempt and recovery][third],
[fourth continuation][fourth], [fifth continuation][fifth], [sixth continuation][sixth].

## What to change

These are recommendations, not changes already implemented by this study.
Priorities 1-6 preserve current policy and should extend existing sections, not add another wrapper or gate.

### 1. Generate required Foundry account identity and ordering up front

Target: [Foundry instructions][foundry], **Use Foundry Resources and Projects**, lines 40-48.
Extend the existing Bicep implementation wiring rule rather than duplicating agent checklists.

Proposed wording:

> For a direct child project, generate the supported managed identity on its Foundry parent account,
> separately from the workload identity. Verify current account/project API and identity semantics.
> Make parent readiness and account -> model -> project ordering explicit.
> Check the compiled identity before deployment and actual identity after provisioning.
> Project creation and runtime managed-identity access remain separate acceptance facts.

Why: the sixth continuation successfully updated the account/model but deterministically rejected the project.
The compiled account omitted identity, and actual readback confirmed null.
The owner has now fixed that omission locally using the official basic Foundry example's `SystemAssigned` pattern
on the same AIServices/S0 account. No additional UAMI, role or Graph operation was introduced.
The change is not applied; its principal remains a future Azure-generated output, not a verified live identity.

### 2. Exercise real CLI/azd integration before sealing source and image evidence

Target: [Bicep skill][bicep], **Implementation and evidence**, lines 124-139.
Clarify [Service-aware prerequisites][prerequisites], lines 332-346.

Proposed wording:

> Exercise the actual installed CLI argument boundary and phase-safe installed-azd initialization,
> not only mocked commands or YAML assertions. Resolve the real nested project and Dockerfile/context.
> Stabilize supported nonsecret vendor metadata before source fingerprinting.
> Trace service/tool initialization even during foundation provision.
> Reuse unchanged observations; recheck only the affected existing host after failure.
> Never install tools or change shared defaults as a recovery shortcut.

Why: first-attempt `az.CMD` split a query URL; second-attempt azd could not locate the nested project.
Real discovery and stable `UserSecretsId` metadata fixed those local boundaries.
On the sixth continuation, azd itself required Docker before image publication.
Restoring the same existing host and inspecting the same tested image enabled a guarded retry.
An initial absent-group discovery check must not become a repeatable check against retained live resources.

### 3. Preserve explicit supported state; compare preview semantics, not incidental shape

Target: [Bicep skill][bicep], **Implementation and evidence**, lines 99-139.
Link from [deployment skill][deploy], **What-If Best Practices**, lines 291-297.

Proposed wording:

> Explicitly declare intended approved writable security/default values where the verified API/SKU supports them.
> Preserve existing state; never toggle a security feature to satisfy preview.
> Compare property reports by unique path while retaining strict types, actual array semantics,
> full Create payloads, complete resource/change sets and approved meaningful deltas.
> Reject unknown changes, duplicate paths and analysis gaps.
> Capture the full rejected response; repair the supported declaration/profile instead of sampling until it passes.
> Classify report shape, supported desired state, unknown predicted provider deltas and observed applied behavior
> separately. Absence from a public schema is not proof a field is read-only or harmless to omit.

Why:

- Fourth: an `enableFips` false-to-omission delta stopped writes.
  The repair explicitly preserved false using a verified writable environment API.
- Fifth: registry task bypass stayed false before and after, while the old profile expected its removal.
  Explicit `networkRuleBypassAllowedForTasks: false` and removal of only that obsolete profile Delete fixed it.
- Sixth: the repaired guard passed and Azure accepted environment and registry updates.

These are actual write-acceptance observations, not just passing previews.
They do not establish final runtime acceptance or authorize arbitrary false/null/omitted equivalence.
Keep current schema/SKU research; do not make this scenario's API versions permanent universal defaults.

The latest identity candidate illustrates the limit: its preview predicts an additional `armFeatures` Delete.
The exact account schema has no definition for that field, and an attempted read-only assertion failed.
Neither supported preservation nor no-effect omission is established.
Byte/payload pinning can turn provider representation differences into repeated stops, but this delta is not
proven to be only representation. Retain the full rejected response and seek authoritative provider semantics;
do not declare every undeclared property harmless or invent legal acceptance.

### 4. Replace blanket all-gates wording with producer-dependent checks

Target: [validation skill][validate], **Pre-Deployment Validation Gates**, lines 63-68.
Replace the blanket "All gates must pass before deployment proceeds" statement.

Proposed wording:

> Each required check blocks its consuming operation.
> Before deployment require applicable local validity, selected target/authority, policy,
> regional eligibility and preview/scope checks.
> Producer-dependent outputs, grants, digests, accounts, endpoints, runtime MI and ingestion remain pending
> until their producer succeeds, never passed by absence.
> Missing required output after reported producer success is a failure; read/permission errors remain explicit.
> Interrupted recovery verifies exact settled partial state without requiring completed outputs.

Why: failed deployment outputs were null, and successful `azd env refresh` recovered zero values.
The bounded recovery path legitimately preceded completed outputs.
Existing diagnostic configuration can still be checked before an app exists;
application log ingestion cannot.

### 5. Reuse accepted executions instead of repeating suites at every handoff

Target: [delegation contract][contract], **Phase persistence and repair**, lines 79-95.
Align [validation agent][validator-agent], lines 26-29, with the validation skill's existing reuse rule.

Proposed wording:

> Rerun the failing and directly affected checks after repair.
> Reuse accepted unaffected executions when source, build definition, environment and evidence linkage remain valid.
> Integration may verify hashes/currentness without repeating owner suites, cloud reads or image builds.
> Record executed, reused and deferred separately; integrity refresh is not a new test or live proof.
> Refresh affected evidence after relevant failure, changed state or genuine staleness.

Why: the registry owner actually ran 12 focused cases, build/lints, policy and one full read-only recovery.
The subsequent combined refresh checked integrity only, retaining those executions.
Unchanged 46 .NET/3 client test and image/browser/design evidence was correctly reused.
This did not remove the required operational build/setup/publication receipts.

Evidence: [accepted owner executions][o], [accepted receipt-only refresh][c].
The latest repair similarly ran only focused methods: 17 distinct methods passed, not a new full-suite result.
Its actual preview guard still failed. Compilation and focused-test success must not hide that failure.

### 6. Report reached, applied, persisted and runtime-verified outcomes separately

Target: [deployment skill][deploy], **Post-Deployment Validation**, lines 300-347.
Extend [task-result reporting][contract], lines 154-180.

Proposed wording:

> Distinguish planned, attempted, actually applied, readback-verified and runtime-verified outcomes.
> Capture nested provider errors and operation evidence before choosing a repair.
> An unreached correction cannot have failed to persist.
> A succeeded operation does not prove a field persisted or logs arrived.
> Preserve a policy mismatch for supported investigation; do not normalize it or promise an unexecuted manual fix.
> Report local-only, partial-foundation, completed installation and live acceptance distinctly.

Also keep concise exact command/results in summaries and oversized verbatim commands in existing owned evidence.
A receipt-format correction is bookkeeping, not a reason to rerun tests or redeploy.

Why: fourth/fifth never reached the logging correction.
Sixth did: the diagnostic operation succeeded, yet two APIs still returned null instead of `Dedicated`.
The manual setup guide was documented and source-checked, but never executed.
Latest diagnosis confirms the raw property is explicitly present and null under `properties` in both APIs;
this is not an absent field or a mistaken root-level lookup.
Generic guidance allowing `Dedicated` or default null does not prove equivalence for this resource.
Because the correction was actually attempted, the old recovery-only pending-null exception has been removed.
The latest real run failed earlier on the account preview, so it did not execute the later logging gate live.

### 7. Separately decide whether to maintain returned-task retry semantics

This is an **optional workflow-maintenance decision**, not an operative recommendation to bypass current guards.

Exact targets:

- [Deployment skill][deploy], **Failed deployment and portal retry**, lines 71-86.
- [Conductor][conductor], deployment step, lines 270-279.
- [Deployment agent][deployer-agent], lines 31-36.
- [Delegation contract][contract], **Exactly three normal approval gates**, lines 236-251.
- [Workflow][workflow], **Authorization continuity and consolidated review**, lines 190-205.

General matching-scope reuse wording conflicts operationally with the specific requirement for a new decision
after a failed/blocked task returns. Under current rules, the specific returned-task guard still applies.

If explicitly authorized for maintenance, possible replacement wording is:

> A returned technical defect does not alone revoke matching installation consent.
> After owner repair and affected validation, resume only when actual user authority and reviewed semantic scope
> remain unchanged, with current repaired-artifact integrity and original decision provenance retained.
> Changes to targets, resources/SKUs, principals/grants, operations, security/networking,
> data exposure or reviewed cost limits require a fresh exact-scope decision.
> Missing authority, unprovable equivalence, explicit stops and actual denials still block the affected work.

Changing this requires coordinated helper/guard/portal behavior and focused regression changes, not prose alone.
Adding the missing parent identity is not preclassified as same-scope by this report.
No resource-policy change is proposed. Removing MI or accepting null `Dedicated` would require separate,
explicit central-policy maintenance; the user's troubleshooting comment is not that authorization.

## What worked, what can wait, and what remains unknown

| Item | Observed outcome | Correct disposition |
| ---- | ---------------- | ------------------- |
| CLI/azd boundaries | Repaired transport/discovery passed | Keep real boundary checks; reuse unchanged proof |
| Environment/registry defaults | Sixth actual updates succeeded | Reuse narrow lessons, not broad exemptions |
| Foundation/model resources | Created and later updated | Not project, inference or application success |
| Parent account identity | Locally compiled as SystemAssigned | Not applied; no generated principal or runtime proof |
| Recovery provenance | Rebound locally to sixth failure | Latest guard remains blocked, not retry-ready |
| Undocumented legal flags | Preview predicts armFeatures Delete | Unknown effect; no actual deletion or waiver |
| Local app/image tests | Accepted 46 .NET and 3 client executions | Reuse unchanged source-linked evidence |
| Registry repair validation | 12 focused owner cases actually ran | Later receipt refresh was not another execution |
| Latest owner checks | 17 distinct focused methods passed | Not full-suite or preview-guard success |
| Diagnostic setting | Operation succeeded; destination still null | Configuration blocker, not ingestion proof |
| Scenario grants | Nine of eleven exist | Missing project grants and effective access remain open |
| Accounts/private guides | Producer not reached | Deferred, not safe to remove |
| Image publication/digest | Producer not reached | Local image ID is not a remote manifest digest |
| App endpoint/login/workflows | App absent | Unknown/deferred, not evidence checks are unnecessary |
| Workload MI and agent calls | App/project absent | Unknown; no demonstrated runtime MI failure |
| Console/system/app telemetry | Required events not produced | Ingestion deferred; configuration still must be valid |
| Original-data acceptance | Pack/keys/thresholds absent | External blocker; representative tests do not replace it |

Fifth/sixth did not repeat broad provider/quota/tool audits before starting azd.
They reused accepted evidence and retained mandatory hook checks.
The lesson is targeted reuse, not "skip all checks".
Successful allocation here neither reserves future capacity nor proves another target deployable.

## Minimum future deployment sequence

1. Generate the complete identity/service/build/startup contract and stable vendor metadata.
   Compile/lint/policy-check actual artifacts; run changed behavior and real safe CLI/azd boundary checks.
1. Verify current target/authority and applicable authorized regional eligibility.
   Inspect native preview and provide one coherent existing deployment scope review with costs and limitations.
   Reuse matching current evidence and consent where existing guards permit.
   Resolve unknown provider/legal-state deltas before declaring the candidate retry-ready.
1. Run the actual reviewed azd foundation lifecycle promptly.
   Check only current lifecycle prerequisites; diagnose nested errors and settled partial state before retrying.
   Route owner repairs without security, permission or resource-write bypasses.
1. After successful foundation, verify real outputs, required configuration, grants and initialization access.
   Obtain the genuine operational tested-image receipt; initialize accounts/create private guides;
   publish the tested image and capture its immutable digest.
   Then perform digest-bound app preview and second guarded provision.
1. After each producer exists, prove effective human/workload access, inference/agent calls,
   deployed login/authorization/workflows and controlled-event telemetry ingestion.
   Complete original-data acceptance only with actual inputs.
   Keep completed installation separate from runtime proof and later suitability approval.

## Remaining limitations at this cutoff

- Parent identity and sixth-attempt provenance are fixed locally, but are not applied or deployment-ready.
- Cognitive Services/ARM clarification is needed for `armFeatures` preservation/no-effect semantics.
  The predicted legal-flag deletion is neither an observed actual deletion nor established harmless behavior.
- `Dedicated` readback remains null after an actual succeeded diagnostic operation under the desired template.
  Azure Monitor/Container Apps clarification is needed; current [diagnostic policy][diagnostics] remains binding.
  No supported alternative repair, authoritative null equivalence or ingestion success is established.
- Project and two grants are missing. Complete outputs, operational image receipt, accounts, publication and app
  have not been produced. No successful deployment receipt or live MI/agent/login/telemetry acceptance exists.
- Original input pack, protected keys and numeric thresholds remain absent.
- Retained resources may incur costs. No cleanup, publication, event rollout or suitability approval is inferred.
- Both provider-semantic blockers remain genuine. No unchanged retry or new approval is being requested.

No cloud calls or technical test suites were run for this retrospective.
Evidence links below are local repository-relative references; generated/portal evidence may not ship in another clone.
A later verified outcome may be appended separately without rewriting this cutoff's findings.

[first]: generated-scenarios/andrew-test-bob-2/06-deployment-summary.md#exact-failure-and-reproduction
[third]: generated-scenarios/andrew-test-bob-2/06-deployment-summary.md#settled-operation-and-guarded-recovery-diagnosis
[fourth]: generated-scenarios/andrew-test-bob-2/06-deployment-summary.md#actual-commands-outcomes-and-diagnosis
[fifth]: generated-scenarios/andrew-test-bob-2/06-deployment-summary.md#actual-retained-state-and-logging-disposition
[sixth]: generated-scenarios/andrew-test-bob-2/06-deployment-summary.md#settled-partial-state-evidence
[identity]: .github/skills/hack-builder-workflow/SKILL.md#sample-application-accounts-and-azure-resource-access
[foundry]: .github/instructions/az-foundry.instructions.md
[bicep]: .github/skills/az-scenario-bicep/SKILL.md
[deploy]: .github/skills/az-azure-deploy/SKILL.md
[validate]: .github/skills/az-azure-validate/SKILL.md
[workflow]: .github/skills/hack-builder-workflow/SKILL.md
[prerequisites]: .github/skills/hack-builder-workflow/SKILL.md#service-aware-prerequisites
[contract]: .github/skills/hack-builder-workflow/references/delegation-contract.md
[validator-agent]: .github/agents/az-08-validation.agent.md
[conductor]: .github/agents/az-01-conductor.agent.md
[deployer-agent]: .github/agents/az-07-deployment.agent.md
[diagnostics]: .github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[o]: .fbcbuilder-portal/scenarios/andrew-test-bob-2/agent-tasks/bicep-registry-preview-repair-result.json
[c]: .fbcbuilder-portal/scenarios/andrew-test-bob-2/agent-tasks/local-validation-registry-preview-result.json
[r]: .fbcbuilder-portal/scenarios/andrew-test-bob-2/agent-tasks/bicep-foundry-identity-logging-result.json
[repair]: generated-scenarios/andrew-test-bob-2/infra/foundry-identity-logging-repair-validation.json
[journal]: generated-scenarios/andrew-test-bob-2/06-deployment-summary.md

## Scenario `andrew-test-fullbrief-2` (December 31, 2026 UTC)

First complete reference plus composition, published as a public Skillable repository. Each item below reached a
real deployment or packaging and is now fixed in the reusable templates.

- **Direct template deployment in the hook.** The postprovision hook redeployed the template with
  `az deployment group create`. The reference deployment method forbids that. Fix: the hook stores the image digest,
  repository, display name and agent name with `azd env set`, `main.parameters.json` binds them, and a second
  `azd provision` (guard variable `FBC_HOOK_PHASE=rollout`) rolls the app out. The portable Skillable export has no
  azd project, so `deploy_hack.py` still redeploys `azuredeploy.json` there.
- **Foundry file upload 403.** `ResourceMsiTokenDoesntHavePermissionsOnStorage`: the project identity had only Blob
  Data Reader on one container. Waiting did not clear it; a conditional Storage Blob Data Contributor at account
  scope did (about 80 seconds after the assignment).
- **ACR build.** `FROM --platform=$BUILDPLATFORM` is not parsed by the ACR Tasks dependency scan.
- **App accounts on Entra-joined Windows.** `DirectorySecurity.SetOwner` is rejected; the owner-only access rule
  alone works.
- **Foundry account rollout.** The second provision failed with `PublicNetworkAccess is required`, although the
  first deployment of the same template succeeded. Declare `publicNetworkAccess`.
- **Errors hidden by banners.** azd prints an "update available" banner last; keeping only the tail of stderr hid the
  real error. The hook now keeps the error lines.
- **Approval churn.** The deployment review fingerprint covers `infra/`, the Dockerfile and any new file in the
  scenario root, so each repair after approval needed a new review. Fix known defects in the templates first.
- **Packaging.** Challenger Assets were built from the reference (coach page and coach accounts included). They now
  build from `packages/participant` when it exists, for every audience except the coach.
- **Model throttling.** A burst of agent calls hit the model deployment limit and the app returned a bare 500. The
  app now returns 503 with a wait message. Capacity (50) is a cost and quota decision.
- **Forwarded headers.** Behind Container Apps ingress the app built `http://` redirects. Forwarded headers are now
  honored in hosted mode.
- **Known, accepted limit.** Logout removes the browser cookie but does not revoke a copied cookie for up to two
  hours. Rotating the security stamp would sign out every teammate sharing the participant account.
