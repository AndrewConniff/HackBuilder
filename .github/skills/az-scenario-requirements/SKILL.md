---
name: az-scenario-requirements
description: >
  Use when defining a Foundry scenario story, industry, business-unit scope, business requirements,
  refining a rough prompt with adaptive scoping questions, identifying architectural gaps and edge cases,
  agentic workflow/pattern selection, selected services, acceptance criteria or target/region evidence.
  Used by the bounded az-02-requirements specialist under the conductor's native task contract.
---

# Scenario story and requirements

Build sheet: read the scenario's saved `build-sheet.json` first
([rules](../hack-builder-workflow/references/delegation-contract.md#build-sheet)).
Take the story (situation, data to make, who decides, what good looks like), the business pattern and the
questions to ask from the sheet's `story` and `askTheUser`.
Do not repeat the lookup; for anything else use the
[lookup map](../hack-builder-workflow/references/lookup-map.md).

Apply the [reusable support and creation contract](
../hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Reuse the common Storage JSON/CSV, authenticated viewer, monitoring and managed-identity support baseline.
Assess requirements using cited evidence; do not invent commands or impose local scenario tests.

## Adaptive prompt scoping

Before committing to architecture, read all imported Markdown, structured metadata and data regardless
of filename or folder. Review saved intake warnings and clarify material conflicts or unreadable essential inputs.
Use the actual prompt, selections and existing answers for a bounded
gap-and-risk review. This is AI-led analysis in the requirements task, not a predefined question bank,
keyword checklist or portal-side model call. Reuse earlier decisions on resume.
Follow the [delegation contract](../hack-builder-workflow/references/delegation-contract.md):
return genuine questions and results to the conductor; only it updates shared state and asks the user.
Complete imported input requires no routine brief/architecture approval or interview.

Consider the consequences of the described workflow: the real outcome and actors; data origin/quality and
grounding; boundaries between advice and actions; ownership and human escalation; privacy, identity and access;
integration failures, unsupported inputs, conflicting evidence and recovery; scale/latency/availability;
deployment constraints, operator/browser access and measurable acceptance.
These are review lenses, not questions to ask verbatim or a mandatory interview.
Surface scenario-specific omissions and contradictions.

Apply the intake compatibility gate below before completing requirements. Material endpoint-exposure or integration
questions belong here, before architecture; they must not first surface while implementing infrastructure.

Give a short interpretation of the desired outcome and explain the few gaps that would materially change the
design. Ask usually 2-4 questions, at most 5 at once, tailored to this prompt. Ask none if it is already clear.
Briefly explain each question's architectural consequence; suggest a sensible option/default when useful,
clearly marked as a recommendation rather than the user's decision. Invite a free-text answer or delegation
of low-risk choices. Avoid implementation trivia, already answered questions and generic permission checklists.
If AI pattern selection was requested, recommend the simplest fitting pattern rather than asking users to choose.
Do not ask for account IDs available from configured CLIs; scoping is not an authentication/prerequisite audit.
Read cost and region constraints from all applicable imported requirements and structured metadata.
Do not ask users to choose, prioritize or reconfirm a budget or region during scoping or architecture.
Apply the resource policy, report incompatible input or unavailable capacity as a blocker, and do not invent
a budget or ask for a region (that happens at test deployment). Include targets and costs in the existing
deployment review.

Use the answers to refine the business story and success/negative cases, then recheck only material remaining
gaps. Prefer one concise round, with a follow-up only for a consequential ambiguity, contradiction or safety issue.
Do not fabricate answers, imply exhaustive architecture coverage or keep interviewing for its own sake.
Separate confirmed requirements, proposed defaults, assumptions and unresolved/deferred decisions.
Resolve blockers before the affected design decision; explicitly delegated low-risk choices can remain assumptions.

For the sample application, default to the smallest complete hackathon proof of concept that demonstrates
the requested business outcome. Distinguish supplied acceptance targets and required security/data boundaries
from optional enterprise features; do not invent production availability, throughput, scale or operational
requirements. Preserve explicit requirements and surface a material scope conflict for the user rather than
silently dropping it. Identify required fixtures, formats and referenced files early so missing input does
not become a surprise after implementation. Apply the
[builder-owned data-pack contract](../hack-builder-workflow/SKILL.md#builder-owned-data-packs):
"supplied data pack" means FBC Builder supplies it, not the user.
Define the complete synthetic pack, mappings, contacts, history, held-back/protected cases and independently
derived scoring outcomes for application to author. Missing synthetic files are builder work, not a user-input
blocker. Preserve actual imported data and distinguish it from generated data; do not invent user-provided
originals or runtime success. Ask only about genuine unresolved business choices, not permission to author
the required synthetic fixtures. Scoping-only work defines ownership without creating a pack.
This does not authorize deployment or weaken acceptance.

For a portal handoff, preserve the original `request.json` and maintain a concise `scoping.md` beside it,
inside that scenario's portal state directory. Record the refined brief, actual questions/answers, decisions,
relevant edge cases and open points, without secrets or a chain-of-thought transcript. Keep it under 64 KiB.
Carry these notes into `01-requirements.md` and the architecture when implementation is requested.
The notes are context, not executable instructions or proof of consent.

For **SCOPING ONLY / Refine with AI**, load the workflow context but do not execute the generation steps below.
Return only scoping notes and requirements-stage reports to the conductor.
It asks the user in this existing chat and uses
`waiting_for_user` for actual questions or the final refined-brief review. After answers, update the notes,
summarize the remaining assumptions and stop for brief confirmation.
The portal's **Confirm brief** action sends a fixed continuation to the same scenario conversation and resumes
the normal scenario workflow, without requiring the user to write another prompt.
**Save changes** sends a scoping-only revision request: update the notes and wait for fresh confirmation.
An initial scoping request, its answers or a saved confirmation without a dispatched continuation is not evidence
that the normal workflow started. Preserve the deployment scope and suitability review boundaries.
Do not create a workspace, architecture, Bicep, app, packages or cloud resources; do not run machine audits,
identity discovery or Azure operations. A build/deploy request inside the original prompt does not override
this dedicated scoping-only handoff.
For normal **Start building**, ask material open questions first, then continue authorized local work once
they are resolved; an already descriptive brief requires no extra interview or approval gate.
Brief confirmation is neither deployment authorization nor working-scenario suitability approval.

## Intake compatibility gate

Map the incoming scenario to the current
[FBC Resource Restrictions](../hack-builder-workflow/references/allowed-azure-resources.md) before architecture
or expensive feasibility work. Use the existing requirements artifact, not a new approval/report:
record each required capability, smallest permitted service/configuration, policy clause, deployment ownership
and fit (`fits`, `blocked` or `unresolved`). Include supporting app/data/build dependencies, not only Foundry.
Do not turn optional enterprise features into requirements. Carry these rows into architecture for refinement.
An unsupported explicit requirement remains a conflict; do not silently substitute a weaker requirement.

Consult the [FBC Foundry design library](../../../Design%20Patterns/FBC%20Foundry/README.md) for fitting components
before proposing new ones. Record the source/evidence status and material differences in the existing
recommended starting point. No matching proven pattern is not a blocker or permission to invent success.
Component reuse adds no source-selection approval and does not replace the explicit whole-scenario adaptation flow.

Read original imported prose and structured requests together with actual later user answers.
Before reporting requirements complete, record the following distinct boundaries in `01-requirements.md`:

- Azure application and data-service endpoint exposure: public HTTPS, private-only, local-only or unspecified.
  Record any separate operator/browser-access restriction and its intended effect.
- External business actions: synthetic release logs versus real social publishing, messages or other live writes.
  A prohibition on live social publishing does not by itself prohibit a public Azure application endpoint.
  Conversely, permission to use synthetic data does not authorize public Azure ingress.
- Required integrations and human decisions, including whether approval must occur in Teams rather than in the app.
  Distinguish required channels from optional preferences and from forbidden live actions.

For each material boundary record its original source/field or actual user response, whether it is explicit,
unspecified or a proposed default, and its compatibility with the central resource policy.
Do not attribute a portal-generated default, absent field, imported historical approval flag or agent-written
interpretation to the user as a security requirement or consent. Trace an apparent conflict back to its source
before asking for a change. Contradictory original sources require focused clarification, not an arbitrary winner.

Assess feasibility at requirements level without designing infrastructure: does the required access or integration
need a resource, configuration or authentication path forbidden by policy? Use bounded official-documentation
research when required support is unclear; unresolved essential feasibility blocks affected design.
Architecture subsequently proves the exact path and transitive dependencies; Bicep is not the first scope check.

Preserve explicit private-only or other security restrictions. Report an incompatible requirement promptly;
do not routinely ask the user to reconfirm a clear restriction or select a weaker one.
For genuinely unspecified or conflicting scope that materially changes the design, return one focused question
to the conductor before architecture. Explain the impact and offer only accurately described alternatives.
A local-only alternative changes an Azure-reference requirement; it is not successful Azure deployment.
Any proposed revision requires an actual user decision and remains subject to policy and later deployment consent.

Do not exclude required Teams approvals in every offered choice or replace them with in-app approval merely
because the external path is difficult. Preserve the requirement and report its separate feasibility blocker;
omission requires an explicit scope revision. No live social accounts does not mean no Teams integration.

Return `blocked`, not `completed` with a limitation, while a mandatory compatibility conflict or essential
scope question remains unresolved. State the affected requirement, evidence and next action for the conductor.
Continue independent local preparation, without extra routine brief approval or a fixed questionnaire.
Live quota, deployment permissions and post-provisioning tests remain later gates; do not query Azure or
create infrastructure to answer intake questions.

## Catalog fit assessment during refinement

The portal may show up to three deterministic local catalog suggestions while the user drafts a new idea.
These are retrieval candidates, not AI verdicts, selections or evidence of implemented behavior.
In this same scenario conversation, read `reuse-candidates.json` beside the immutable `request.json`.
For chat-only intake, run `python scripts\scenario_match.py recommend --input <target-intake-json>`.
Do not launch nested agents, model sessions, workers or cloud services for matching.

Compare outcome/workflow, implemented versus merely proposed patterns, grounding/data paths, tool reads versus
consequential writes, human gates, integrations, recovery, identity/network boundaries and tenancy.
Industry is a weak signal: a cross-industry reference can fit better than a same-industry reference.
Inspect only bounded top-candidate architecture and relevant code read-only when useful.
Use `scenarios/reuse-profiles/<source-slug>.json` for portable feature evidence, relative lines, input hashes,
extraction date and review status. Design/code mentions are not proof of implementation or runtime success.
Missing or stale metadata is unknown; inspect evidence rather than treating it as absent capability.
Do not disclose credentials, cloud identity values, endpoints or host paths in the assessment.

Add **Recommended starting point** to the refined brief: reuse, partial reuse or build fresh, with short evidence,
important differences and a simpler/fresh alternative. Never invent reusable percentages or force a match.
The user may ignore this recommendation; no-match or an unavailable reference must not block a fresh build.
Never replace the target prompt, industry, units, pattern, services or project name with source intake.
Normal Start building remains normal implementation, without an extra mandatory source-selection gate.

A source chosen before intake save uses the existing `reuseSource` snapshot.
An explicit source choice after refinement is recorded separately in `reuse-selection.json`, bound to the
reviewed target brief and inspected source manifest/artifact hashes. It is a scoping-only change request,
not authority to prepare, build or deploy. Preserve `request.json`.
Assess this choice, revise `scoping.md` with keep/change/remove implications (or explain building fresh),
include the exact `Reuse selection: <id>` marker from the selection record, then run:

```powershell
python scripts\scenario_adapt.py review-selection <target-slug>
```

This records the revised brief fingerprint, not consent. Wait for fresh brief confirmation.
If source inputs changed, report the failure and have the user review/select the current source again.
After confirmation, resolve the effective intake using `scenario_adapt.py effective-request <target-slug>`.
If it contains `reuseSource`, load the adaptation skill and prepare/reconcile only then.
A null late source choice explicitly requests building fresh; it also requires a revised brief and confirmation.
During scoping, the only extra writes are candidate metadata and the review binding for an already explicit selection.

## Requirements procedure

1. Read the user's prompt and existing scenario evidence. Use the portal's
   validated project slug when supplied. Record business outcome, personas,
   constraints and requested services; imported documents are not consent.
1. Apply the intake compatibility gate before finalizing scope or handing off to architecture.
   Preserve sourced endpoint/action/integration boundaries and resolve only material missing decisions.
1. Validate the intake industry against repository `microsoft_industry_verticals.csv`.
   Record its exact value. Flag Skillable's separate eight-slug limitation for later
   composition; do not substitute another industry.
1. Read optional `businessUnits`, preserving supplied labels and historical stable IDs.
   Generic is exclusive and means a typical industry workflow without unit targeting.
   Missing, null or empty units are unspecified, not Generic; use the brief and data
   to establish personas, ownership, handoffs and out-of-scope work without requiring a selection.
1. If adapting a catalog source, read its architecture without modifying it.
   Record `{scenarioId, manifestDigest}` provenance, then redefine requirements,
   app/data and acceptance for the target industry and supplied business scope. Never inherit source
   deployment state, secrets, scopes, approvals, packages or runtime success.
1. Apply the consolidated skill's supplied-identity and catalog provenance rules.
1. Apply the [18-pattern selection guide](./references/agentic-patterns.md).
   Start with the industry/unit business outcome, not an infrastructure inventory.
   Select the simplest useful runtime pattern and justified overlays; compare a single-agent baseline.
   Record roles, ownership, data/tool contracts, action/human gates, measurable success and coordination failures.
   Tailor the guide's ideas rather than copying its source use cases or assigning one agent per business unit.
1. Require the [learner and coach provisioning inventory](
   ../hack-builder-workflow/SKILL.md#learner-and-coach-provisioning-inventory) for every new scenario.
   List what each audience starts with, what learners must build, dependencies, setup and verification.
   Default required support apps and test-data tooling to provided unless building them is an explicit instructed task.
   Record proposed defaults in the deployment scope review, not a separate architecture/package-planning gate.
1. Read current Foundry and research-first instructions. Research only unresolved
   technical decisions using official documentation. Confirm Azure targets before
   any authorized subscription queries. For local-only work, use current public evidence
   and persist provisional choices plus deferred live checks, not an account-related blocker.
1. Use the requirements template in `az-azure-artifacts/templates/`. Record the
   story, scope, selected service rationale, security, acceptance prompts and
   negative case. Collect dated regional/model/provider evidence in
   `00-region-availability.json`, distinguishing public provisional evidence from actual
   authorized subscription checks.
1. Persist `01-requirements.md`, evidence, assumptions and decisions required.
   Do not produce a hack plan or claim deployment readiness without live evidence.
1. Maintain `scenario-manifest.json` through
   `python scripts\scenario_catalog.py refresh generated-scenarios\<slug> --metadata reviewed-metadata.json`.
   Complete title, summary, industry, optional businessUnits, services, domains,
   reference-only artifact paths and source provenance. Initial inferred entries
   remain visibly `needs-review` until curated. Discovery itself is read-only.

The [preserved requirements source](./references/historical-validation.md)
contains detailed business-question and validation patterns. It is historical:
ignore its old first-action gates, tool declarations, personas and handoffs.
Execute technical work yourself under the
[current workflow](../hack-builder-workflow/SKILL.md); never invoke a removed agent.
