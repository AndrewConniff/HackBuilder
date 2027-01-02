---
name: azure-foundry-hack-builder
description: >
  Authors Azure AI Foundry hack content only from an explicitly approved,
   deployed reference scenario. Derives a minimum starter and a 3-hour hack with
   timed challenges, written in the Agents League house style (badge header,
   time budget, scenario, milestones, success criteria, hints, resources) and
   packaged as GitHub-ready Skillable / Learn On Demand pages.
  Use when the user asks to "build a hack", "create hack challenges",
  "make a Foundry hackathon", "write a challenge for the hack",
  "turn this into a hack", "draft an agent-building lab", or supplies a
  scenario/industry and asks for challenge content. Do NOT use for general
  Azure how-to questions, for non-Foundry hacks, or for judging/scoring
  submissions.
---

# FBC Builder — Foundry hack authoring

Build sheet: read the scenario's saved `build-sheet.json` first
([rules](../hack-builder-workflow/references/delegation-contract.md#build-sheet)).
Take the four-page challenge outline from the sheet's `challenges` and the story from `story`.
Do not repeat the lookup; for anything else use the
[lookup map](../hack-builder-workflow/references/lookup-map.md).

Turn any input (a scenario, an industry, a customer ask, a product theme) into a
complete set of Azure AI Foundry hack challenges. **Every hack this skill
produces is an Azure AI Foundry agent-building hack that fits in 3 hours.**

## Mandatory scenario approval gate

For a new prompt, first follow
[the workflow contract](../hack-builder-workflow/SKILL.md) through deployed
scenario review. Before approval write drafts only, in `packages-draft`, as the
[parallel build](../hack-builder-workflow/references/parallel-build.md) describes: no package plan, no `nextsteps.MD`,
nothing validated and nothing uploaded.
Before any hack authoring, run `scripts/hack_workflow.py check-approval` for
the scenario. Missing or stale approval blocks authoring, even for direct use; drafts stay drafts.
This skill owns content rules, not orchestration or deployment.

The hack composition agent executes this skill in its bounded conductor subagent task or manual compatibility context,
using the [composition procedure](./references/composition-procedure.md).
Follow the [delegation contract](../hack-builder-workflow/references/delegation-contract.md).
Do not invoke nested implementation/deployment agents or write shared workflow/progress.
Return stage results to the conductor, which automatically starts composition only after actual suitability approval.
No routine challenge/starter approval is required. Do not alter the approved reference.
Apply the [reusable support and creation contract](
../hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Reuse common support/template/image versions; no mandatory local app, unit, integration, client or UI test gates.
Retain static omissions/inventory/publish sanitization and actual authorized rollout acceptance.

Apply the [shared challenge authoring standard](../hack-builder-workflow/references/challenge-authoring.md)
alongside the Foundry-specific portal and SDK paths, templates and approval rules below.

Industry intake uses repository `microsoft_industry_verticals.csv`; Skillable's
catalog supports eight slugs, including `media-communications`. Check the recorded industry against
`skillable-lod-authoring/assets/industry-catalog.json` before any authoring.
An unsupported industry blocks composition pending an explicit decision to extend
support or revise and reapprove the scenario. Never silently map another industry.
In noninteractive jobs, persist the missing decision and stop.

When this skill is used by FBC Builder, the scenario has four
deliverables that share one design:

- A **coach solution** that fully implements the agent in Azure AI Foundry,
   including its Foundry resources and every supporting Azure resource.
- A **participant project** with the confirmed scenario-specific minimum resources,
   access, required support apps and test data. Follow policy ownership, including the starter-provided Foundry
   account and the project and starter agent that `learnerStarts` selects (default: a project and a bare agent, see the
   [workflow](../hack-builder-workflow/SKILL.md#what-a-learner-starts-with)). Leave the explicitly assigned agent
   exercises incomplete.
- A **hacker file set** that is safe for a public GitHub repository and teaches
   participants to build the omitted Foundry solution.
- A **coach guide** that explains the complete solution and deployment process,
   gives a fast-track page per challenge (what to build, sample prompts, agent
   instructions, what must be complete and emergency steps) plus a Finale
   page containing team completion checks and coach notes for every page.
- A scenario-level **supporting-artifact plan** named `nextsteps.MD` that
   specifies every synthetic dataset, source document, media file, contract,
   evaluation set, and installation script required by the design.

The two deployable projects must use separate azd environments and separate
resource groups. A participant deployment must never target, reuse, or modify
the coach resource group. The documentation sets are not deployed by `azd`.

Apply [setup versus hack architecture](
../hack-builder-workflow/SKILL.md#setup-architecture-versus-hack-architecture) after approval.
Classify operator management resources privately rather than copying the full setup into the learner starter.
Private access may be a bounded learner challenge with an early checkpoint and tested isolated fallback;
retain independent coach administration and keep the complete reference topology out of public goals.

## Fixed constraints (never negotiate these)

| Constraint      | Value                                                                       |
| --------------- | --------------------------------------------------------------------------- |
| Platform        | Microsoft Foundry / Azure AI Foundry only (portal + Foundry SDK)            |
| Theme           | Building AI **agents** - not apps, fine-tuning, or data engineering         |
| Total length    | 3 hours (180 min)                                                           |
| Structure       | 10 min kickoff + 150 min build across challenges + 20 min wrap/demo         |
| Challenge count | Three core pages and one page with two optional bonus steps                 |
| Audience        | Mixed skill - every challenge has a low-code and a code-first path          |

## Time budget (default — adjust only if the user overrides)

| Block                           | Minutes | Content                                       |
| ------------------------------- | ------- | --------------------------------------------- |
| Challenge 0 - Secure Foundation | 40      | Project, model, identity, and baseline test   |
| Challenge 1 - Build the MVP     | 40      | First end-to-end agent response               |
| Challenge 2 - Ground It         | 40      | Complete core scenario and verify outcome     |
| Challenge 3 - Optional bonuses  | 30      | Bonus 1: action; Bonus 2: hardening and demo   |
| Wrap-up                         | 20      | Demos + judging                               |

Rule: the sum of all challenge minutes must equal 150. State the running total
at the top of the generated hack.

## Progressive build contract

Challenges must extend one continuously working solution in dependency order:

1. **Secure foundation:** Deploy only required resources, establish access with
   RBAC and identity, and prove one model request. Never teach pasted keys as a
   temporary shortcut.
2. **Minimal viable agent:** Produce one end-to-end prompt-agent response in the
   first half of Challenge 1. Improve instructions only after that checkpoint.
3. **Grounded increment:** Add one knowledge source and citations while keeping
   the original MVP response path working.
4. **Optional action increment:** Add one useful tool with agent identity, managed
   identity, `DefaultAzureCredential`, or a managed connection.
5. **Optional hardening increment:** Add tracing, evaluation, safety tests,
   least-privilege review, and the demo without changing the architecture.

Every challenge states its starting checkpoint, adds one smallest useful
increment, and retests at least one earlier success criterion. Its fallback
preserves the last working checkpoint and supplies only what the next challenge
requires.

## Workflow

After the approval gate, read the approved
[agentic pattern contract](../az-scenario-requirements/references/agentic-patterns.md).
Derive a small progressive coordination increment from that proven behavior, not a tour of all 18 patterns.
Preserve industry/unit ownership, fixtures, safety gates and observable success/failure evidence.
Put pattern trade-offs, the full solution graph and exact implementation in coach notes.
The final Skillable repository is public, including those notes.
Do not add new patterns or invent unsupported low-code routes; a material scope change needs reapproval.

1. **Read the input.** Extract: industry/brand, any approved `businessUnits`, the business problem, the end
   user of the agent, and any named data or systems.
   Before fixing the scenario, apply the
   [CSV-only company identity rules](../az-consolidated/SKILL.md#fictitious-company-identity---csv-only).
   Preserve the fictional company supplied in the intake or approved reference.
   Use `fictitious_company_names.csv` only for additional identities.
   Record the exact name, domain, derived slug, and input or catalog provenance in the
   requirements and package contract, then reuse them in all four deliverables.
2. **Fix the scenario.** Write one 2–3 sentence scenario the whole hack hangs
   off. Every challenge must advance that same agent — never switch scenarios
   mid-hack. Preserve the approved unit-specific personas and handoffs; Generic
   is a typical industry workflow without unit targeting, not all units.
3. **Define the solution boundary.** Reuse the approved fully built coach Foundry
   resources (account, project, model deployment, agent, connections, tools,
   evaluation and identity/RBAC where applicable), the supporting Azure
   resources, and the resources assigned to learners in the confirmed
   [learner and coach provisioning inventory](
   ../hack-builder-workflow/SKILL.md#learner-and-coach-provisioning-inventory).
   Privately classify every dependency as preprovided, learner-built or coach-only.
   Supply required support apps and test-data tooling by default unless their creation is an explicit instructed task.
   Show the provided starting environment publicly without revealing completed agent exercises or coach answers.
   Do not preserve unrelated reference resources merely because they are not Foundry resources.
4. **Inventory supporting artifacts.** Create scenario-root `nextsteps.MD`
   from the Skillable template. Name exact files, schemas, synthetic content,
   package paths, Azure targets, creation and installation methods, identity,
   ownership, and acceptance tests. Classify runtime dependencies as
   `deployment-critical`.
   Apply the
   [CSV-only people identity rules](../az-consolidated/SKILL.md#fictitious-people-identity---csv-only).
   Preserve supplied synthetic people and their provenance; use the repository
   `fictitious_people_names.csv` for additional identities, recording mappings.
   Reuse exact approved names in datasets,
   knowledge documents, tool fixtures, evaluations, and challenge narratives;
   never invent people as part of synthetic-data generation.
5. **Map to the time budget.** Complete the core in Challenges 0–2 and combine
   the last two optional increments in Challenge 3. Use synthetic data when needed.
6. **Read the Skillable contract** in
   `.github/skills/skillable-lod-authoring/SKILL.md` and select its canonical
   industry slug.
7. **Write each challenge** using
   `.github/skills/skillable-lod-authoring/assets/challenge-page.template.md`
   as the section order and frontmatter contract.
8. **Apply the style rules** in
   `.github/instructions/hack-authoring.instructions.md`.
9. **Emit four file sets** under `packages/`: `coach/`, `participant/`,
   `hack/`, and `coach-guide/`.
10. **Fulfill deployment artifacts.** Create and package every
   deployment-critical entry, wire idempotent load or installation hooks, and
   update its `nextsteps.MD` status to `packaged`.
11. **Create Finale** from the Skillable Finale template. Map every challenge's
   coach notes in the coach source, which becomes public in the final repository.
12. **Self-check** against the checklist below before delivering. Validate both
   deployable projects locally and stop at **packages validated; event not deployed**.
   Only a separate explicit event request lets the scenario orchestrator execute
   deployment skills for real coach/team acceptance.

## Output file layout

```text
generated-scenarios/<project>/
├─ nextsteps.MD               # Detailed supporting-artifact plan
└─ packages/
   ├─ coach/                     # Complete deployable solution
   ├─ participant/               # Minimum learner starter, no completed solution
   ├─ hack/                      # Public GitHub-ready participant content
   │  ├─ README.md
   │  ├─ index.md
   │  ├─ _config.yml
   │  ├─ _build.yml
   │  ├─ resources.md
   │  ├─ Allfiles/
   │  └─ Instructions/<industry-slug>/
   │     ├─ 00-secure-foundation.md
   │     ├─ 01-build-the-agent.md
   │     ├─ 02-ground-it.md
   │     └─ 03-bonus-tools-and-hardening.md
   └─ coach-guide/               # Coach documentation
      ├─ README.md
      ├─ index.md
      ├─ _config.yml
      ├─ _build.yml
      ├─ resources.md
      ├─ Allfiles/
      ├─ solution-overview.md
      ├─ deployment-guide.md
      └─ Instructions/<industry-slug>/
         ├─ 00-secure-foundation.md
         ├─ 01-build-the-agent.md
         ├─ 02-ground-it.md
         ├─ 03-bonus-tools-and-hardening.md
         └─ 99-finale.md          # Coach notes for every challenge
```

## Hard rules

- **Never invent** Azure service names, model names, SKUs, quota numbers, or
  doc URLs. Use only models and features confirmed available in Foundry; if
  unsure, write `[verify model availability]` rather than guessing.
- **No credentials, no tenant details, no customer data** in any generated
  content. Prefer Managed Identity / `DefaultAzureCredential` / Key Vault in
  every code sample. The one required exception to "nothing to sign in with" is the
  app sign-in: keep an explicit sign-in step (address, username, where the deployed
  lab shows that deployment's password) in the learner and coach instructions,
  never the password itself. The repository is always public and learners are never
  given its URL.
- **Every challenge is independently gradable** — a team that fails Challenge 2
  can still attempt Challenge 3 with a documented fallback.
- **Build an MVP before extensions** — Challenge 1 must produce a useful
   end-to-end response before grounding, tools, evaluation, or polish.
- **Security is progressive, not postponed** — identity, RBAC, and secret safety
   are foundation requirements; optional Bonus 2 verifies and tightens them.
- **Add one capability at a time** — grounding and tools extend the working MVP
   and each challenge includes a regression check.
- **No challenge exceeds 40 minutes.** If a challenge needs more, split it.
- Code snippets stay under ~15 lines. Longer code belongs in the starter kit,
  not the challenge text.
- The challenger and coach roots use the same canonical industry
   slug from the Skillable authoring skill.
- Finale is mandatory in the coach root, prohibited in the
   learner root, and excluded from challenge hash parity only because it is a
   distinct coach-facing page.
- Keep `nextsteps.MD` at the scenario root with its exact filename. Do not copy
   it into a learner or coach documentation root.
- Every deployment-critical artifact must exist at all listed package paths
   before deployment handoff. Optional release enrichment may remain planned
   only when no challenge or deployed acceptance path depends on it.
- Package validation does not deploy an event. Only a separate explicit event
   request authorizes coach/team `azd up` and Azure acceptance testing.
- Challenger pages specify observable goals and constraints, not the completed
   architecture or prescriptive solution steps. Coach Finale is publicly accessible.

## Pre-delivery checklist

- [ ] Challenge minutes sum to 150
- [ ] Scenario is identical across all challenges
- [ ] The coach solution is a complete, runnable Foundry-agent implementation,
   not only a challenge design
- [ ] The participant package contains only justified minimum prerequisites;
   omitted resources' dependencies, outputs, hooks and assignments are removed
- [ ] Hacker file set contains no coach answers, secrets, environment state,
   tenant details, subscription IDs, deployed endpoints, or local paths
- [ ] Coach guide documents the complete solution and deployment process
- [ ] Coach challenge pages are fast tracks built from the hacker pages, not copies
- [ ] Both documentation roots contain the required Skillable/Jekyll root files
- [ ] Challenge pages use valid `lab` frontmatter beneath the selected industry
   folder in `Instructions`
- [ ] Coach `99-finale.md` maps team completion checks and notes to every page
- [ ] Public learner content contains no Finale page or coach notes
- [ ] Scenario-root `nextsteps.MD` inventories all supporting artifacts with
   exact files, schemas, fake-data constraints, Azure targets, package paths,
   creation, installation, identity, validation, acceptance, and ownership
- [ ] Every deployment-critical artifact is packaged and wired to an
   idempotent load or installation path
- [ ] Package validation and optional event-deployment status are reported separately
- [ ] Challenge 0 identifies the minimum starter and what learners must build
- [ ] Challenge 0 proves model access with identity and RBAC but no pasted keys
- [ ] Challenge 1 reaches a minimal viable end-to-end response before refinement
- [ ] Challenge 2 and both optional bonus steps preserve and retest prior behavior
- [ ] Optional Bonus 2 hardens the accumulated solution instead of redesigning it
- [ ] Coach and participant deployment instructions use distinct azd
   environment names and distinct resource groups
- [ ] Each challenge has: time badge, goal, why-it-matters, steps, success
      criteria, hints (collapsed), stretch goal
- [ ] Both a portal path and an SDK path in every build challenge
- [ ] Success criteria are observable ("the agent cites the PDF"), not vague
      ("the agent works well")
- [ ] No secrets, no fabricated links, no confidential content
- [ ] Headings, prose and navigation have no decorative emoji; functional badges,
      checkboxes and callouts match the style guide

## References

- `.github/instructions/hack-authoring.instructions.md` — authoring style and
   public-content rules
- `.github/skills/skillable-lod-authoring/SKILL.md` — GitHub, industry folder,
   frontmatter, Finale, and validation contract
- `.github/skills/skillable-lod-authoring/assets/challenge-page.template.md` —
   exact challenge page skeleton
- `.github/skills/skillable-lod-authoring/assets/finale-page.template.md` —
   exact coach Finale skeleton
- `.github/skills/skillable-lod-authoring/assets/nextsteps.template.MD` —
   scenario-level supporting-artifact and delivery plan
- `.github/skills/skillable-lod-authoring/references/scenario-artifact-inventory.md` —
   service-specific artifact detail and deployment rules
