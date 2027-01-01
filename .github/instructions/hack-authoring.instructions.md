---
description: "Post-approval Foundry hack authoring, minimum starters and learner/coach boundaries"
applyTo: "**/packages/hack/**/*.md, **/packages/coach-guide/**/*.md, **/08-hack-package-contract.md, **/nextsteps.MD"
---

# Hack authoring

First apply `.github/skills/hack-builder-workflow/SKILL.md`. A new "build a hack"
prompt builds the technical reference scenario first, not challenge content.
No hack plan or package is created until explicit scenario approval is recorded
and `scripts/hack_workflow.py check-approval` succeeds.

The hack composition agent executes authoring skills directly, without delegating
to other agents. Industry intake uses repository `microsoft_industry_verticals.csv`,
but Skillable currently supports eight slugs. An unsupported industry blocks
composition pending an explicit support-extension or scenario-revision decision;
never silently substitute another industry. In noninteractive jobs, persist and
return the exact required decision, then stop rather than guessing consent.

---

## Hack authoring defaults

Apply the [reusable support and creation contract](
../skills/hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Reuse common support and reviewed template/image evidence; package checks compile both IaC projects and
verify static omissions, inventory, sanitization and actual validators, not local app/unit/client/UI scenario tests.
Actual rollout acceptance remains required for every separately authorized destination.

When I ask for a hack, hackathon, challenge, lab, or workshop, assume:

- **Platform is always Microsoft Foundry / Azure AI Foundry.** Never propose
  another platform unless I explicitly name one.
- **The subject is always building AI agents** — instructions, grounding,
  tools/MCP, evaluation, multi-agent. Not model training, not data pipelines,
  not generic app dev.
- **Total length is always 3 hours**, structured as 10 min kickoff + 150 min of
  challenges + 20 min wrap-up and demos.
- Three core challenge pages complete the scenario; a fourth page contains two
  clearly optional bonus steps. Allocate 150 minutes across the pages and show the total.
- **Every build challenge offers two paths**: a Foundry portal (low-code) path
  first, and a Foundry SDK (code-first) path collapsed underneath.
- Invoke the `azure-foundry-hack-builder` skill for the actual writing — it
  carries the layout, style, and template.
- Apply `.github/skills/skillable-lod-authoring/SKILL.md` for the GitHub-ready
  repository shape, `lab` frontmatter, industry path, and coach guide.
- Create scenario-root `nextsteps.MD` from the Skillable template. Give every
  supporting artifact an exact filename, detailed schema or structure,
  synthetic-data rules, package destinations, Azure target, creation and
  installation work, tests, owner, classification, and status.

## Non-negotiables in anything hack-related

- Never invent Azure service names, model names, quota figures, or doc URLs.
  Write `[verify]` instead of guessing.
- Never include keys, connection strings, subscription IDs, tenant IDs, endpoints,
  or customer/PII data — in prose, code, or screenshots. Auth examples use
  Managed Identity or `DefaultAzureCredential`.
- Assume the output may land in a public repo. General-level content only.
- Every challenge needs a fallback so a team that fails it can still start the
  next one.
- Every runtime artifact must be `packaged` before deployment. Optional
  follow-up artifacts may remain planned only when no required challenge or
  acceptance path depends on them.
- Package authoring ends at local validation. Coach/team event deployment and
  Azure testing require a separate explicit rollout request.
- As the final authoring step, create the public-ready `packages/Skillable Repository/`.
  Follow `.github/skills/skillable-lod-authoring/references/skillable-deployment-package.md`.
  Include independent challenger and coach deployment assets and separate instruction folders.
  Coach materials in this repository are public. Keep secrets and private operational evidence out.
- Parameterize coach/participant regions: templates take `region` and `Deploy.ps1` asks for `-Region`, refusing
  blocked regions. Never hardcode or default to the reference-validation region. Do not copy its subscription,
  tenant, `.azure` or quota/access evidence.
  Document fresh destination-subscription regional/model/SKU checks for actual event rollout.
- Use the confirmed [learner and coach provisioning inventory](
  ../skills/hack-builder-workflow/SKILL.md#learner-and-coach-provisioning-inventory).
  State what is created for each audience and what learners must build.
  Preprovide required support apps, test-data tooling, fixtures, access and setup unless building them is an explicit
  learner task with usable instructions, time, checkpoint and fallback. No instructions means a required data-test app
  is supplied by the builder, not silently assigned to learners.
  Follow policy ownership; do not retain all non-Foundry infrastructure or complete assigned agent exercises by default.
- Learners decide what components/resources to build. Public content supplies
  outcomes, constraints, optional portal/SDK routes and progressive hints;
  detailed solution architecture and answers belong in the coach guide, which is publicly accessible.

## Default output shape

Apply [setup versus hack architecture](
../skills/hack-builder-workflow/SKILL.md#setup-architecture-versus-hack-architecture).
Keep the complete setup/operator architecture separate from the hack/learner architecture.
Do not copy the reference management VM, Bastion/VPN and administrative grants into the starter by default.
After approval, classify these as preprovided, learner-built or coach-only in the private resource matrix.
Private administration access may be a challenge tied to the agent outcome, with a bounded time budget,
an early dependency checkpoint and a tested isolated fallback. Keep coach administration independent of learners.
Public goals test allowed private access, scoped data operations and expected outside-network denial;
the reference topology and exact recovery steps stay private. This does not authorize pre-approval authoring.

For sample-app access, follow the [local-account and Azure RBAC contract](
../skills/hack-builder-workflow/SKILL.md#sample-application-accounts-and-azure-resource-access).
Both participant and coach guides explain local sign-in, usernames, assigned roles and secure credential delivery.
The learner and coach instructions ALWAYS keep the app sign-in as an explicit step (address, username, and exactly
where the deployed lab shows that deployment's address and password), because the public repository's URL is never
given to learners and they need the sign-in in the deployed lab. Never replace it with "ask your facilitator".
Public guide templates use placeholders for the generated password; actual generated credentials belong in private,
gitignored deployment-specific participant and coach guide/access files. Never put coach credentials in participant output.
Never copy live reference passwords into packages or new deployments. No Entra admin consent is required for
sample sign-in; Azure resources retain managed identity and scoped runtime/deploying-admin RBAC.
These are authoring requirements, not authorization to deploy an event or create credentials during composition.

Deliver the learner and coach content as separate GitHub-ready roots, never as
one long chat response:

```text
generated-scenarios/<project>/
├── nextsteps.MD
└── packages/
    ├── hack/
    │   ├── README.md
    │   ├── index.md
    │   ├── _config.yml
    │   ├── _build.yml
    │   ├── resources.md
    │   ├── Allfiles/
    │   └── Instructions/<industry-slug>/00-..03-*.md
    └── coach-guide/
        ├── README.md
        ├── index.md
        ├── _config.yml
        ├── _build.yml
        ├── resources.md
        ├── Allfiles/
        └── Instructions/<industry-slug>/
            ├── 00-..03-*.md
            └── 99-finale.md
```

The four numbered coach challenge files are fast-track guides, not copies of the learner pages; follow the
[coach fast-track contract](../skills/skillable-lod-authoring/SKILL.md#coach-fast-track-pages).
Use prefixes `00-` through `03-`. `99-finale.md` contains the team completion checks
and coach notes and must not appear in `packages/hack/`; it is public in the final repository.

The final delivery is `packages/Skillable Repository/`. Verify both audience resource sets,
initialization scripts and instruction folders before recording package validation.

## Default writing style

- Apply the [shared challenge authoring standard](
  ../skills/hack-builder-workflow/references/challenge-authoring.md) to learner and coach content.
  Retain the Foundry-specific paths, templates and audience boundaries in this instruction.
- Preserve the approved industry and any supplied `businessUnits` across personas,
  challenge stories, data, evidence and private coach notes. Generic is a typical
  industry workflow with no unit targeting, not every business unit. Unspecified units need no selection.
- Use plain headings, prose and navigation without decorative emoji. Preserve
  functional time/difficulty badges, Markdown checkboxes and alert callouts.
- Second person, imperative, present tense. Sentence case headings.
- Front-load the outcome: the first three lines say what will be working at the end.
- Tables for parallel attributes, numbered steps for sequence, bullets for options.
- Max 6 steps per challenge; max 3 lines per paragraph.
- Success criteria are observable and checkable in under a minute — never
  "works correctly" or "good quality".
- Hints are always collapsed in `<details>`, in three escalating levels.

## Ask me only when

- The prompt names no industry, scenario, or end user and the current project
  provides none. Do not search unrelated personal email, Teams, or files.
- I ask for something outside Foundry agents — confirm before switching platform.

Otherwise draft it and mark gaps with visible `[placeholders]`.
