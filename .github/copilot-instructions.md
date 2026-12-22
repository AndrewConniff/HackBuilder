# FBC Builder - Copilot instructions

## Mandatory resource policy

Every hack and reference must follow the [allowed-resource policy](
skills/hack-builder-workflow/references/allowed-azure-resources.md), including exact types,
SKUs, caps, ownership and unresolved decisions. Read it before scoping or proposing resources.
It takes precedence over service selections and older examples/defaults in these customizations.
A hack prompt, manifest, reuse source or deployment approval cannot override it or authorize a policy edit.
Only an explicit request to maintain this agentic solution's policy may change it.
Do not silently substitute services or weaken security to pass; report the incompatible requirement.

## Entry point and workflow

When a technical user asks to **build an Azure/Foundry hack**, use
`az-01-conductor` as the scenario orchestrator and read
[the canonical workflow](skills/hack-builder-workflow/SKILL.md).
An intake confirmed as M365-only with **Not Applicable** uses `m365-challenge-builder` instead.

1. Build the Foundry-oriented story and complete technical reference scenario:
   requirements, architecture, diagrams, Bicep, real application, Azure
   deployment, runtime tests and demo guide.
1. Present the working scenario and **wait for explicit user approval** of its
   suitability for the hack. Deployment consent is not scenario approval.
1. Only after recorded approval, a separate `HackCreator Agent` composition
   context derives the minimum participant starter, challenges, learner guide
   and private coach package. Validate locally.
1. Deploy a coach/team event only on a **separate explicit request**.

Each agent executes all of its phase's work directly through skills; no specialist
delegation, agent fanout or nested orchestrator. The scenario process must not
auto-start composition. Never create a package plan before approval.
Existing packages and selected services are not authorization.

For an explicitly requested Microsoft 365 Copilot agents version or M365 fallback
from the shared intake brief, use `m365-challenge-builder`. It checks platform fit
first and writes to `generated-scenarios\<projectSlug>\m365-fallback\`. This is a
separate M365 path, not an Azure workflow phase: every build creates a learner
pack for a learner repository and a coach pack for a private coach repository,
separate from the Azure deployment repository. Do not push either pack or deploy
Azure resources without a separate explicit request. Plain Azure/Foundry hack
requests remain with `az-01-conductor`.

## Customization ownership

- Product branding is FBC Builder. Stable agent names, canonical skill folder
  identifiers, executable script names and environment variables remain compatibility APIs.
- `.github/agents/*.agent.md`: three canonical contexts: Azure/Foundry scenario
  orchestrator (`az-01-conductor`), approved-reference composition (`HackCreator Agent`),
  and the separate M365 fallback builder (`m365-challenge-builder`). All have
  `agents: []` and no delegation tools.
- `.github/skills/*/SKILL.md`: canonical reusable skills.
- `.agents/skills/`: manual compatibility launchers and scenario prompts only;
  no duplicate orchestration or implementation rules.
- `.github/instructions/*.instructions.md`: file-scoped standards.
- `AGENTS.md`: repository conventions and validation commands.
- `AGENTSEXPLAINED.md`: inventory, discovery rules and measured execution findings.

Descriptions enable discovery; a file's presence does not prove invocation.
Use dated session evidence to distinguish discoverable from actually used.
Do not assume missing skill files, policy files or npm scripts exist.

## Local visualization portal and VS Code execution

The lightweight LOCAL web portal collects prompt, validated project slug,
industry, `businessUnits`, services and WAF priorities. It saves the brief and opens the real interactive
VS Code custom agent using `code chat --mode`. The portal displays status and serves files/ZIP exports.
It never launches Copilot CLI workers, schedules stages or executes deployments.
Optional System diagnostics check local tools and already-authenticated CLI identity metadata on explicit request;
they never install software, sign in, retain tokens, grant cloud consent or change shared defaults.
This is tooling, not an Azure-hosted learner/progress app or a sandbox.

Interactive VS Code invocation of `az-01-conductor` automatically opens the
local portal using its scoped startup hook and `scripts\start_portal.py`.
The helper starts or reuses a healthy local server; it does not start a scenario.
For hosts without scoped-hook execution, the agent runs the helper once as its
first interactive action. For a portal handoff the browser is already open; proceed directly.

For Azure/Foundry work, use `generated-scenarios\{projectSlug}` and perform the
existing skill flow in the real VS Code session.
Handle actual permissions and the architecture/deployment approval in chat; no duplicate portal checkpoints.
The agent writes display-only progress using `scripts\portal_status.py`.
Old portal worker state/decision cards are historical, not instructions for new VS Code execution.
Ensure any legacy worker has stopped before editing the same scenario.
After runtime proof obtain explicit suitability approval in chat and record the reviewed fingerprint.
The portal checks approval before opening HackCreator, never records it or starts composition automatically.

Intake requires an explicit resource-policy/build-route choice and confirmation.
Azure/Foundry requests use the **Frontier Build Challenge (FBC) Azure Resource Policy**.
Every FBC request also requires an M365 fallback, started with its button either after brief confirmation
or after Skillable package validation as selected in intake; polling never launches it.
M365-only requests with no Azure resources or deployment use **Not Applicable**, list the M365 tools,
and open `m365-challenge-builder` directly. That route creates no Azure reference or Skillable package.
Policy IDs and canonical list/constraint paths are registered in `portal\resource-policy-profiles.json`.

Industry intake is repository `microsoft_industry_verticals.csv`; Skillable supports
eight industry slugs. Unsupported industries block composition pending an
explicit support-extension or revised/reapproved scenario decision; never silently
map them to another industry.

Apply the workflow's business-unit and reuse catalog contract. Generic is exclusive
of specific units and means a typical industry workflow with no unit targeting.
Carry scope through requirements, personas, application/data and learner/coach content.
Catalog discovery is read-only; agents curate `scenario-manifest.json` through
`python scripts\scenario_catalog.py refresh generated-scenarios\<slug> --metadata <JSON>`.
Inferred metadata stays visibly `needs-review` until curated. Reuse source architecture
as read-only guidance; regenerate business app/data for the target industry and units,
refresh technical evidence, and obtain new design confirmation, validation and approval.
Never inherit source deployment state, secrets, scopes, approvals, packages or runtime success.
Source selection is not consent. Use plain headings/prose/navigation without decorative emoji;
retain functional badges, checkboxes and callouts.

## Technical constraints

- Read `.github/instructions/az-foundry.instructions.md` for current Foundry
  resources, direct child projects, live model/region evidence and acceptance.
- Read `.github/skills/az-consolidated/SKILL.md` for shared defaults, AVM,
  synthetic identity provenance and templates.
- Confirm Azure CLI and azd use the user's selected account, subscription and
  tenant. If a local default-account instruction exists, honor it. If absent,
  ask for target confirmation; never invent a subscription or fail by repeatedly
  reading a nonexistent file.
- Use managed identity, real agent invocation and explicit errors; no mock
  success. A provisioned resource or homepage is not a working scenario.
- Inherit configured model preferences; do not hard-code model names in agents.
- Use GitHub CLI for GitHub operations; publishing is always user-invoked.
