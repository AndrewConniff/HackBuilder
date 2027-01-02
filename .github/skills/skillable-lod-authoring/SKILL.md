---
name: skillable-lod-authoring
description: >
  Authors Skillable / Learn On Demand challenger and coach materials and a
  GitHub-ready deployment repository from an explicitly approved Foundry scenario.
---

# Skillable Learn On Demand authoring

Build sheet: read the scenario's saved `build-sheet.json` first
([rules](../hack-builder-workflow/references/delegation-contract.md#build-sheet)).
Take the challenge outline, story and Skillable industry from the sheet's `challenges`, `story` and
`business.skillableIndustry`.
Do not repeat the lookup; for anything else use the
[lookup map](../hack-builder-workflow/references/lookup-map.md).

Follow the [workflow contract](../hack-builder-workflow/SKILL.md) and check the
recorded scenario approval before planning or authoring a hack. Before approval write drafts only, in
`packages-draft` with `scripts\draft_package.py`, as the
[parallel build](../hack-builder-workflow/references/parallel-build.md) describes; a draft is never validated or
uploaded. Package
validation does not authorize an event deployment or GitHub publication.
Follow the [delegation contract](../hack-builder-workflow/references/delegation-contract.md) for conductor tasks.
Composition runs serially after actual suitability approval, with no routine challenge/starter approval.
Return results/publication readiness to the conductor; only it writes shared workflow/progress and records decisions.
Manual HackCreator remains supported with the same reference approval and publication-consent requirements.
Apply the [reusable support and creation contract](
../hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Apply the [shared challenge authoring standard](../hack-builder-workflow/references/challenge-authoring.md)
alongside the Foundry-specific page, audience and validation requirements below.

## Required inputs and research

Read the relevant sections of:

- `.github/skills/az-consolidated/SKILL.md` and the selected resource restrictions.
- `.github/instructions/az-agent-research-first.instructions.md`,
  `.github/instructions/az-markdown.instructions.md`, and
  `.github/instructions/hack-authoring.instructions.md`.
- `.github/skills/azure-foundry-hack-builder/SKILL.md` and this skill's
  `references/` directory.
- The approved scenario, its package contract, the confirmed challenger/coach
  provisioning inventory and `assets/industry-catalog.json`.

Use the approved industry and any supplied `businessUnits`; unspecified units need no selection.
Unsupported industry slugs
block composition until the user explicitly extends support or revises and
reapproves the scenario. Never silently map an industry to another slug.
The broader intake catalog is `microsoft_industry_verticals.csv`.

Apply the consolidated skill's company and person identity provenance rules.
Reuse supplied fictional identities consistently across the scenario, datasets,
challenges and coach guidance. Do not copy private source paths into the output.
Use current scenario evidence and verified public references; do not invent
service behavior, model availability or deployment success.

## Audience and repository boundary

Maintain these source roots under `packages/`:

- `hack/`: challenger instructions and learner-safe supporting content.
- `coach-guide/`: coach fast-track challenge pages and the coach guide, solution and deployment
  information. `Instructions/<industry-slug>/99-finale.md` maps every page to
  what teams must complete before moving on.

The coach source contains byte-identical resources, media and `Allfiles/`, plus `solution-overview.md` and
`deployment-guide.md`. Do not include coach answers in challenger pages.

## Coach fast-track pages

Coach pages `00-`..`03-` are never copies of the learner pages, and learner pages are not changed for them.
Draft them with `python scripts\coach_fast_track.py <project>` (it fills sample prompts with computed answers and
agent instructions from `hack-spec.json`), then complete every placeholder. Each page has,
in order: **Build this**, **Sample prompts** (one that proves success, one that should be refused or escalated),
**Agent instructions** (full copy-paste text for that stage), **Done when** (what must be complete and how to
check it) and **Fast track** (numbered, exact clicks and values). A badly stuck team can follow Fast track alone
to finish the challenge, so it must work without other coach notes. No secrets or live endpoints.
Fill coach pages from the recorded pattern pages with
[coach-guide.md](../foundry-agent-patterns/references/coach-guide.md). Learner pages get goals and links only.

Learner pages never carry coach test prompts, expected answers, agent instructions or held-back records.
Optional `learnerPrompts` (no answers) are the only prompts learners receive; delivery validation rejects leaks.
When `data\challenge-NN` exists, learner page NN must tell teams to run `data\challenge-NN\Upload-Data.ps1`
at the point the new data is needed; validation requires it.

The final [Skillable repository](references/skillable-deployment-package.md)
has separate Challenger Assets, Coach Assets, Challenger Instructions and Coach
Instructions folders. It is **public**, including the coach material. Do not
promise repository-level privacy or put credentials, keys, tenant/subscription
IDs, deployed endpoints, customer data or private evidence anywhere in it.
Skillable's audience-specific presentation is not GitHub access control.

## Challenge structure

Create these separate Markdown pages under `Instructions/<industry-slug>/`:

1. `00-secure-foundation.md`
1. `01-build-the-agent.md`
1. `02-ground-it.md`
1. `03-bonus-tools-and-hardening.md`

The first three complete the core business scenario. The fourth explicitly marks
**Bonus 1** and **Bonus 2** as optional and combines the tool/action and
hardening work. Keep the entire event within three hours: 10 minutes kickoff,
150 minutes allocated to the four pages, and 20 minutes wrap-up. A team that
finishes the first three has a complete core outcome even if it skips bonuses.

Each page follows `assets/challenge-page.template.md`, uses valid `lab`
frontmatter, the approved scenario and scope, and the required section order.
Provide a starting checkpoint, observable completion evidence, retained
behavior, regression check, three progressive hints and a safe fallback.
Offer the Foundry portal first and a collapsed SDK path second. Do not put
completed solution steps or coach answers in challenger instructions.

The coach Finale follows `assets/finale-page.template.md`. Map every page by
number and exact title and include objective, evidence, **Before moving on**
team checklist, talking points, blockers, recovery, hints, fallback, debrief and
security guidance. Include event wrap-up. Mark both bonus steps optional.

## Supporting artifacts

Create scenario-root `nextsteps.MD` from `assets/nextsteps.template.MD`.
Inventory every necessary synthetic dataset, document, media file, contract,
fixture, application, initialization script and supporting artifact. Each
`ART-NNN` entry records its exact filenames, destinations, purpose, schema,
synthetic content, Azure target, generation and installation, identity,
acceptance checks, owner, classification and status. Deployment-critical
artifacts must be packaged before local completion. Never put secrets, private
operational evidence or resolved endpoint values in the inventory.

Apply the confirmed [provisioning inventory](
../hack-builder-workflow/SKILL.md#learner-and-coach-provisioning-inventory) to both audiences. Required
support applications and test-data tools are provided unless their construction
is an explicit learner task with instructions, time, checkpoint and fallback.
Make the differing starting resources, access, setup and verification clear in
each audience's instructions.

## Generation and validation

1. Check approval and supported industry, then create the artifact inventory.
1. Create all deployment-critical artifacts and both instruction source roots.
1. Write three core challenge pages and one two-step optional bonus page.
1. Write the coach guide with team completion checks, draft and complete the coach fast-track pages, and copy
   shared material byte for byte into the coach source.
1. Author both independent deployment asset folders and the root README using
   the [repository delivery contract](references/skillable-deployment-package.md).
   Each audience's script requires a subscription ID and resource group with no
   defaults, and initializes all required assets. Follow approved authentication
   paths and never commit or log acquired keys.
1. Build and validate the repository and Skillable content:

   ```powershell
   python scripts\skillable_delivery.py build generated-scenarios\{project}
   python scripts\skillable_delivery.py validate generated-scenarios\{project}
   python .github\skills\skillable-lod-authoring\scripts\validate_skillable_package.py `
     generated-scenarios\{project}\packages --industry <industry-slug>
   ```

1. Compile both IaC projects, inspect static policy/boundaries, inventory and publish sanitization,
   and record actual package-validator commands/results. No mandatory coach app/unit/integration/client/UI
   tests, script-guard suites, starter-status or separate lint receipts.
   Required command names are `coach-bicep-build`, `participant-bicep-build`, `package-boundaries`,
   `skillable`, `release-archives`, `skillable-arm-learner`, `skillable-arm-reference`, `skillable-delivery`.
   Local validation does not establish a working Azure deployment or Skillable Studio import.
1. After recording the package receipt, proactively offer GitHub publication in
   the same chat. Guide authentication and repository selection if the user
   chooses to proceed. Follow the [publication procedure](
   references/skillable-deployment-package.md#github-destination-and-publication)
   and obtain explicit confirmation before repository creation or publication.
   If declined or deferred, report the validated package as unpublished.
   Separately authorized event deployment and live acceptance remain distinct.

Run `python .github\skills\skillable-lod-authoring\scripts\validate_skillable_package.py --check-skill`
to check the bundled resources.
