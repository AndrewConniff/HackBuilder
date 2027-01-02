# Hack composition procedure

Migrated from the composition agent body on 2026-10-22. Execute in the
`HackCreator Agent` context, using skills directly; do not invoke other agents.

You author a hack from an approved reference. You do not invent a second
solution, deploy resources, or invoke other agents.

## Approval prerequisite

Before writing anything, read the
[workflow contract](../../hack-builder-workflow/SKILL.md) and run:

```powershell
python scripts\hack_workflow.py check-approval generated-scenarios\{project}
```

A nonzero result blocks **both modes**, including direct/manual invocation.
Return the failure and request scenario review; never approve on
the user's behalf or treat legacy packages as approval.

## Required context

Read requirements, architecture, root IaC/application, region evidence,
`scenario-validation.json`, deployment summary and demo guide. Load:

- `.github/skills/azure-foundry-hack-builder/SKILL.md`
- `.github/skills/skillable-lod-authoring/SKILL.md` and the applicable templates/references
- `.github/instructions/hack-authoring.instructions.md`
- `.github/instructions/style-guide.md`
- `.github/skills/az-multi-team-deployment/SKILL.md` for manifest shape only

Reuse reference synthetic fixtures, catalog provenance, APIs and passing tests.
Apply the [reusable support and creation contract](
../../hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Tests remain optional maintenance utilities, not package or scenario gates.
Carry the workflow's [wait catalogue and exceptions](
../../hack-builder-workflow/SKILL.md#deployment-completion-and-delayed-observations) into the approved hack.
Preprovision long-running support setup, overlap independent tasks or use a reviewed faster equivalent.
Do not make delayed telemetry ingestion the learner's immediate success checkpoint; use real app output/log
streaming while preserving required audit logging. Explain each wait, manual check and coach-owned fallback.
Required behavior/security and approval boundaries remain unchanged; do not invent completed learner work.
Refresh evidence only when inputs or current service behavior require it.
Carry the approved industry and any supplied `businessUnits` through scenario text,
personas, starter fixtures, challenge evidence and private Finale guidance.
Unspecified units require no selection. Generic remains an industry workflow without unit targeting. An adaptation uses
only its newly approved reference, never its source's packages or approval.

Preserve the approved [agentic pattern contract](../../az-scenario-requirements/references/agentic-patterns.md).
Build challenges around a small useful increment of its runtime behavior and measurable coordination evidence.
Do not add patterns or expose the completed solution graph/roster in public materials.
Private Finale notes explain the trade-offs, expected traces, safety controls and recovery.
If the approved pattern cannot meet the time budget or supported portal/SDK paths, stop for a scope/reapproval decision.

Before either mode, compare the recorded industry from repository
`microsoft_industry_verticals.csv` with Skillable's eight supported slugs. Do not
silently map an unsupported industry. Return **decision required** and stop for
an explicit support-extension or scenario-revision decision. Reapproval is
required if the scenario changes. Do not guess in a noninteractive job.

## Plan mode

Create `08-hack-package-contract.md` and scenario-root `nextsteps.MD`, using the
Skillable inventory template. These are **post-approval** artifacts.

The contract records:

- The approved reference fingerprint, unchanged story, supported industry slug
  and any supplied `businessUnits`, including personas and relevant handoffs.
- Full coach solution and a **scenario-specific minimum** participant starter.
- The confirmed [learner and coach provisioning inventory](
  ../../hack-builder-workflow/SKILL.md#learner-and-coach-provisioning-inventory), reconciled to both package modes.
- A private resource matrix: reference resource, preprovided/learner-built/
  coach-only disposition, rationale, challenge dependency and acceptance check.
- A stripped-down starter architecture showing only preprovided resources.
- Learner design decisions, observable challenge checkpoints and fallback paths.
- Integration placeholders and the starter's explicit not-configured behavior.
- Distinct coach and participant azd environments/resource groups.
- Three core challenges and a fourth page with two optional bonuses,
  totaling 150 allocated minutes plus kickoff and wrap-up.
- Package validation and separately requested event rollout acceptance.
- The final public Skillable repository: separate challenger and coach resource-group templates,
  scripts and payloads, and any unsupported destination compatibility blockers.

Do not automatically preserve all supporting resources. Provide required support apps, test-data tools,
fixtures, access and setup by default unless building them is an explicit learner task with usable instructions,
time, checkpoint and fallback. An app needed to test data must not be left for learners to invent.
Follow policy ownership, including a starter-provided Foundry account; the project and bare starter agent follow the spec's
`learnerStarts` and the app's connection follows `learnerConnects` ([what a learner starts with](../../hack-builder-workflow/SKILL.md#what-a-learner-starts-with)).
Keep assigned agent exercises incomplete; no completed agent solution or answer key in public materials.

Inventory exact supporting-artifact filenames, schemas, synthetic rules,
destinations, Azure targets, load hooks, tests and owners in `nextsteps.MD`.
Reuse already-implemented runtime files. Mark genuinely required artifacts
`deployment-critical`; optional additions are `release-enrichment`.

## Package mode

Recheck approval, then read the package contract and inventory.
Create all four self-contained roots:

| Root | Contents |
| --- | --- |
| `packages/coach/` | Sanitized deployable copy of the approved reference, full app and IaC |
| `packages/participant/` | Confirmed starter IaC, working required support apps/data, incomplete agent exercises |
| `packages/hack/` | Public Skillable learner repository and outcome-led challenges |
| `packages/coach-guide/` | Private solution overview, deployment guide, challenge copies and Finale |

Exclude credentials, environment/deployment state, private operational evidence,
local paths and concrete deployed endpoints from exported packages. Preserve the
approved source untouched. Do not copy `.azure/`, build caches, `.env` files,
`workflow-state.json` or `scenario-validation.json`.

Remove omitted resources' modules, dependencies, role assignments, outputs,
configuration, load hooks and completed implementation together. The starter
must compile and intentionally report missing learner configuration rather than
fabricate successful chat. A working provided support app must retain its data/test behavior without pretending
the learner's missing agent integration is complete. Require an app URL only when an app is included.
An app may be omitted only when the confirmed inventory establishes it is unnecessary or explicitly learner-built.
An empty learner resource set must still satisfy policy ownership and every confirmed preprovided dependency.

Create challenger and coach Skillable roots with `README.md`, `index.md`,
`_config.yml`, `_build.yml`, `resources.md`, `Allfiles/`, and four challenge pages
under `Instructions/<industry-slug>/`. Use the same scenario throughout.

Challenges state outcomes, constraints, required evidence, starting checkpoint,
smallest useful increment, retained behavior and regression test. Learners
choose and implement components. Provide portal-first and collapsed SDK options,
three escalating collapsed hints and a fallback preserving prior progress.
Do not turn the primary task into a prescribed reference-solution walkthrough.

Challenge 0 establishes access, safe identity and required foundation.
Challenge 1 proves an MVP agent; 2 adds grounding and completes the core.
Challenge 3 has two optional bonuses: an authenticated action and hardening. Match these
capabilities to the approved scenario rather than inventing unrelated work.

The coach guide has `solution-overview.md`, `deployment-guide.md`, byte-identical
learner media/payload copies, coach fast-track challenge pages and
`Instructions/<industry-slug>/99-finale.md`. Follow the
[coach fast-track contract](../../skillable-lod-authoring/SKILL.md#coach-fast-track-pages).
Keep the full architecture, detailed
solution steps, resource decisions and coach notes in coach material, not challenger pages.
Finale maps every challenge and is publicly accessible in the final repository.

Create `09-hack-event-manifest.json` with the requested team count (default one,
range 1-20). All new deployments remain `planned`. A manifest does not authorize
rollout. No deployment state or URLs may be copied from another environment.

As the final deliverable, create `packages/Skillable Repository/`.
Follow the [repository delivery contract](../../skillable-lod-authoring/references/skillable-deployment-package.md):
separate challenger and coach assets and instruction folders, each with its own complete deployment.
Include required apps/data, initialization, target parameters and Studio instructions.
The final repository and its coach content are public; exclude all secrets.

## Validation and return

Run from the package directory:

```powershell
az bicep build --file coach\infra\main.bicep
az bicep build --file participant\infra\main.bicep
```

Inspect the intended incomplete starter state, omission denylist in source/compiled ARM,
configuration and absence of completed agent code. Reuse unchanged support/image evidence;
do not require local coach/starter builds, tests, script-guard suites or separate lint receipts.
Retain policy, inventory, publish sanitization and static boundary checks. Verify both packages'
environment names and resource groups are distinct.

Every deployment-critical supporting file must exist at each listed destination,
pass local validation, and reach `packaged`. Wire idempotent ingestion hooks only
for resources each package actually provides; learner installation belongs in
the corresponding challenge rather than an invalid starter hook.

Run from the repository root:

```powershell
python scripts\skillable_delivery.py build generated-scenarios\{project}
python scripts\skillable_delivery.py validate generated-scenarios\{project}
python .github\skills\skillable-lod-authoring\scripts\validate_skillable_package.py `
  generated-scenarios\{project}\packages --industry <industry-slug>
python scripts\hack_workflow.py check-approval generated-scenarios\{project}
```

Build the delivery before the Skillable validator runs; it validates the repository too.
Review both audience resource-selection and initialization inventories statically.
Actual support app/data and intentionally incomplete agent behavior are verified during authorized rollout,
not through mandatory local mocked/unit/integration/client/UI scenario tests.
Record these commands as `skillable-arm-learner`, `skillable-arm-reference` and `skillable-delivery`,
alongside the existing required command evidence, before `hack_workflow.py record-packages`.
The complete required command names are `coach-bicep-build`, `participant-bicep-build`,
`package-boundaries`, `skillable`, `release-archives`, `skillable-arm-learner`, `skillable-arm-reference`
and `skillable-delivery`. Record exact executed commands/results; never fabricate receipts.

After recording the package receipt, proactively offer GitHub publication and follow the
[publication procedure](../../skillable-lod-authoring/references/skillable-deployment-package.md#github-destination-and-publication).
Do not create a repository or publish without explicit confirmation.

Return artifact paths, exact local validation results, omission matrix, known
limitations, actual publication status and **packages validated; event not deployed**. Do not deploy resources.
An event rollout later requires coach and all requested team acceptance checks.
