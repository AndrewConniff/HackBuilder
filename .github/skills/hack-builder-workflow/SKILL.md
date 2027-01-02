---
name: hack-builder-workflow
description: >
  Use when asked to build a hack, create a Foundry scenario, resume FBC Builder,
  approve a scenario, author hack packages, or deploy a hack event. Defines the
  native specialist delegation, scenario-first DAG, three normal approval gates,
  automatic post-suitability composition, minimal learner starter and separate optional team rollout.
---

# FBC Builder workflow contract

The user first needs proof that the story and technology work. A hack is derived
from an approved deployed reference solution, not built in parallel with it.
`az-01-conductor` is the single user-facing workflow owner. It delegates bounded work through the
Copilot-native `task` tool to the fixed specialist roster using existing skills.
`HackCreator Agent` composes as a subagent automatically after actual suitability approval;
its standalone manual compatibility entry remains supported.
Read the [delegation contract](references/delegation-contract.md) for the fixed DAG, ownership, result schema,
workflow tracking, review binding and testing limitations. Specialists never delegate or start portal hooks.
Only the conductor updates shared workflow/progress and integrates results; no nested conductor or CLI workers.

The separate `m365-challenge-builder` handles explicit M365 requests independently through its own skill;
it is not part of this Azure DAG. Its portal route and handoff are not yet integrated.

There are exactly three normal approval gates: Azure deployment scope, functional scenario suitability,
and GitHub publication. Complete imported input has no routine brief, architecture or challenge approval.
Genuine missing requirements, actual permission blockers, policy conflicts and material scope changes still stop
affected work. Explicit scoping-only/legacy source-selection requests stay bounded; they are not new routine gates.

## Phase persistence and repair

All agents apply [phase persistence and repair](references/delegation-contract.md#phase-persistence-and-repair).
Own correctable failures through diagnosis, repair and passing validation instead of returning the first error
to the user. The conductor coordinates cross-owner repairs and resumes affected phases without routine
continuation questions. Progress checkpoints and per-operation retry windows are not phase-abandonment limits.
Real stops, permissions, policy, scope decisions and existing review/approval guards remain binding.

## Hack types and the minimum starter

Hack types come from [hack-types.json](assets/hack-types.json). `fbc` uses this Azure workflow and only the FBC
workbook sheets; `m365-copilot` uses the independent M365 builder. All other types stay blocked until their
instructions are added. Input is a minimum viable scenario (brief plus data in the Blob pattern).
`scripts\build_starter.py` assembles the reusable [data viewer](../../../reusable%20templates/dotnet-hack-app/README.md)
or, for agent-only hacks, the [agent foundation](../../../reusable%20templates/azure-foundation/README.md#agent-only-hacks).
Do not regenerate data loading, tables, pagination or record lookup per scenario.

### One scenario file, one command

Import (and `build_starter.py`) drafts `hack-spec.json`: data shapes, agent instructions, answer tests and
optional `learnerPrompts`. Edit that one file instead of re-deciding data, agent and tests in each phase.

| Step | Command |
| --- | --- |
| Seed data and coach expected results | `python scripts\seed_data.py <slug>` |
| Check spec, app changes and learner leaks | `python scripts\hack_spec.py check <slug>` |
| Deploy data, agent, app image and sign-ins | `azd up` (runs `deploy\deploy_hack.py`) |
| Coach answer check after deployment | `python deploy\answer_check.py --endpoint <endpoint>` |
| Build the Skillable repository after approval | `python scripts\package_skillable.py <slug>` |

Changing the shared app needs a `customAppReason` in the spec; prefer data and spec changes.
Expected answers, test prompts and agent instructions are coach-only. Learner pages may list
`learnerPrompts` without answers; learners test on their own. Delivery validation rejects leaks.

#### Fast build

The default path: `az-01-conductor` runs the [fast build steps](../../agents/az-01-conductor.agent.md#fast-build-default)
itself, with no specialist handoffs, and keeps the three approvals. The delegated workflow below runs only on request.

#### What a learner starts with

Two settings in `hack-spec.json` decide it. Defaults favor a lab where everything is connected, unless the hack is about
building that connection.

| `learnerStarts` | The learner gets | Use it when |
| --- | --- | --- |
| `agent` (default) | Foundry account and model, a project, and a bare starter agent: "You are a helpful assistant.", no tools, no web search, no data. The app is connected to it | The hack is about improving the agent and connecting its data |
| `project` | Account, model and a project; no agent. The app is ready to connect | Creating the agent is a challenge |
| `account` | Account and model only. The app identity can already call any project they create | Creating the project is a challenge |

| `learnerConnects` | The app | Use it when |
| --- | --- | --- |
| `prebuilt` (default) | Its Foundry connection code is finished | The hack is not about connecting an app |
| `code` | The learner app ships a stub `FoundryAgentClient`; the learner writes `AskAsync` and reruns `Initialize.ps1` to rebuild | Writing the connection is a challenge |

The app is for teammates to check the data against the agent's answers: its Agent page sends a question with the records the
learner chooses. Whatever the start, the data sits in Azure Storage and is **not** connected to the agent; connecting it
and any other resource is the learner's work. Learner pages say what is provided (the build generates that list from these
settings), and learner files never hold the coach's agent instructions, tools or expected answers.
Each team gets its own deployment, and the coach deploys the full solution into a separate resource group.

#### Data always built, delivered in stages

Intakes usually supply data **schemas**, not data. The builder always writes the data: JSON Schema, field-list
JSON, data dictionaries (`*schema*`/`*dictionary*` CSV, Excel or Markdown) and header-only files are read
automatically; add fields to `hack-spec.json` yourself when the shape is only described in prose, then run
`seed_data.py`. Real supplied rows are kept as they are.

| Folder | Loaded | Learners | Coach |
| --- | --- | --- | --- |
| `data\participant` | At deployment | Yes | Yes |
| `data\challenge-NN` (1–3) | When challenge NN asks | `Upload-Data.ps1` in that folder | At deployment |

Mark late data with `"challenge": N` in the spec (or `input\challenge-N\` in the intake). Everything is built up
front; each late folder gets an `Upload-Data.ps1` that loads it to Blob storage and into the agent's File Search.
Late rows that extend an existing table continue its IDs. The learner page for challenge N must name the
`challenge-NN` upload step, and expected results account for which data is loaded.

## Mandatory allowed-resource policy

Read [the canonical allowed-resource policy](references/allowed-azure-resources.md)
before scoping or choosing resources. It applies to every phase, all resources/dependencies,
all agent contexts, reused scenarios and all learner/coach/event modes.
The portal identifies this currently sole profile as **FBC Resource Restrictions** (`fbc`),
selected by default. Its selection applies globally to the scenario and all deliverables.
Its deny-by-default types, SKUs and caps override older examples and service preferences.
Brief confirmation, deployment consent and suitability approval do not override it.
Only an explicit policy-maintenance request may edit the policy; never amend it to satisfy a hack prompt.
Keep stronger security requirements. Report incompatible requirements instead of silently adding
infrastructure, weakening security or offering a per-hack exception.

Compile the actual IaC and run `python scripts\resource_policy.py <compiled-reference.json> --reference`
for references, and the same command without `--reference` for delivery templates, before deployment,
suitability review and composition. Inspect initialization scripts and identity/ownership
requirements separately; a static ARM check cannot prove those behaviors.
Skillable delivery build/validation applies the same checker automatically, including conditional resources.
Unresolved policy fields are blockers, not inferred permissions. Preserve historical evidence unchanged.
Reference validation requires the `SecurityControl: Ignore` tag on the group and taggable resources;
portable ARM delivery must omit it. The default delivery checker rejects this reference-only tag.
The tag distinction does not expand the resource or SKU allowlist. The existing limits continue to apply
to references unless changed through explicit policy maintenance.

Map incoming capabilities to those restrictions in the existing requirements artifact before architecture.
Consult [Design Patterns](../../../Design%20Patterns/README.md), using its FBC Foundry library for this workflow.
Prefer the smallest fitting, evidence-labelled design and reusable Bicep/app components; justify extra dependencies.
Refine the same policy-fit/reuse decisions through design and implementation rather than repeating discovery.
Creation review covers schema, architecture, policy and wiring, not local recreation of Azure or scenario tests.
Real managed-identity, private-data and access acceptance belongs in authorized Azure validation.
Keep unrun cloud checks deferred, not passed. Reuse never transfers targets, authority or runtime success.
After successful validation, retain sanitized reusable designs/Bicep with source-version evidence in the library,
within repository write authority. Library housekeeping is not another approval or scenario-completion gate.

## Reusable support and creation contract

Use the existing [Azure foundation](../../../reusable%20templates/azure-foundation/README.md)
and [authenticated data-viewer app](../../../reusable%20templates/dotnet-hack-app/README.md)
as the common support baseline, not a new framework. Reuse Storage JSON/CSV, the shared authenticated app,
workspace-based Application Insights/Log Analytics, managed identities and scoped workload/deployer RBAC.
Add Key Vault only for genuine secrets; non-secret IDs, endpoints and settings use deployment outputs/app settings.
Adapt supplied data, business actions and Foundry configuration rather than rebuilding support per scenario.
The coach/reference mainly adds the reviewed model, direct child project and working agents.
Learners receive common support and a Foundry account. By default (`learnerStarts: agent`) they also receive a project and a
bare starter agent with the app already connected; see [What a learner starts with](#what-a-learner-starts-with).
Explicit requirements and the unchanged resource policy still determine the exact inventory and security.

Requirements precedes architecture. Bicep and application depend on architecture, not rendered images, and may
run in parallel with disjoint ownership. Diagrams also follows architecture; both architecture/runtime images
remain final deliverables and must finish before live-validation and suitability review, not before implementation.
For material changes, repair architecture before affected implementation and reconcile diagrams before live review.

The conductor owns **Creation review**, retaining stage key `local-validation` and file `local-validation.json`.
Perform one schema/architecture/policy-and-wiring pass over the integrated artifacts; reuse unchanged evidence.
Do not delegate a separate local validation task or impose mocked, unit, integration, client or UI scenario-test
gates. Local SDK, Docker and Checkov are not mandatory scenario prerequisites.
Existing test tools remain optional builder-maintenance utilities.
Build the app once on the authorized cloud build path, or reuse a reviewed unchanged image, then verify the app
after deployment. Record source/image/template versions and exact executed compile/build commands and results;
an assessment is not build or runtime proof. Rerun only changed components plus per-destination live smoke.

Requirements, architecture, application and Creation review may report successful evidence-backed
`assessments: [{name, status: "passed", summary}]` instead of fabricated command checks.
Real compilation, cloud build/deployment, live/package validation and publication commands still require
execution evidence. Preserve auth/target, provider and semantic what-if checks and consent; assume the policy's
region, SKUs and models are available.
Evaluate producer-generated IDs, endpoints, accounts, images and logs only after their producer; disclose
installation ordering and dependent checks in the review instead of inventing circular readiness gates.
Verify effective deployer/workload access, real model/agent/chat/business/error behavior and private-data/network
requirements after deployment. Apply the delayed-observation exceptions below: a null diagnostic destination
selector is not evidence that ingestion failed, nor a reason to block independent provisioning.
Keep the reviewed Dedicated declaration; record inconclusive readback and unobserved ingestion as pending, not passed.

A returned failed task alone does not revoke unchanged fingerprint-bound deployment consent.
After Creation review of an affected repair, reuse the current same-scope approval.
Changed scope, security, cost, targets, infrastructure or explicit review artifacts require a fresh affected review.
Explicitly supplied retry review details also require exact current consent for that review.
Retain failures, explicit stops/restrictions, denials and stale guards. Deployment fingerprints exclude diagram
images; live suitability fingerprints still include both diagrams. Reuse never grants authority or certifies a
new destination. Do not claim a new template was deployed or will never need future destination checks.

Use the operator-configured high-capability authoring model consistently for generation across the conductor
and specialists. Inherit host configuration; never pin a model name or claim the host configuration was changed.
This authoring choice does not change deployed model policy.

## Builder-owned data packs

"Supplied data pack" always means **FBC Builder supplies the pack** as part of the solution.
It is not a requirement for the user to upload an existing pack. Preserve and reuse actual imported datasets
and identities; when required synthetic files are absent or incomplete, author the missing scenario-specific
JSON/CSV or tabular data, mappings, review contacts, history, held-back cases and protected scoring keys.
Do not leave an otherwise authorable synthetic pack blocked on a "data owner" or ask the user to create it.
Scoring keys are expected business outcomes, not Azure credentials; preserve their coach-only isolation.

Requirements owns the pack's formats, scenario cases, required counts, expected outcomes and audience boundaries.
Architecture reconciles its storage/access and loader dependencies. Application owns authoring the data and loader
in its contracted paths before Creation review. The conductor routes missing generated fixtures to these owners,
not to the user, and resumes affected work without restarting or reprovisioning successful resources.
For scoping-only work, define this ownership without authoring files outside that scope.

Label each input as imported or builder-generated and record actual file hashes and release membership.
Never label generated data as an original user upload, overwrite supplied records, fabricate a released-data
receipt, or claim generated cases passed Azure acceptance. Derive protected expected results from the designed
cases independently of the application being evaluated. Check the real authored pack's schema, counts and
required output shapes during Creation; do not introduce local mocked/unit/integration scenario-test gates.
Unconfirmed business thresholds or genuine external-data requirements still need their actual decisions;
they do not excuse deferring independent synthetic authoring. Deployment, release, source/image fingerprints,
security and approval guards still apply.

## Deployment completion and delayed observations

Expected propagation and observation delays are not blanket deployment blockers.
After a successful resource operation containing the reviewed configuration, proceed with independent authorized
provisioning. Do not repeatedly redeploy unchanged Bicep to force a metadata field, table or portal view to appear.
Separate provisioning success, observed configuration, pending observations and real functional acceptance.
The [guide's wait catalogue](../../../FBC-Builder-HOWTO.md#plan-for-azure-wait-times) defines the normal exceptions.
For every selected asynchronous process, record its source, expected wait, producer/dependent steps, evidence,
owner, next-check time and manual validation in the existing architecture and deployment documents.
Unknown service timing needs current guidance, not an invented timeout or a passing default.

For the reviewed Foundry parent `properties.armFeatures` omission prediction, retain the complete native
what-if and record an unverified warning, not an automatic provider-statement gate.
The shared `scripts\deployment_observations.py` classifier recognizes only the known metadata flags on an
AIServices parent retaining SystemAssigned identity, project management and keyless authentication.
Do not drop the delta from the review, claim preservation/no effect, submit undocumented properties or accept
legal/Responsible-AI terms automatically. Relay the warning and include it in task limitations.
The actual approved target, full preview, resource policy and consent checks still apply.
After authorized deployment, verify the parent's actual identity and direct-child project creation/identity;
actual provider errors, denials, resource deletion or security changes are not covered by this exception.
Microsoft documents both [what-if deletion noise][what-if-noise] and [possible omitted-property resets][arm-modes].

[what-if-noise]: https://learn.microsoft.com/azure/azure-resource-manager/templates/deploy-what-if
[arm-modes]: https://learn.microsoft.com/azure/azure-resource-manager/templates/deployment-modes

- Logging and telemetry: submit the explicit route/settings, deploy the app and continue other resources.
  Container Apps diagnostic changes can take up to 90 minutes. Verify a fresh console marker afterward.
  Check system logs after a natural platform event; no event means pending observation, not failed routing.
  A null `logAnalyticsDestinationType` readback alone neither proves nor disproves resource-specific ingestion.
  Wrong workspace, missing enabled categories, shared keys or actual provider failures still require owner repair.
- RBAC, identity replication and token caches: create the reviewed identities/grants explicitly, then continue
  independent deployment. Wait/retry only the affected initialization or runtime operation.
  A denial is not a pass; retain its actual result. Do not assume effective access, broaden roles or use keys.
- Service/model readiness, DNS and grounding/indexing: keep actual operation/readiness evidence and generated
  outputs. Submit dependency-ordered infrastructure where supported, while continuing independent branches.
  Do not consume an unavailable endpoint, principal, image, model, secret or grounding asset.
  Failed operations, missing configuration and absent fixtures are not propagation exceptions.

Deployment and live-validation results may include `deferredChecks`, validated by
`scripts\deployment_observations.py`, with `name`, `kind`, `status: "pending"`, `resource`, `evidence`,
`expectedWait`, `retryAfterUtc`, `manualValidation`, `owner` and HTTPS `source`.
Kinds are `platform-logs`, `application-telemetry`, `rbac-propagation`, `identity-replication`,
`service-readiness`, `grounding-indexing` and `dns-propagation`.
The helper returns actionable `userMessages`; the conductor must relay them in chat, not only save JSON.
State that manual validation may need to wait. Deployment may complete with these pending observations.
Only noncritical logging/telemetry observations may remain pending at functional suitability;
all required business, identity, security, access and grounding acceptance still needs real proof.
Keep pending items out of passed boolean checks and carry unresolved warnings into the demo and coach guide.
An expired expected window triggers focused diagnosis, not automatic success, another approval or an endless retry.
Retain approval, policy, quota, actual permission and security boundaries.

Creation review must reconcile every architecture-required component with an explicit IaC declaration or reviewed
installer: resource/API/SKU, supported managed identity, RBAC principal/type/scope, settings, producer outputs and
consumer dependencies. Include managed identity in the initial request for each resource whose schema supports it;
the compiled policy checker rejects omitted/None identities on supported allowed types.
Do not add an unsupported identity property to Key Vault, Application Insights, email services or ordinary
children/extension resources. These accept workload identity access but do not all own an assignable identity.
No extra permissions follow merely from enabling identity. Document provider-generated IDs/default artifacts;
never rely on an undocumented default to supply a required resource, role, project, agent or diagnostic route.
Review the actual compiled graph once; no local mock scenario-test gate is introduced.

For time-limited hacks, move long setup into preprovisioning, start independent work during waits, or select a
faster policy-permitted equivalent during design. Prefer direct application responses/log streaming for immediate
learner feedback rather than a telemetry-ingestion milestone. Never replace required audit logging or security,
silently change the approved story, or pretend a preprovisioned result was produced by the learner.
Carry wait warnings, coach-owned setup, checkpoints and safe fallback instructions into post-approval content.

## Intake and local portal

The portal is a visualization and handoff layer, not an execution engine.
It imports the input pack and opens the real interactive VS Code custom agent using
`code chat --mode <agent> --add-file <handoff>`. It never launches Copilot CLI workers,
schedules stages, runs scenario tests/deployments or answers decisions.
Its optional System panel runs the existing read-only local prerequisite checker and verifies already-authenticated
CLI identity metadata on explicit request. It never installs tools, signs in, retains tokens or changes Azure defaults.
The agent performs the entire technical flow in VS Code through the existing skills.
Use `generated-scenarios\{projectSlug}` without silently changing the slug.

The normal user flow is:

1. Import an input folder or ZIP. The chosen scenario name determines the project slug.
   The portal copies its files under `generated-scenarios\{projectSlug}\input` and opens
   `az-01-conductor` in VS Code. Read all imported Markdown, structured metadata and data under `input\`
   for requirements and constraints, regardless of filename or folder. Review saved intake warnings;
   preserve supplied synthetic data and identities and clarify material conflicts.
   Do not ask users to choose or reconfirm cost or budget during scoping or architecture. Ask for the region only
   at test deployment ([regions](#subscription-regional-readiness)).
   The consolidated deployment review still presents targets and costs.
   Apply the builder-owned data-pack contract: reuse imported data and author missing synthetic files
   during application work rather than waiting for the user to provide them.
   Copy participant-appropriate data to the scenario storage account and embed it in the app
   where appropriate. Preserve held-back and protected data boundaries; do not expose answer
   keys or restricted files to participants. Importing does not authorize cloud operations.
   The agent must resolve missing information and pending approvals without assuming consent.
   An imported industry matching one unique catalog sub-industry maps to its parent industry;
   ambiguous or unknown industries require user confirmation.
   Explicit source selection retains fingerprint/source-safety checks; complete imported scope needs no routine
   brief confirmation. Legacy scoping-only reuse retains its explicit review/confirmation contract.
   Legacy portal briefs continue to use their existing scoping controls.
   Previously, users could enter a scenario brief directly in the portal.
   For legacy briefs, **Refine with AI** uses
   [adaptive prompt scoping](../az-scenario-requirements/SKILL.md#adaptive-prompt-scoping)
   to interpret the actual brief, spot architectural gaps/edge cases and ask only material follow-ups.
   It saves the original intake unchanged and records clarified scope in `scoping.md` beside `request.json`.
   Dedicated scoping stops before architecture, audits or Azure operations; an imported
   input-only workspace may already exist.
   **Confirm brief** records acceptance of that fingerprint and sends a fixed continuation to the same scenario
   conversation, resuming the normal workflow below. No user-authored follow-up prompt or new agent is required.
   **Save changes** sends a scoping-only revision request and waits for fresh confirmation.
   Older confirmation-only receipts and failed sends use the same **Confirm brief** action; no separate Continue button.
   Never dispatch or retry automatically during polling.
   Missing bridge acknowledgement is an explicit continuation failure, not successful execution.
   It is not a fixed questionnaire, stage scheduler or another agent.
1. The agent completes requirements and architecture, then implements infrastructure and the real app.
   Generate both diagrams from the completed architecture independently of implementation; reconcile them
   with the final design before live-validation/review. A blocked architecture stops dependent implementation,
   not independent work. The conductor performs Creation review under the reusable support contract above.
   The allowed-resource policy is the sole resource
   allowlist; retain applicable security requirements, deployment cost review and technical guidance.
   Before architecture, apply the same adaptive gap review to normal build requests; reuse answers,
   ask no questions when the brief is sufficient, and carry the clarified scope into requirements/design.
1. In that VS Code chat, approve the reviewed Azure deployment scope once; architecture is technical work,
   not an intermediate approval gate.
1. The conductor delegates deployment and validation, repairs only affected components and proves real behavior.
1. Approve the working scenario's suitability in chat; record the reviewed fingerprint.
   The conductor automatically delegates serial composition to `HackCreator Agent` in this same conversation.
   No separate composition chat or challenge approval is required; manual HackCreator remains available.
1. Receive the final GitHub-ready Skillable repository with independent challenger and coach deployments
   and separate instruction folders. Coach material in that repository is public.
   The portal's separate learner/coach exports remain available.

Permissions and approvals belong to the actual VS Code session. The portal neither grants them nor
creates another permission/decision queue. No repeated preflight, target, build or deployment approval
cards. Required checks remain agent work; only genuine blockers or material changes outside the
approved design require another decision. Preserve existing explicitly restricted instructions.
Never bypass actual host, tenant or Azure restrictions.

### Authorization continuity and consolidated review

Separate local preparation, authorized cloud reads, installation writes and working-scenario suitability approval.
Permission to use tools is not permission to change Azure or Entra, and a deployment approval is not hack approval.

#### Builder-owned resource-group targets

Resolve the planned resource-group name before presenting readiness or deployment scope.
Use `scripts\azure_context.py`'s `discover` helper with the existing identity observation and saved scenario context:
preserve previously reviewed targets and local `AZURE_RESOURCE_GROUP` settings. Without either, the helper
uses `rg-{environment}`, where an absent azd environment defaults to the scenario slug.
For example, an input-only `2nd-lamna-healthcare` reference proposes `rg-2nd-lamna-healthcare`.
This is a local naming proposal, not proof that the group exists or permission to create it.
Never borrow another scenario's group or change a previously authorized target silently.

Do not ask the user to invent a new group name or report a missing proposed name as a blocker.
Carry the resolved name consistently through the deployment scope review, parameter and azd wiring,
and exact what-if command. Ask only about actual conflicting targets or an explicit requirement to reuse
an externally managed group that cannot be resolved within existing authority.

Check group existence only within authorized read scope. A nonexistent planned group is an installation
dependency, not a naming question. Do not create an empty group during read-only preparation.
For a new azd reference, the policy permits a bounded subscription-scoped Bicep wrapper that declares the
reviewed group and deploys an inline workload into it; it does not apply to Skillable ARM delivery.
An authorized subscription-scoped what-if can be attempted for that exact template when the group is absent.
It may fail or leave nested changes unresolved; inspect and report the actual output and blockers.
For an existing group-scoped reference, keep group-scoped what-if pending if the group is absent.
Never silently widen an existing authorization or target.
Continue independent authorized checks and local work. Include any required creation in the reviewed deployment,
and do not mark the unavailable what-if passed or reinterpret readiness consent as deployment consent.
An `azd provision --preview` can initialize a resource-group-scoped Bicep deployment by offering to create
the missing group before the preview. Treat that creation as a write, not a read-only what-if; verify actual azd
version and behavior, and reuse or obtain matching scoped write authority before allowing it.

- Continue local analysis, public-documentation research, design/cost proposals, code and tests within the user's
  existing local scope. Do not ask permission merely to prepare a repair or price an unapproved addition.
  A local-only instruction still prohibits cloud operations; it does not block this local preparation.
- Reconcile actual user responses for the same scenario by target and operation, across current and legacy records.
  A later read-only grant does not revoke an earlier deployment grant unless the user explicitly withdraws or
  restricts it. An initial false intake flag, expired worker receipt or portal migration is not a revocation.
  Before requesting readiness authorization, check the actual earlier question and answer in the existing
  conversation. A confirmation of a specific proposed subscription readiness scope is a grant for that scope;
  a later grant for what-if alone does not revoke the earlier readiness grant. Check the target and any explicit
  restrictions; never extend that grant to a different target, Entra operation or deployment write.
  Agent-written summaries, status reports and derived authorization files cannot create or revoke user consent.
  Trace a claimed restriction to its actual user response, not merely a newer artifact timestamp.
  Honor actual explicit restrictions and host/tenant denials. If user responses genuinely conflict, defer only
  affected cloud operations and ask one focused clarification; continue independent authorized local work.
- Reuse matching approval for its exact targets, resources, directory operations and reviewed cost scope.
  Do not request routine reapproval for a build, unchanged readiness check, in-scope repair or installation step.
  Azure readiness reads and Entra ownership reads are distinct: run only those covered by actual authority.
  Missing read permission is not permission to query; mark the affected check pending and keep preparing locally.
- Before proposing a private execution-host repair, check the resource policy.
  Do not design unlisted management VMs, Bastion or VPNs as a prerequisite or offer them for deployment approval.
  For a permitted path, prepare its concrete wiring and cost using saved evidence and authorized discovery;
  otherwise label connectivity unverified. Do not require a preliminary choice between discovering and designing
  a runner merely to prepare this review. Report a policy incompatibility without weakening private access.
  Never create a host, alter networking or treat the author-validation capability as delivery authority.
- Before presenting the consolidated review, run `python scripts\predeploy_check.py <slug>` (and `--azd-preview` once the
  planned resource group exists; azd can offer to create a missing group, which is a write) and repair every finding.
  The approval fingerprint covers `infra/`, the Dockerfile and the scenario root, so a repair after approval costs a
  fresh review and approval.
- Present one consolidated new-scope review: what was already approved, the exact addition or conflict,
  account/tenant/subscription and resource targets, Azure reads/writes versus Entra reads/writes,
  security impact, incremental and total estimated cost, evidence and pending dependent checks.
  Explain each requested permission by the operation it enables and state what it does not authorize.
  Request only missing authority or the material change, not the entire previously approved deployment again.
  Genuine business choices and observed permission failures still require a decision; never invent their answers.

When exact-target Azure readiness reads are genuinely unauthorized, request the necessary provider and what-if
reads together, stating the target, scope and exclusions. Ask only for checks
not already covered by actual consent. Separate any Entra reads or writes and deployment writes; do not broaden a
local-only or otherwise restricted instruction. Run already-authorized checks as soon as the target and design
are known, before the consolidated deployment review where possible. Record the actual grant's source, target,
operations and restrictions in the existing deployment summary; the summary is a reference, not a new grant.
If source decisions cannot be verified or conflict, ask only the affected clarification.

Use `waiting_for_user` only when local preparation is complete or a genuine missing decision blocks further work.
Report a cloud step as blocked without implying all local work must stop. Once the scoped response is recorded,
continue matching authorized work in the same context. Event rollout, publication and suitability remain separate.

### Display-only progress

At stage start, completion, a real blocker and a user review boundary, the conductor alone writes a short report.
Specialists return progress/results to it; do not concurrently update workflow, status or shared work lists.

```powershell
python scripts\portal_status.py <projectSlug> --stage bicep --status running --summary "Creating infrastructure"
```

Stages are requirements, architecture, diagrams, bicep, application, local-validation,
deployment, live-validation, review, hack-content, hack-starter, hack-coach and hack-validation.
Statuses are running, pending, completed, waiting_for_user, blocked and failed.
The helper writes `.fbcbuilder-portal\scenarios\<projectSlug>\status.json` atomically
(or the existing legacy state directory). It has no leases, revisions, authorization or execution gates.
Write truthful summaries without secrets. A completed step is not completion of the entire scenario.
The portal shows the reported step and timestamp, not an inferred live process state.
Use `pending` for unfinished work not currently being performed, with `--next-action` naming the action and owner.
It does not mean a worker is running or that the user must grant another routine continuation.
Reference stage reports reject `handed_off`: actual editor dispatch is recorded separately by the portal.
After a status question, answer briefly and continue independent authorized work unless the user asked to stop,
a genuine blocker prevents it, or a permission or approval boundary requires a response.
The portal may show a linked chat's last observed hook signal separately; a stop request is not proof of
current inactivity, and missing or old signals do not establish live activity. Check the existing chat before
an explicit recovery request; polling never sends or retries a message.
For blocked or failed work, state the affected operation and observed failure in the summary, then use
`--next-action` to identify the next action and its owner and `--independent-work` to describe what can continue
or why it cannot. These fields are display-only and do not supply authorization or proof of completion.

For normal reference work, keep a small scenario-scoped list of meaningful remaining work using
`scripts\scenario_work.py`; it supplements, not replaces, stage reports and verified evidence.
Record independent threads and actual dependencies before lengthy work, update them as work progresses,
and reconcile them against the latest user request and evidence when a conversation resumes.
Do not list composition plans before suitability approval; drafts only, as the parallel build describes. Scoping-only, pause, recovery and all approval
boundaries still apply. Use no secrets or private transcript text in reports. For example:

```powershell
python scripts\scenario_work.py <projectSlug> put app-wiring --stage application --state pending `
  --scope local --summary "Assess application wiring"
python scripts\scenario_work.py <projectSlug> put app-wiring --stage application --state completed `
  --scope local --summary "Assess application wiring" --evidence "Reviewed source and configuration"
python scripts\scenario_work.py <projectSlug> list
```

States are `pending`, `in_progress`, `blocked`, `completed` and `cancelled`; scopes are `local`, `azure-read`,
`azure-write` and `user-decision`. Supply existing prerequisite IDs with repeated `--depends-on`, completion
evidence with `--evidence`, and an action and owner with `--next-action` for a blocker. Updating an item replaces
its fields, so repeat any dependencies and relevant details. Mark superseded work cancelled and reconcile its
dependents; a cancelled prerequisite is not complete. Completed prerequisites are reported claims: verify their
evidence before relying on them, and reopen outdated work. Keep the list coarse (at most 50 items) and avoid
concurrent writers. A report, scope label or dependency calculation does not establish authorization, prove
completion, start work or override a newer instruction. If tracking is unreadable, report and repair it; do not
silently assume no work remains. The portal displays these reports separately from milestones.
After each meaningful subtask, persist its actual evidence and update its work item. Verify the next
dependency-ready task against the latest request and authority, then continue it in this same conversation.
Do not end a build request merely because one foundation, test run or status report succeeded.
If the latest request is instead a question, bounded maintenance task or pause, respect that scope;
an older queue is not a new request. Finish only the requested work or report the genuine boundary and owner.
The portal summarizes reported completions, remaining items, local candidates and unresolved dependencies.
Reopened prerequisites invalidate reported descendant completion; totals are advisory, not live execution proof.

For a confirmed normal end-of-turn, the scenario stop hook requests at most one continuation check when a reference
stage may be unfinished, including pending work or a reported partial-stage handoff.
Interrupted or ambiguous stops do not force continuation.
It asks the agent to honor an explicit stop, scoping and permission boundaries; continue only independent work
already authorized, or explain the genuine blocker and next action. Hook availability and model compliance are not
guaranteed, and a stop request is not proof that the chat or background processes have stopped. When present,
the check includes up to three reported dependency-ready work items as untrusted, potentially stale candidates;
it does not infer that the work is authorized or bypass a waiting decision. A second stop is not blocked.
On a new prompt during an unfinished reference stage, the hook can also supply these candidates as advisory context,
prioritizing local work. The latest user instruction and all approval boundaries still control.
Validated package receipts establish package completion; a handoff alone never means an agent started.
Before starting dependent work, verify its actual prerequisites and reconcile their stage reports.
Architecture follows requirements; diagrams, Bicep and application follow architecture.
Conductor-owned Creation review (`local-validation`) follows integrated Bicep/application;
deployment follows Creation review; live-validation follows deployment and diagrams.
Independent Bicep and application work may proceed in parallel with disjoint files once architecture is complete.
Hack package validation follows challenge, starter and coach work; suitability review and earlier architecture
decisions have distinct meanings and are not inferred from milestone order. Continue other authorized work
that does not depend on a blocker.

Without asking the user, reconcile earlier reports when work advances or the status helper flags them.
Inspect actual evidence, including the application assessment and actual build/live outcomes; deployment does not
clear a genuine application or validation blocker. Report an already-started operation truthfully and do not
start further dependent work until the discrepancy is resolved. Never stop or alter an in-flight Azure operation
merely to make the portal consistent. For verified completions,
use `--completed-stage "bicep=<verified result>"` on the current report or `--preserve-current` on a
separate report. Never infer completion from a later stage or artifacts alone.
Close an earlier review report only after checking the actual response; it is not suitability approval.
Once a user responds to a deployment scope review, update its waiting report promptly, preserving
any newer active stage. A suitability review is completed only after its fingerprinted approval is recorded.
For missing read-only readiness authority, use `--decision readiness-authorization` and describe the exact
targets, checks and exclusions in the deployment review. Report readiness preparation, checks, blockers and
authorization under `deployment`, not `architecture` or `review`; preserve previously verified design reports.
Keep proposed resources, targets, local build outcomes and current readiness findings in `deployment-review.md`;
reconcile any findings previously recorded in the deployment summary without changing historical evidence.
After reporting verified Bicep, application and local-validation completion and all required pre-deployment checks
passed, use `--decision deployment-ready-authorization` when requesting genuinely missing deployment approval.
Neither marker grants authority or independently proves readiness. Failed or unknown independent
pre-deployment checks block that ready report; explain the specific blocker and next action instead.
Producer-dependent checks and documented post-deployment observations use the exceptions above, not a circular gate.
Generated IDs/endpoints, image publication and log ingestion are producer-dependent checks, not readiness gates
before their producer exists. Disclose their ordering and cost in the existing deployment review.
Include the authorized cloud build or reviewed unchanged image reuse; do not claim unrun build/live checks passed
or require scenario tests before rollout. Independent pre-deployment checks retain their normal boundary.
If an existing group-scoped what-if requires resource-group creation, request any missing, narrowly scoped
write authority separately in chat; do not create it under read-only consent. Do not revoke existing matching authority or
mislabel inherently post-deployment checks as passed. Record deployment attempts, failures and actual results in
`06-deployment-summary.md`; report deployment complete only after success, then proceed to live validation.

The retired CLI runner has been removed. Its saved state and diagnostics remain historical,
not current instructions or a reason to reproduce background-worker errors.
Before continuing an old scenario, ensure no legacy worker still owns it; never edit concurrently.

### Service-aware prerequisites

Reuse the user's configured CLI identity, azd identity when applicable, and existing prerequisite observations in VS Code.
Do not ask each scenario to configure credentials or repeat the whole machine audit.
Resolve tenant/subscription/account from `az account show` and, for azd, verify `azd auth login --check-status`,
using `scripts/azure_context.py` helpers. Do not request manual IDs available from the authenticated CLIs.
Treat a successful System identity report as the user's selected target. If the current CLI context and the
authorized scenario target still match it, proceed without asking for subscription confirmation again.
Ask only for missing authentication, conflicting intended targets or an actual sign-in mismatch.
The System panel's sign-in metadata is an observation, not permission for cloud resource queries or writes.
Recheck affected tools after actual failure, changed environment or newly required capabilities.
Keep RBAC, region/quota, what-if and runtime checks in the agent's technical flow, not portal checkpoints.

Use the shared profiles in `scripts\prerequisite_profiles.py` and the checker, not per-scenario guessed install lists.
The scenario agent owns prerequisite checks through the existing skills. Check the tools needed for the
current work, reuse unchanged results, and stop before an affected step if its dependency is unavailable.
The optional portal System audit prepares shared tools before scenarios; it is not a stage scheduler,
deployment-readiness gate or second scenario approval pipeline. Reuse matching saved results without a timed renewal.
When a service-aware audit is needed, run:

```powershell
python scripts\check_prerequisites.py --services foundry --stage requirements --json
```

Include the scenario's selected service IDs and confirmed build mode when needed.
These are standalone diagnostics, not worker leases or timed execution gates; the System page records its own report.

The standalone checker selects the same FBC Builder Python environment and child PATH as System, even when
the invoking `python` is a different interpreter. Inspect `pythonExecutable`, the `venv` and selected tool results
before reporting a missing dependency. Checkov is optional maintenance tooling, not a Creation review gate.
A global interpreter's missing
package or inactive virtual environment alone does not mean the selected environment is absent. If the selected
environment fails to start or its CLI fails, report that actual failure; never infer readiness from package
metadata or a previous System result. For explicitly selected Checkov maintenance, use the environment's own
Scripts/bin directory on the command's PATH and verify the resolved CLI, not an unrelated global executable.
Re-run affected checks after changes, then report and validate the actual scenario work in the existing chat.

The checker allows requirements/design while later gates fail. Do not require a browser launch or a temporary
.NET build before writing a story. After architecture completion, update manifest services and check
new dependencies before using them. Use the Creation review and authorized build/live path above, not local
scenario test gates. Dashboard reports do not require a separate timed machine-audit receipt.
Report all failed checks and affected stages together in chat; block only before an affected operation.
Offer the user an explicit choice of their approved manual setup or the Windows opt-in installer; do not
install shared tools yourself or treat diagnostic consent as installation consent. Point to System's
**Set up missing prerequisites on Windows** action and the prerequisite guide. Explain the selected installer
profile, package/source agreements, separate Docker licensing and manual/reboot steps before the user chooses.
Continue independent scenario analysis and preparation while setup is pending, without bypassing a required check.
Before installation the user finishes in-flight portal requests and stops active work using the shared tools
or workspace, including legacy workers, then stops the verified portal. The installer enforces its own idle
checks; never kill an unverified process or clear a writer lease to proceed. The user runs setup outside the
portal and restarts it afterward, even on an unmet check, so the existing chat and status can be used again.
Review the actual setup outcome, recheck affected dependencies in the new environment, and run the affected
operation's real validation before claiming it passed. A prior System report or installer exit is not proof.
Installation, diagnostic consent and restarting the portal grant no Azure or scenario approval.
Docker is needed for confirmed Docker-based local image builds, not Bicep/Dockerfile authoring or an explicitly
designed .NET SDK image build. For Docker-based builds, check the running Linux engine, not just executable discovery.
Use `--build-mode sdk` only for a confirmed .NET SDK container-archive design, and verify the actual build and
publishing path separately. It does not change the portal's fixed System profile.
Use `--build-mode remote` only for an explicitly chosen remote-build design, never as a failure/permission fallback.
System now uses the minimum `builder` profile, not all optional tools.
Use `--profile deployment` for a deployment host, and select `authoring`, `validation`, `diagrams`, `m365`,
`publication` or explicit `full` diagnostics for the environment performing that work.
Record the [portable dependency/deployment contract](
../../../PREREQUISITES.md#portable-per-scenario-deployment-contract)
in existing architecture/deployment documents. The authorized cloud build avoids local SDK/Docker/Node gates;
retain source/policy review and deployed acceptance. It does not relocate initialization or hooks automatically.
Use `--local-functions` only for a planned local Functions host; do not require emulators or optional tools by default.
Verify new design-specific packages with real restore/build. Unknown dependencies require explicit additional checks.
No preflight grants Azure/host permission, starts engines, installs software or replaces deployment acceptance.
See [the prerequisite guide](../../../PREREQUISITES.md) for the service/stage matrix and System checklist.

Status refresh is read-only. Agents own execution, evidence and decisions in VS Code.
Continue between technical steps in the same context; reporting status is not a handoff or gate.
Never infer successful deployment or validation from existing files or a successful handoff.

For local-only work, account and budget are deferred deployment concerns.
Use the policy's models and a region not blocked for the design; label unrun live checks.
Complete local implementation and authorized preparation,
then obtain one concise Azure deployment scope approval in chat.
This checkpoint is not deployed-scenario suitability approval. Reuse answered choices and
continue backend implementation without unnecessary handoffs. Required service substitution,
material security exceptions or unresolved business requirements need explicit structured decisions.
Architecture completion is not consent; the reviewed Azure deployment scope requires actual user approval.
Present one coherent end-to-end deployment scope, including necessary directory installation and cost.
Use azd lifecycle hooks for dependency ordering; do not turn foundation, image publication,
agent initialization and app rollout into separate routine user approvals.
Further consent is needed only for permissions or material scope/cost changes outside the approved design,
not each command or an in-scope corrective retry. Technical bugs are agent-owned work, not user decisions.
Do not label generated configuration conflicts or correctable script errors as workstation setup.
An existing explicitly restricted approval is not broadened by this rule; consolidate any remaining scope honestly.

### Subscription regional readiness

Hacks are delivered worldwide, so any Azure region is allowed unless a resource, model or feature the hack uses
is not available there. Those regions are listed in `infra\blocked-regions.json`, built from
[region-map.json](assets/region-map.json) by `python scripts\regions.py`.

- Before the test deployment, ask the user which region to use (no default, no shortlist). Check it with
  `python scripts\regions.py check --region <name> --template <compiled-reference.json>`. If it is blocked, show the
  blocked list and ask again. Include the region in the deployment scope review and set azd `AZURE_LOCATION`.
- Every hacker and coach template takes a `region` input and refuses blocked regions; `Deploy.ps1` asks for
  `-Region`. After adding resources, rebuild the list:
  `python scripts\regions.py blocked --template <compiled.json> --write infra\blocked-regions.json`.
- Refresh availability with `python scripts\regions.py scan` (shows changes; `--write` applies).

The FBC workbook is what sets up the lab tenant and subscription. Treat every resource, SKU and model in the
allowed-resource policy as available: do not build a subscription availability or quota matrix, and do not block
design, deployment review or packaging waiting for one. Record the chosen region and this assumption in
`00-region-availability.json`. Keep the target/identity check, what-if and deployment consent.

If a deployment returns a real capacity, quota, policy or permission error, report that exact error as a blocker
with its owner and required action. Do not switch region, SKU or design, submit quota requests or change shared
defaults to work around it. Report missing or stale evidence as unverified, denied queries as permission failures.

### Private-workload management access

Private Blob containers and authenticated data access are not private-network isolation.
Use disabled anonymous Blob access, TLS, managed identity and scoped RBAC for the policy-permitted data path.
Key Vault is for genuine secrets, not a required intermediary for Blob access.
Do not infer a private endpoint, management network or local emulator from a general data-privacy requirement.

Check explicit private-only requirements against the current resource policy during intake.
Do not add management VMs, Bastion, VPNs or other unlisted infrastructure.
If the delivery needs a forbidden dependency, report the sourced policy conflict before implementation.
Deployment consent cannot make that design permitted; do not weaken the requirement to obtain a pass.
The [separate author-validation networking capability](
references/allowed-azure-resources.md#separately-approved-author-validation-networking)
is author-only, separately scoped and never a learner/coach delivery workaround or default prerequisite.

For any permitted design, document the actual human administration and automation paths, identities,
publishing/initialization ordering and Azure acceptance in the existing architecture and deployment review.
Do not assume a remote runner moves local azd hooks or gives the operator browser/CLI access.
Network reachability does not grant data permissions; preserve separate user and workload identities.
Verify needed connectivity and authenticated operations from the actual execution host after authorized deployment.
An expected unauthorized denial does not prove the allowed path works or excuse a backend agent-call 403.
Record exact results and limitations.
Missing required access blocks the affected acceptance, not independent local work.

Do not reproduce Azure networking, Blob/Key Vault infrastructure or cloud privacy checks locally.
Creation review inspects data/authentication wiring without requiring local scenario tests.
Mark cloud checks deferred, not passed, until executed in the approved Azure environment.

### Setup architecture versus hack architecture

The setup/operator architecture is the complete reference and coach operating environment, including the
human administration path, automation, private DNS, resource/data permissions and recovery tools.
Document it separately from the hack/learner architecture; a working operator path must not depend on learners
finishing a challenge. This distinction does not authorize hack planning before scenario approval; only drafts are allowed.

After approval, composition maps each management component to preprovided, learner-built or coach-only in the
private reference-to-starter resource matrix. Do not copy the full setup architecture into the participant starter.
Retain an independent coach administration path; never give learners coach administrator access as a fallback.

Private administration access may be a learner challenge only when its actual resources are policy-permitted
and it serves the approved agent-building outcome. Never add forbidden infrastructure to create an exercise.
Specify observable outcomes rather than prescribing extra infrastructure: authorized private
browser/CLI access works, scoped data operations succeed and outside-network access remains denied.
Schedule the access checkpoint before the first private operation that depends on it, within the learning budget,
with a tested, isolated fallback that preserves the last working agent checkpoint.
Preprovide only indispensable bootstrap access and permissions; do not make the learner deployer depend on an
access path it must first create. Keep complete topology and recovery instructions in private coach materials.

### Learner and coach provisioning inventory

For every new scenario or adaptation, list the intended learner and coach starting environments in
`01-requirements.md` and reconcile them with `02-architecture-assessment.md` before reference implementation.
Confirm what is created for each audience in the existing deployment scope review; reuse already confirmed
decisions rather than adding a second approval gate. Mark proposals, confirmations and unresolved dependencies clearly.
This is scenario readiness design, not a challenge plan or permission to create packages before suitability approval (drafts only).

The inventory must cover resources, Foundry configuration, identity/access, supporting applications and test tools,
synthetic datasets, loaders and initialization. For each component record:

- Purpose, dependencies and the separate learner and coach provisioned starting states.
- Ownership: preprovided, learner-built or coach-only; state explicit exclusions rather than omitting a component.
- Who creates/installs it, when it must be ready, and the relevant policy ownership/resource limits.
- For learner-built work, the explicit task, usable instructions, time allowance, checkpoint and fallback.
- The verification proving the provided component works and the learner can reach/use the required app or data.

Minimum means sufficient for the assigned work, not an empty environment with missing dependencies.
Default to preproviding required support applications, test-data generators, loaders and fixtures unless building them
is an explicit learner task with usable instructions and time allocated.
If an app is needed to exercise or test data and no learner build task is specified, the builder must supply a working
app, synthetic test data and setup in the learner package. Do not silently leave that work to learners.
Keep working support behavior separate from the agent capabilities learners are explicitly tasked to implement.
Do not copy every reference service by default or include completed agent exercises or coach answers.

Resource policy and its deployment ownership still control: the starter provides the Foundry account and learners
create projects, unless the scenario's `learnerStarts` also provides the project and a bare agent (the default;
[what a learner starts with](#what-a-learner-starts-with)). Other components follow the policy and confirmed inventory; a blanket omission of all Foundry resources
is not valid. Missing instructions for policy-mandated learner work block content readiness, not permission to change
ownership. An unlisted app host, SKU or security dependency is a blocker, not an automatic policy exception.

After suitability approval, carry the confirmed inventory into `08-hack-package-contract.md`, `nextsteps.MD`,
learner/reference ARM selection, payloads, setup scripts and audience-specific guides.
Both guides must say what is already provided, what learners build and how to verify their starting checkpoint.
Before package completion, inspect provided app/data wiring and the intended incomplete agent state statically.
During separately authorized rollout, install and verify those same dependencies for coach and every learner environment.
Inventory confirmation authorizes neither cloud operations nor event deployment.

### Sample application accounts and Azure resource access

Sample application sign-in uses **local app accounts**, not participants' Microsoft/Entra identities.
Participants and coaches must not need directory roles, app registrations or consent-administrator access.
Never use Entra ID authentication for a sample app if admin consent is required; switching OAuth flows
or adding basic OpenID scopes does not remove tenant consent or assignment restrictions.
Do not weaken tenant policy, remove required authentication or add an anonymous/role-selector bypass.
An explicitly requested enterprise identity integration is a separate reviewed requirement, not the sample default.
If that integration needs admin consent, stop the affected integration and retain local app sign-in.

- Generate unique per-deployment passwords of eight characters for demo app sign-in, using a cryptographically
  secure random source and readable letters/digits. Use separate participant and coach accounts with
  server-assigned roles. These illustrate security over synthetic data, not production identity management.
  Store only salted password hashes in the configured durable backend. Use secure HttpOnly session cookies,
  CSRF protection, bounded sessions, login throttling/lockout and persistent session-key protection.
  No public registration, shared hard-coded passwords or client-selected privileged roles.
- Document login URL, usernames, role boundaries and credential delivery in both participant and coach guides.
  Write actual generated credentials only into private, gitignored deployment-specific guide/access files
  with restrictive local access. Include readable `.private/participant-access.md` and `.private/coach-access.md`
  instructions with the actual username/password and the application URL.
  `.private/participant-access.json` and `.private/coach-access.json` may support automation.
  Supply the appropriate access instructions directly to the intended users, not only a technical log/file reference.
  The participant file contains only participant credentials; coach credentials stay coach-only.
  Public/GitHub-ready guides contain placeholders and private-file retrieval instructions, never live passwords.
  They must still always keep the app sign-in in the lab instructions: learners and coaches need it in the deployed
  lab, because the public repository's URL is never given to them. Every learner and coach instruction set includes
  an explicit sign-in step with the application address, the username and exactly where the deployment shows that
  deployment's address and generated password (its private access file or the initialization output). Never replace
  it with "ask your facilitator" or omit it.
  Exclude these files from catalogs, web publishing, source archives and public learner exports.
  Do not copy reference credentials to a new coach/team deployment; generate destination-specific credentials.
  Before suitability approval, produce private reference access notes and drafts only, not hack plans or packages.
- Azure resource-to-resource authentication always uses managed identities and least-privilege RBAC.
  Local app passwords are not Azure credentials. Never substitute service keys, connection-string secrets
  or shared service-principal secrets for the workload managed identity.
- Resolve the signed-in deploying admin user's object ID from the existing CLI context. Include the necessary
  scenario-scoped control-plane and data-plane RBAC assignments for that user in IaC/installation and what-if
  review, alongside separate workload managed-identity assignments. Subscription ownership alone does not
  imply data-plane access. Grant only roles needed to initialize, inspect and validate the complete scenario,
  including grounding ingestion and queue/tool operations required by acceptance; avoid broad tenant roles.
  Execute assignments only within authorized scope. Missing role-assignment rights are an explicit blocker,
  not permission to elevate or silently omit validation.
- After deployment, prove login/logout, failed login/lockout, anonymous and wrong-role denial, and the real app-to-Azure
  managed-identity path. Deployer probes complement, but never replace, runtime managed-identity acceptance.

### Deployment-user full scenario access

**Hard requirement:** The deployment user must be able to administer every scenario Azure resource and
fully access and manage its data components. A successful deployment or working application is not sufficient.
This applies to new scenarios and repairs of existing scenarios; never leave required access as a manual
post-deployment task for the user.

- During architecture, inventory every resource and data component in a deployment-user access matrix:
  resource/scope, deploying user's tenant/object ID, control-plane administrative operations and roles,
  data-plane read/write/manage operations and roles or service-native grants, and the verification operation.
  Resolve the signed-in user from the confirmed CLI context; do not confuse the user with a workload identity
  or automation service principal. If automation deploys, identify the intended human administrator separately;
  obtain that identity only when it cannot be resolved from existing confirmed inputs.
- Cover resource administration and the complete scenario data lifecycle, not just read access or the
  operations exercised by the app. Subscription ownership alone does not grant service data-plane access.
  Select the least-privilege role combination that covers full scenario administration at resource or
  scenario-resource-group scope; never grant subscription-wide or tenant-wide privileges as a shortcut.
  Reuse verified effective inherited assignments instead of creating duplicates.
- For IoT Hub, include device registry and twin visibility and management. **IoT Hub Data Reader** permits
  inspection but is not sufficient for full data administration; use **IoT Hub Data Contributor** when full
  IoT Hub data-plane operations are required. Verify current service role definitions rather than assuming
  a resource Owner/Contributor assignment grants data access. Apply the equivalent service-specific checks
  to storage, databases, messaging, search, Foundry and every other selected data service.
  See [IoT Hub Microsoft Entra authorization](https://learn.microsoft.com/azure/iot-hub/authenticate-authorize-azure-ad)
  (role semantics checked 2026-10-26).
- Implement missing assignments/grants idempotently in IaC or installation automation. Include RBAC in
  what-if and document any service-native grants outside ARM what-if in the same deployment review.
  Preserve separate least-privilege workload identities; do not give workloads the user's administrative roles.
  Execute grants only within authorized scope. Missing assignment authority, policy restrictions or an
  unreachable private data endpoint are explicit blockers, not permission to bypass security or omit access.
- Before reporting the reference complete or presenting it for suitability approval, prove the matrix using
  the deployment user's Microsoft Entra credentials from the documented management path, not shared keys,
  local app credentials or the workload identity. Verify effective administration permissions plus real
  data-plane list/read and safe create/update/delete probes where supported, using disposable test data.
  For IoT Hub, prove device listing and a disposable device/twin management operation. Preserve business data.
  Record principal, scope, operations, exact results and any cleanup in the deployment summary.
  Allow bounded RBAC propagation retries; any denied, unverified or incomplete access blocks completion.

> [!NOTE]
> For ACR image artifacts, the [resource policy](references/allowed-azure-resources.md) permits `AcrPull` for apps
> and `AcrPush` for builders/CI, but not `AcrDelete`. Do not require an image-delete probe or block an otherwise
> compliant deployment because the deployment user cannot delete registry images. Verify the user's allowed
> registry administration and `AcrPush` publishing path, and verify workload `AcrPull` separately. Do not add
> roles or bypass Azure authorization denials.

### Scenario-owned application identity setup

This section applies only to explicitly required non-default identity integrations, not sample-app login.
Apply [sample application accounts and Azure resource access](#sample-application-accounts-and-azure-resource-access)
first. Do not generate Entra registrations or consent dependencies merely to authenticate a sample app.

Treat Microsoft Entra application registrations, service principals, exposed API scopes, app roles,
redirect URIs and assignment requirements as technical deployment dependencies, not recurring business questions.
Resolve them during architecture and carry one identity installation plan through IaC, app configuration and deployment.

- Use managed identities for Azure backend communication. Add interactive-user SPA/API registrations only
  for the explicitly reviewed non-default integration, never as a local sample-account replacement.
- For a standalone scenario requiring registrations, default to new dedicated scenario-owned registrations
  when no existing IDs were supplied and no requirement mandates reuse. Record this implementation choice;
  do not ask "existing or new?" merely because IDs do not exist yet. Preserve an already answered choice.
- Generate idempotent scenario-local identity setup and validation automation with the reference assets.
  Persist tenant, stable scenario ownership markers, actual application/client and object IDs, scopes/roles,
  redirects, assignment policy and outputs consumed by the deployment process. Names alone are not proof of ownership.
  Reuse only verified owned objects; do not adopt unrelated registrations or create duplicates on retries.
- **Deployment outputs are not user inputs.** Client IDs, service-principal object IDs, generated scope/role IDs,
  endpoint URLs and installation receipts for solution-created components belong to the deployment.
  Do not request them in a business decision, portal message or manual receipt questionnaire.
  A new registration having no ID before creation is expected, not evidence of a missing user prerequisite.
  Use existing IDs as inputs only when the user requires integration with externally managed components.
- Avoid a circular preparation gate: identity objects do not need to exist just to document their planned changes,
  estimate cost or inspect the independent ARM changes within authorized read-only scope.
  Identify which parameters are generated outputs and which checks genuinely depend on installed identities.
  Where exact ARM what-if needs a generated ID, report that dependent check as pending until authorized identity
  setup produces it; run independent checks now. Never invent an ID to claim an exact what-if passed,
  require the user to manufacture one, or create directory objects during read-only preparation.
  Present the planned directory changes and independent what-if with this limitation in the consolidated review.
- Distinguish Azure resource authorization from Microsoft Graph/directory operations. Read-only preparation
  and ARM what-if do not authorize directory writes or cover their changes. Include required directory writes,
  any admin consent, target tenant and exact permissions in one consolidated authorization/installation plan
  before the dependent operation. Reuse recorded authorization when it actually covers these operations.
  Do not split it into source-choice, installer-choice and client-ID questionnaires.
- Do not assume a tenant administrator is required merely to register an application. Member-user registration
  may be permitted by tenant policy; creation, API permission consent, role assignment and assignment policy
  have distinct requirements. Verify the current identity's applicable capabilities within authorized scope.
  Never elevate roles, weaken tenant policy or grant broad Graph/admin consent to avoid a blocker.
- Execute approved setup through the current authorized identity and azd lifecycle wiring when supported.
  Capture real outputs automatically; do not ask the user to copy client IDs that the tooling can retrieve.
  Keep independent source/configuration review moving while live IDs are unresolved;
  never invent production IDs or present placeholder-dependent what-if/runtime checks as passed.
- If actual policy/permission evidence or a known tenant restriction prevents required setup, report one
  precise technical prerequisite with the failed operation, least-privilege remediation, prepared script
  and read-only verification. Request administrator assistance only for the operations that need it.
  Missing directory authorization is a scope checkpoint, not proof that administrator installation is required.
  Once the user explicitly chooses an administrator-managed route, honor it and consume verified outputs;
  do not silently switch to worker-managed installation or ask the same route question again.
  Administrator involvement, when genuinely necessary, should run the prepared installation automation;
  its structured non-secret output is consumed and verified by the deployment, not transcribed into a business answer.
  An earlier "arrange administrator installation" answer does not prove creation succeeded or confer write permission.
  If no installation occurred, show the unresolved technical dependency once; do not turn it into a succession
  of "which IDs were installed?" questions. A user correction that deployment must own setup changes the intended
  installation route, not the tenant's permissions or the required authorization scope.

Keep these dependencies visible in deployment status. Do not claim the scenario is deployed or authenticated
until the real configuration, sign-in/token validation and expected denial cases pass.
See [Microsoft Entra default permissions](https://learn.microsoft.com/en-us/entra/fundamentals/users-default-permissions).

In noninteractive jobs, missing business decisions, authentication or target authorization mean
persist progress, report **decision required** with the exact next action, and
stop. Do not guess consent because an interactive question tool is unavailable.
This customization work itself authorizes no Azure operations.
For technical prerequisite/host-permission failures, use the separate blocked protocol above.

Industry intake comes from repository `microsoft_industry_verticals.csv`.
Skillable currently supports eight slugs in its own authoring catalog:
`financial-services`, `healthcare`, `manufacturing`, `retail`, `energy-oil-gas`
`government-public-sector`, `hospitality-travel` and `media-communications`.
Do not silently map unsupported intake industries.
Before composition, block on an unsupported selection and request an explicit
decision to extend authoring support or revise/reapprove the scenario.

## Business-unit scope

`businessUnits` is optional descriptive metadata, not a prerequisite for import,
design, reuse or composition. A missing field, `null` or an empty array means
units are unspecified; do not silently substitute Generic or ask for a selection
unless a real business requirement needs clarification. Derive the workflow,
personas and data from the supplied requirements and synthetic inputs.

Preserve supplied business-unit labels as descriptive context, including labels not
in the historical catalog. Existing structured metadata uses these stable IDs;
never rename them in saved scenarios:

| ID | Display name |
| --- | --- |
| `generic` | Generic |
| `executives` | Executives |
| `it` | IT |
| `operations` | Operations |
| `communications` | Communications |
| `executive-assistant` | Executive assistant |
| `legal` | Legal |
| `hr` | HR |
| `business-manager` | Business manager |
| `finance` | Finance |
| `sales` | Sales |
| `marketing` | Marketing |

Generic is exclusive: `["generic"]` means a typical workflow for the selected
industry with no unit targeting. Never combine it with specific units or interpret
it as every unit. Never infer a specific unit from a missing value.
Multiple specific units form one coherent
cross-unit scenario with explicit handoffs, not unrelated demos.

Record supplied labels or IDs and relevant business context in requirements, personas, scenario
narrative, data ownership and access boundaries. Carry the actual scope into app
pages/actions, seed data, agent grounding/tools, evaluation prompts, demo acceptance
and, after approval, learner challenges and private coach notes. Do not invent units
when none were supplied. Business-unit choices are not Azure deployment or authorization scopes.

## Agentic business workflow

Use the requirements skill's
[18-pattern guide](../az-scenario-requirements/references/agentic-patterns.md)
to choose a useful industry/unit workflow before selecting supporting infrastructure.
Record the simplest primary pattern, justified overlays, simpler alternative, runtime contract and measurable evidence
in requirements and architecture. Patterns concern deployed Foundry behavior, not additional Copilot contexts.
Carry the choice through app/data, runtime coordination checks, demonstration and only then approved hack composition.
Catalog reuse requires a fresh fit assessment. Existing scenarios and approval records are not automatically changed.

## Reusable scenario catalog

The portal catalog reads `generated-scenarios\*\scenario-manifest.json`.
Discovery is read-only: it must not refresh manifests, mutate source scenarios or
infer consent. A selected source is guidance, not approval or permission to deploy.

Each manifest uses this schema:

| Field | Contract |
| --- | --- |
| `schemaVersion` | Integer `1` |
| `id` | Scenario slug matching its folder |
| `title`, `summary` | Curated business title and concise outcome summary |
| `industry` | Exact intake catalog value; `null` for unclassified inferred metadata |
| `businessUnits` | Optional: `null` or array of distinct nonempty labels; empty means unspecified, Generic is exclusive |
| `services`, `domains` | Arrays of curated service and domain metadata |
| `artifacts` | Relative paths to reference documents, infrastructure and application only |
| `source` | `null` for an original; otherwise `{scenarioId, manifestDigest}` |
| `metadataStatus` | `needs-review` for inferred metadata; `curated` after review |

Initially inferred metadata
must be visibly marked `needs-review`, never presented as curated or validated.
Exclude packages, deployment/runtime state, credentials, secrets, environment files,
approval records and authorization scopes from catalog artifacts. Paths must resolve
inside the reference workspace; never include absolute paths or traversal.
`manifestDigest` identifies the selected source manifest, not a runtime-success receipt.

The conductor maintains the target manifest explicitly at local preparation checkpoints
and after reference changes, serializing shared writes and preserving source/fingerprint checks:

```powershell
python scripts\scenario_catalog.py refresh generated-scenarios\<slug>
python scripts\scenario_catalog.py refresh generated-scenarios\<slug> --metadata reviewed-metadata.json
```

Write the reviewed metadata fields into `reviewed-metadata.json`, including business scope
and `metadataStatus: "curated"`. Source provenance is maintained from the normalized adaptation request.
The initial refresh can infer a
`needs-review` entry; the conductor must review and complete it with `--metadata`,
then verify the saved manifest. Do not hand-edit catalog state or make discovery a writer.
The portable repository index is `scenarios/catalog.json`; rebuild it through the same helper.
Remote-only index entries remain unavailable until their reference folders and manifests are local.

### Automatic cross-industry discovery

Manifest v1 remains unchanged. Evidence-backed retrieval profiles live separately under
`scenarios/reuse-profiles/<slug>.json`; `scenarios/reuse-profiles.json` is their rebuildable portable index.
They are deliberately outside reference workspaces: metadata enrichment must not change approved-reference
fingerprints or mutate source applications. Browsing never enriches, curates or writes either catalog.

Use `python scripts\scenario_match.py enrich <slug>` explicitly at local preparation/technical-change checkpoints,
or omit the slug for all available references. The bounded extractor excludes environment/configuration,
deployment/runtime evidence and suspected credentials. Oversized text omissions are reported.
Failed references are reported and not silently marked enriched. Extracted features remain `needs-review`,
separating design/code mentions from unknown implemented patterns. Evidence carries relative paths, lines and hashes.
Use `scenario_match.py review <slug> --input <review-json>` for explicit curation, and `index` to rebuild the index.
A review supplies `profileDigest` (canonical `scenario_catalog.digest` of the current profile), `keptFeatures`,
`implementedPatterns` and a portable `architectureSummary`; implemented patterns need inspected code references.
No profile is a runtime-success or authorization receipt.

The portal compares meaningful prompt drafts locally after a pause/blur, without dispatching AI or execution.
Show useful workflow/architecture matches, differences, availability, freshness and review status; never force
three results or claim a reusable percentage. Industry and common Foundry services cannot dominate matching.
Source selection is always explicit. Suggested-source selection preserves all target intake fields, unlike the
unchanged manual Start from existing prefill. Existing Refine with AI performs deeper fit analysis in the same context.
After refinement, an explicit source decision stays separate from immutable intake and requires assessment plus
a freshly confirmed revised brief. No source state, approval, runtime result or deployment authority carries over.

For **start from existing scenario**, the requirements specialist loads
[az-scenario-adapt](../az-scenario-adapt/SKILL.md) in its bounded task.
The portal's legacy scoping flow retains source review/brief confirmation.
For complete imported input, assess the explicitly selected source without a routine new brief gate.
Prepare the input-only target using the fingerprint-bound
allowlisted source artifacts, then reconcile the copied files against the revised brief.
Preserve fitting architecture and code; adapt the business application to the imported synthetic data, personas, grounding
and tests for the target industry and supplied business scope. A rename of source branding is not an adaptation.
The source remains read-only. Validate explicit keep/change/remove decisions against baseline hashes;
do not rebuild every artifact or start a separate orchestration flow.
Refresh current technical evidence, complete a fresh target design and obtain deployment scope approval, validation
and suitability approval. Never inherit deployment state, secrets, authorization
scopes, approvals, packages or runtime success. Source region/quota/runtime evidence
is not target deployment proof. Do not modify the source or start composition before target suitability approval.

## Phase A: scenario implementation and review

Create these artifacts at `generated-scenarios/{project}/`, using existing
templates where available:

- `00-region-availability.json`: dated subscription, feature, model and region evidence.
- `01-requirements.md`: scenario story, business outcome, personas, scope,
  fictitious company provenance, learner/coach provisioning inventory, acceptance prompts and expected evidence.
- `scenario-manifest.json`: curated catalog metadata, optional business units and
  source provenance; it is not runtime validation or approval evidence.
- `02-architecture-assessment.md`: complete reference architecture, SKUs,
  Foundry setup choice, identity/data paths, cost and trade-offs.
- For deployable references: `infra/`, `azure.yaml`, `src/`, runtime data and installation scripts.
- `03-architect-diagram.png` and `04-runtime-diagram.png`.
- `06-deployment-summary.md`: commands, targets, real results and limitations.
- `demoguide/demoguide.md`: a usable walkthrough of the deployed story,
  with live app evidence and a documented screenshot fallback if needed.

### Reference deployment method

Deploy, retry and reconcile FBC reference and event infrastructure from Bicep through `azd up` or `azd provision`.
Do not invoke direct template-deployment writes such as `az deployment group create`,
`az deployment sub create`, PowerShell deployment cmdlets or equivalent REST/SDK calls, including from hooks.
Do not substitute direct resource writes for Bicep-managed resources to bypass an azd or provider failure.
Approved non-template operations such as image publication, directory setup and runtime initialization remain
separate where the design requires them; use the approved lifecycle and scope.

Bicep compiles to ARM for Azure Resource Manager. Compiled JSON is valid for local policy checks and authorized
read-only validation or what-if, but is not a separate reference deployment route.
Skillable's portable ARM delivery templates are a separate export, not an input for FBC's actual deployments,
including reference tests, package acceptance or event rollout. Do not execute the export's deployment wrapper
for those deployments. Local export validation and authorized read-only what-if remain separate from deployment.
Preserve historical evidence and deployed resources. If an existing reference has only ARM, do not fabricate
azd wiring or deploy it directly: prepare and validate a Bicep/azd migration, review material scope changes
and obtain any missing authorization before deployment. An unresolved migration blocks that deployment.
The review guard selects its ARM descriptor branch whenever `reference-deployment.json` is present,
even if Bicep and azd files also exist. After migration, preserve the historical descriptor and approval
evidence outside the active descriptor path, then create a fresh review snapshot and obtain new suitability
approval; do not overwrite historical evidence or carry forward the old fingerprint as current approval.

### Historical ARM reference evidence

The existing review guard also supports a descriptor for an already reviewed ARM-only reference:

```json
{
  "schemaVersion": 1,
  "kind": "arm-template",
  "template": "arm-draft/azuredeploy.json"
}
```

Set `template` to the actual in-workspace resource-group ARM template used for the complete reference.
Use a relative forward-slash path outside hidden, package, environment and build directories; links are rejected.
The snapshot guard checks this template with the current Skillable ARM schema and resource policy and fingerprints
both the descriptor and template. An invalid descriptor cannot fall back to azd. Static checks do not prove that the
template, parameters, initialization scripts or deployed runtime match: inspect and validate those separately.
Retain all other evidence, access, security, acceptance, review and suitability-approval requirements.
Existing private author-test evidence does not establish that a different portable template was deployed.
This evidence compatibility does not authorize an ARM deployment, import source approvals or authorize composition.

For Foundry hacks, implement the real application and agent invocation path.
Choose the simplest supported architecture that meets the story and security
requirements. Explain Basic versus Standard and private-network requirements
before implementation. Do not expand into a complex multi-agent design unless
the business outcome needs it. Never weaken required security to meet a timer.

Deploy the root reference scenario once, only within explicit Azure authorization
and with user-confirmed targets after what-if.
Do not require any hack contract, Skillable content, package, or team manifest.
Existing legacy packages must not redirect this deployment.

Prove the deployed application invokes the real Foundry agent with managed
identity; test the model, grounding and tools where required by the story, plus
an observable negative/error case. A homepage or provisioning success alone is
insufficient. Verify runtime fixtures from the identity/network path that will
actually read them, including ingestion when applicable.

Write `scenario-validation.json` with `status: "passed"`, `checkedAtUtc`,
`applicationUrl`, and a `checks` object. Required boolean checks are `deployment`,
`modelInference`, `agentInvocation`, `applicationChat`, and `negativeCase`.
Add `grounding` and `tools` when requirements include those capabilities.
For a new pattern-scoped reference, add `agenticWorkflow` after real coordination-specific
success and failure tests pass; retain the exact traces/results in the deployment summary.
All supplied checks must be true. Record exact commands/results in the deployment
summary; this small JSON file is an evidence index, not a substitute for tests.

Create a review snapshot using:

```powershell
python scripts\hack_workflow.py snapshot generated-scenarios\{project}
```

Present the user with the story, diagrams, live application URL, acceptance
results, limitations, estimated cost and demo guide. Explicitly ask whether this
is workable and usable as the hack scenario. Offer approve, revise, or stop.
**Stop and wait.** Never infer approval from silence, initial intent to build a
hack, a deployment confirmation, or a request to repair the app.

## Approval record and invalidation

### Explicit historical deployment attestation

When the user explicitly reports that the full reference was deployed and worked, but the resources
were deleted and the one-off subscription/endpoint/logs cannot be recovered, accept a distinct
historical user attestation. Never ask for redeployment solely to keep resources running.
This exception requires the actual user statement, not an agent assumption or "assume it works".
Record it using:

```powershell
python scripts\hack_workflow.py attest-history generated-scenarios\{project} `
  --message "Exact user confirmation of successful deployment and complete scenario behavior" `
  --unavailable-reason "User-provided reason the historical endpoint and logs cannot be recovered"
```

The helper writes `scenario-validation.json` with `evidenceType: "historical-user-attestation"`,
`status: "user-attested"`, null URL/test time and an empty checks object. Preserve the statement,
capture time, deleted-resource state and missing evidence. Do not invent per-check results, former
URLs, deployment time, quota, targets or an independently observed success. Do not overwrite existing
runtime evidence with this fallback. Update the deployment summary to distinguish prior local checks,
user-reported deployment and currently deleted resources. Future permanent-subscription deployments
still require retained exact targets, actual logs, runtime acceptance and ordinary consent gates.

Create a fingerprinted review snapshot as normal. Separate explicit suitability approval is still
required; historical attestation alone does not authorize composition. With the user's actual approval
recorded against that snapshot, `check-approval` permits local composition from the attested reference.
Carry the evidence limitation into private coach/release notes; do not present a running demo URL.
This permits authoring, not future deployment, event rollout, publication or runtime certification.

After the user explicitly approves the presented scenario and its reviewed
fingerprint is unchanged, the conductor records the actual suitability decision through `agent_workflow.py`.
Standalone HackCreator compatibility uses the same existing approval guard:

```powershell
python scripts\hack_workflow.py approve generated-scenarios\{project} `
  --message "Exact affirmative user response to the scenario review"
```

The helper records the response, timestamp and reference fingerprint in
`workflow-state.json`. Do not call `approve` on behalf of the user. This is an
audit guard against accidental progression, not an authentication boundary.
Keep operational state out of public learner packages.

The conductor starts composition automatically only after actual suitability approval is recorded
against the reviewed fingerprint and `check-approval` passes.
Delegate serial hack-content, hack-starter, hack-coach and hack-validation tasks to `HackCreator Agent`
in this same orchestrator conversation. The portal never invents or records suitability approval or schedules tasks;
it relays explicit review-bound user decisions for the conductor to verify and record.
The manual HackCreator handoff remains an optional compatibility path, never a required extra chat.

If the user requests revision or stops the scenario, record that response with
the `reject` command and `--message`. This clears any previous authorization;
resume in Phase A, not authoring.

Before either composition mode:

```powershell
python scripts\hack_workflow.py check-approval generated-scenarios\{project}
```

Missing, rejected, unreviewed, or stale evidence blocks authoring. A change to
the story, architecture, templates, application, runtime fixtures, validation,
or walkthrough invalidates the snapshot. Revalidate, present a new review, and
obtain new approval. Do not edit the approved reference while deriving packages.

### Delivery and test publication of existing material

An explicit request to deliver an already existing Skillable repository, including
one built by another party, does not require a fabricated FBC scenario review or
start Phase B. The scenario orchestrator follows the
[existing-repository delivery procedure](
../skillable-lod-authoring/references/skillable-deployment-package.md#delivery-of-an-existing-repository)
in the real VS Code session. Test fixtures also follow its separate test-only procedure.
Report incomplete or unverified material honestly and retain resource-policy, security,
destination-review and explicit publication-consent requirements. This does not
authorize hack authoring, Azure deployment or any change to approval or receipt guards.

## Phase B: derive the hack

Only after `check-approval` passes:

1. The automatically delegated composition `plan` creates `08-hack-package-contract.md` and `nextsteps.MD`.
   Reuse reference data and tests instead of regenerating them. Record which
   runtime resources are preprovided, learner-built, or coach-only, and why, using the confirmed
   [learner and coach provisioning inventory](#learner-and-coach-provisioning-inventory).
1. The serial composition `package` tasks create `packages/coach/`, `packages/participant/`,
   `packages/hack/`, and `packages/coach-guide/`, plus the event manifest.
1. Compile both IaC projects and inspect the starter's intended omissions, inventory and publish sanitization.
   Reuse unchanged approved support/image evidence; validate the real runtime during authorized rollout.
1. Create `packages/Skillable Repository/` with `python scripts\package_skillable.py <slug>` (after authoring
   both instruction folders), following the
   [repository delivery contract](../skillable-lod-authoring/references/skillable-deployment-package.md).
   Include separate complete challenger and coach deployments, their applications, data and initialization,
   plus separate instruction folders. Validate both and record the complete package receipt.
1. Proactively ask whether the user wants to publish the Skillable repository to GitHub now or later;
   the user does not need to initiate this step. The repository is ALWAYS public (Skillable must read it and
   learners are never given the URL); never propose or default to a private repository. If they choose now, guide them
   through GitHub authentication
   if needed and selecting a new public repository or an existing public repository.
   Follow the [publication procedure](../skillable-lod-authoring/references/skillable-deployment-package.md#github-destination-and-publication),
   including explicit confirmation before creating a repository or publishing.
   The conductor records the current package+policy-bound publication review/decision before native GitHub operations.
   Review the complete sanitized destination and replacement scope; no routine challenge approval is needed.
1. Present actual publication and validation status and **event not deployed**.

The coach is a sanitized deployable copy of the approved solution, not a second
independently designed implementation. Do not redeploy an identical copy merely
to finish authoring. State clearly that a new coach environment has not been
deployed yet.

Reference validation targets are not hack/event defaults. Parameterize region and any service-specific
locations in coach and participant IaC; require explicit destination azd environment values.
Do not copy the reference `.azure`, region parameter values, subscription/tenant IDs, capacity evidence or
authorization into packages. Retain required region colocation constraints and document them without pinning
the validation region. Event subscriptions can differ from each other and from the reference subscription.
Validate the complete resource/model/SKU set afresh against each destination subscription and chosen region;
never reuse reference quota or regional-access results as event readiness.

The participant starter is the **scenario-specific minimum** that satisfies the confirmed provisioning inventory.
Include required support apps, test data, access and setup by default unless their creation is an explicitly instructed
learner task. Do not retain unrelated reference infrastructure or complete the assigned agent exercises.
Follow policy ownership, including a starter-provided Foundry account; the project and bare agent follow `learnerStarts`.
An empty learner resource set is valid only when no policy-required or confirmed preprovided dependency is omitted;
document and validate any permitted setup/access path rather than assuming an empty group is sufficient.

Require a private reference-to-starter resource matrix with each omission,
learner decision, challenge dependency, and checkpoint. Learners determine the
components/resources and build the solution; public milestones describe
observable outcomes and constraints, not a pasted reference architecture.
Portal-first and collapsed SDK routes are options and progressive hints, not
mandatory click-by-click solution disclosure. Keep complete answers in Finale.

## Phase C: optional event deployment

Creating a manifest or specifying a future team count is not deployment consent.
Only a **separate explicit event-deployment request** authorizes this phase.
The conductor prepares event scope through the multi-team skill and delegates authorized deployment/validation
to the same bounded specialists, confirming actual targets after what-if.
Validate coach once and each requested team independently. Report rollout
completion separately from scenario and package completion.

`planned` team statuses and null app URLs are valid during authoring.
After requested rollout, all deployments must pass; URLs are required only for
packages that actually include a deployed application.

## Resumption and execution budget

- No state file on a legacy project means **unreviewed**, even if packages exist.
  Reuse its reference artifacts, prove live behavior, then seek approval.
- Reject changes: stay in Phase A. Approval: enter Phase B. After package validation,
  proactively offer GitHub publication and wait for the user's decision.
  Explicit rollout: enter Phase C. Never resume from filenames alone.
- Research each open technical question once and persist evidence in its owning
  artifact. Refresh subscription capacity before deployment and after capacity
  failures; do not repeat unchanged templates/docs at every stage.
- The conductor delegates the fixed DAG through native `task`; specialists use existing skills directly
  with no nested agents. No nested conductor or CLI worker is permitted.
  Bicep/application may run in parallel after architecture completes and with disjoint writable paths.
  Serialize shared azure.yaml integration, progress and composition stages.
- Report completed artifacts/checks at each phase change. Record step start/end,
  tool/deployment waits, failures and retries in the scenario README or summary.
- At 15 minutes without a persisted result, report the blocker and next action;
  this is a progress checkpoint, not a deadline or permission to skip validation.
- Diagnose failures before retry. Never change subscription, region, model,
  security constraints or resource ownership silently.
