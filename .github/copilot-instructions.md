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

1. Build the Foundry-oriented story and complete technical reference scenario:
   requirements, architecture, diagrams, Bicep, real application, Azure
   deployment, runtime tests and demo guide.
1. Present the working scenario and **wait for explicit user approval** of its
   suitability for the hack. Deployment consent is not scenario approval.
1. Only after actual recorded suitability approval, automatically delegate serial `HackCreator Agent`
   composition tasks in the same orchestrator conversation to derive the minimum starter, challenges,
   learner guide and private coach package. Validate locally; manual HackCreator remains supported.
1. Proactively offer GitHub publication after validation; obtain the exact destination/scope decision before writes.
1. Deploy a coach/team event only on a **separate explicit request**.

By default the conductor runs the [fast build](agents/az-01-conductor.agent.md#fast-build-default) itself
with no specialist handoffs (target under 90 minutes); the delegated steps above and below apply only on request.

When delegation is requested, the conductor alone delegates using Copilot-native `task` under the
[delegation contract](skills/hack-builder-workflow/references/delegation-contract.md).
Specialists use existing skills with no nested delegation, conductor or CLI workers.
Exactly three normal approval gates: Azure deployment scope, functional scenario suitability and GitHub publication.
No routine brief, architecture or challenge approvals for complete imported input.
Genuine missing requirements, policy conflicts and permissions still stop affected work.
Before actual suitability approval create drafts only (`packages-draft`, see the
[parallel build](skills/hack-builder-workflow/references/parallel-build.md)); never create a package plan or a package.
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
- `.github/agents/*.agent.md`: one user-facing conductor, seven hidden specialists (`az-02` through `az-08`)
  and `HackCreator Agent` with manual compatibility visibility, plus the independent
  user-invocable `m365-challenge-builder`.
  Only conductor has native `task` and startup/status hooks.
  No model pins or nested delegation. `agents` allowlists are Local-only, not Copilot security boundaries.
- `.github/skills/*/SKILL.md`: canonical reusable skills.
- `.agents/skills/`: manual compatibility launchers and scenario prompts only;
  no duplicate orchestration or implementation rules.
- `.github/instructions/*.instructions.md`: file-scoped standards.
- `AGENTS.md`: repository conventions and validation commands.
- `AGENTSEXPLAINED.md`: inventory, discovery rules and measured execution findings.

Apply the [builder-owned data-pack contract](skills/hack-builder-workflow/SKILL.md#builder-owned-data-packs).
"Supplied data pack" always means FBC Builder supplies it. Preserve actual imports and author missing
synthetic files, mappings, history, held-back/protected cases, scoring keys and loaders through the normal owners.
Do not ask the user to create a missing synthetic pack; label generated provenance and retain release/security guards.

Descriptions enable discovery; a file's presence does not prove invocation.
Use dated session evidence to distinguish discoverable from actually used.
Do not assume missing skill files, policy files or npm scripts exist.

## Local visualization portal and VS Code execution

The lightweight LOCAL web portal imports an input folder or ZIP into a new scenario workspace.
The entered scenario name determines the project slug; the agent reads the imported requirements and
synthetic data. It opens the real interactive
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

For Azure/Foundry work, use `generated-scenarios\{projectSlug}` and perform the existing skill flow
in the real VS Code session.
Handle actual permissions and the deployment scope approval in chat; no duplicate portal checkpoints.
Only the conductor writes workflow/progress through `scripts\agent_workflow.py` and `scripts\portal_status.py`.
It serializes shared files/results and follows requirements -> architecture -> diagrams -> bicep/application ->
local-validation -> authorized deployment -> live-validation. Parallel bicep/app work requires disjoint ownership.
Old portal worker state/decision cards are historical, not instructions for new VS Code execution.
Ensure any legacy worker has stopped before editing the same scenario.
After runtime proof obtain explicit suitability approval in chat and record the reviewed fingerprint.
The conductor starts composition automatically after actual approval. The portal only displays and relays explicit
review-bound decisions; polling is read-only and never executes tasks or cloud commands.

The portal's **Type of hack** field, or the intake pack's `targetPlatform`, routes FBC scenarios to the Azure
agent and M365 Copilot packs to the M365 builder. Other hack types are blocked until instructions are added.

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
as read-only guidance; adapt the app to the imported target data and scope,
refresh technical evidence, complete fresh design and obtain deployment scope approval, validation and suitability.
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
- Use GitHub CLI for GitHub operations; publication requires the actual exact-scope user decision.
- Local structural tests do not prove native agent invocation, Azure/GitHub operations or model compliance;
  retain dated real execution evidence.
