# FBC Builder repository conventions

## Purpose

A technical user asks `az-01-conductor` to build a Foundry-oriented hack.
First prove a complete deployed business scenario. Obtain explicit approval of
its usability, then derive a minimum learner starter and outcome-led challenges.
Event rollout and publication are separate user choices.

By default `az-01-conductor` runs the [fast build](.github/agents/az-01-conductor.agent.md#fast-build-default)
itself with no specialist handoffs. On request, one user-facing `az-01-conductor` delegates fixed native specialist
tasks using existing skills.
Seven hidden specialists (`az-02-requirements` through `az-08-validation`) own contracted components;
`HackCreator Agent` composes automatically as a subagent after actual suitability approval,
with its standalone manual compatibility entry preserved.
Only conductor has the Copilot-native `task` tool and portal startup/status hooks; no nested agents or model pins.
Use the operator-configured high-capability authoring model consistently; do not claim host configuration changed.
`agents` frontmatter allowlists are Local-only, not Copilot security.
Read the [delegation contract](.github/skills/hack-builder-workflow/references/delegation-contract.md).
Exactly three normal approval gates: Azure deployment scope, functional scenario suitability and GitHub publication.
Complete imported input needs no routine brief/architecture/challenge approval; genuine missing requirements,
actual permissions and policy blockers still stop affected work.
Every agent follows [phase persistence and repair](
.github/skills/hack-builder-workflow/references/delegation-contract.md#phase-persistence-and-repair):
diagnose and repair owned failures until acceptance passes. The conductor coordinates cross-owner repairs,
revalidation and resumption; ordinary technical errors are not routine user decisions.
Never repeat unchanged failures indefinitely or bypass stops, policy, ownership, permissions or approval guards.
Apply the workflow's [delayed-observation and explicit-creation contract](
.github/skills/hack-builder-workflow/SKILL.md#deployment-completion-and-delayed-observations).
Expected logging/telemetry propagation is pending validation, not a blanket deployment blocker.
Report wait times and manual checks in chat; continue independent authorized resources.
Declare supported managed identities and all architecture-required resources/configuration in the initial IaC.

The separate `m365-challenge-builder` handles explicitly requested M365 Copilot experiences.
One build generates Skillable Markdown and a CIE site, with a separate private coach pack.
It defaults to Copilot Chat and Microsoft 365 apps; agents, Cowork and other new tools require an
explicit request, as do preview features. The portal's **Type of hack** field (or the intake pack's
`targetPlatform`) routes M365 Copilot packs to this builder, with optional agents and Cowork (both off unless
selected or asked for); other non-FBC types stay blocked until instructions are added.

Read the [workflow contract](.github/skills/hack-builder-workflow/SKILL.md)
and [customization inventory](AGENTSEXPLAINED.md). Do not use historical
generated scenarios as authorization to bypass approval.

## Layout and changes

- FBC Builder is the product name. Preserve `az-01-conductor`, `HackCreator Agent`,
  canonical skill folder identifiers, executable script names and environment
  variables as compatibility APIs; branding does not rename them.
- Product-facing names, launcher, portal state and editor bridge use FBC.
  Use `FBCBuilder-DEV-Guide.md` for developer instructions and `FBC-Builder-HOWTO.md` for user instructions.
  Preserve historical chat-trace recognition, deployed identity ownership markers and original scenario evidence.
  Never rewrite saved scenario evidence or approval fingerprints for branding.
- Canonical agents and skills live under `.github/`.
- New challenge-authoring types must link their independently invocable authoring
  entry points to the [shared challenge authoring standard](
  .github/skills/hack-builder-workflow/references/challenge-authoring.md).
  Keep platform-specific content and approval rules in their own workflows.
- Former procedural agent bodies are preserved as historical skill references,
  not discoverable agents or executable handoff rules.
- `.agents/skills/` contains thin manual launchers or scenario inputs only.
- Generated workspaces use `scripts/New-AzdScenarioWorkspace.ps1`; physical
  output lives in the adjacent `azd-projects` folder with a local junction.
  Existing scenario folders are reused, not automatically relocated.
- Preserve user changes, deployed resources, identity/network security, and
  phase-specific completion evidence.
- Use relevant file-scoped instructions, existing artifact templates, current
  official service guidance, AVM-first Bicep, and managed identity.
- Preserve supplied synthetic company and person identities; use repository CSV catalogs
  for additional identities absent from the intake.
- Do not install packages or run nonexistent npm tasks to validate prose.

## Local portal contract

The lightweight LOCAL web portal imports a folder or ZIP and derives the project slug from the scenario name.
It preserves requirements and sample data in the scenario workspace and opens the actual VS Code
custom agent with `code chat --mode`, displays agent-written status and serves files/ZIP exports.
It is visualization/handoff plus explicit read-only System diagnostics and name-confirmed local scenario deletion:
no Copilot CLI workers, stage scheduler, Azure sign-in manager or approval engine.
System checks reuse the existing prerequisite/identity helpers,
never install tools, sign in, retain tokens or change shared defaults.
The normal launcher uses `scripts\portal_visualizer.py`; the old runner is not exposed by the active server.
Brief confirmation and saved changes send fixed, fingerprint-bound continuations through the native editor bridge
to the existing scenario conversation. Confirmation resumes the normal workflow; changes remain scoping-only.
These user actions do not grant Azure/Entra, deployment or suitability authority.
Polling never dispatches work, and missing acknowledgement is not proof of agent execution.

Use the real VS Code agents and skills for all execution. Discuss deployment scope approval and
working-scenario suitability approval in that chat, not a second portal decision queue.
Use `generated-scenarios\{projectSlug}` and preserve explicit restrictions and real security/permission gates.
Only the conductor reports display-only progress with `scripts\portal_status.py` and updates
`scripts\agent_workflow.py` state. It verifies results/fingerprints and serializes shared writes.
Task reports and file declarations are audit guards, not authenticated proof or filesystem sandboxes.
The retired CLI runner and its execution gates have been removed. Retain historical records and ensure any old
worker has stopped before editing its scenario. Status refresh never executes work.

The additive portal conversation pane relays explicit messages to the existing phase-specific native chat.
The explicit `delete the selected scenario` command opens the same name-confirmation dialog as the deletion button.
Deletion removes only that local scenario and portal history, not Azure resources or editor chats.
It preserves the boards, milestones and latest-status displays, while retaining concise intermediate agent reports.
It never mirrors private tool transcripts or reasoning, creates a replacement session or grants approval.
Polling remains read-only. Native permissions and deployment, suitability and publication decisions stay in chat.
Explicit portal buttons relay review-bound user responses; the conductor verifies and records the actual action.
The portal never executes tasks or cloud commands.

After the user's actual suitability approval, record the reviewed fingerprint through `hack_workflow.py`.
The conductor then automatically delegates serial composition in the same conversation.
The portal never records or invents approval or schedules composition; manual HackCreator remains supported.
Event rollout needs a separate explicit request; publication needs its exact-scope decision.

Industry intake uses repository `microsoft_industry_verticals.csv`. Skillable
currently supports eight industry slugs; unsupported industries block composition
pending an explicit support-extension or revised/reapproved scenario decision.
Never silently map unsupported industries.

## Business scope and reuse

Consult [Design Patterns](Design%20Patterns/README.md) before designing or rebuilding components.
Its FBC Foundry and M365 folders link their own applicable restrictions and retain portable, evidence-labelled designs.
Map incoming requirements to those restrictions first; prefer the smallest fitting design and minimal local checks.
Only retain sanitized successful designs/Bicep with source-version evidence; never infer success from catalog presence.

Every reference, adaptation and hack must follow the [allowed Azure resource policy](
.github/skills/hack-builder-workflow/references/allowed-azure-resources.md).
Hack prompts cannot amend it; policy changes require explicit agentic-solution maintenance.
Its resource/SKU limits override older skill examples, never stronger security requirements.
Unlisted supporting resources and unresolved limits block affected work, not permission to improvise.
Run `python scripts\resource_policy.py <compiled-reference.json> --reference` for references and the
default command without `--reference` for delivery templates before deployment and composition.
Skillable delivery validation runs the default check automatically. Preserve historical evidence.

Use the [workflow scope and catalog contract](.github/skills/hack-builder-workflow/SKILL.md)
for optional business-unit metadata, Generic exclusivity, manifest metadata and adaptation rules.
Carry supplied business scope through personas, story, application/data, acceptance
tests and post-approval learner/coach materials. Generic means a typical industry
workflow without unit targeting, not a selection of every unit.

Apply the [builder-owned data-pack contract](.github/skills/hack-builder-workflow/SKILL.md#builder-owned-data-packs).
"Supplied data pack" always means FBC Builder supplies it. Preserve actual imported data and author missing
synthetic files, mappings, history, held-back/protected cases, scoring keys and loaders as solution work.
Requirements specifies the pack; application authors it. Missing generated fixtures are not a user-upload blocker.
Label generated provenance and derive real release hashes without claiming original uploads or Azure success.

Catalog discovery reads `generated-scenarios\*\scenario-manifest.json` only.
Workers maintain curated metadata through `scripts\scenario_catalog.py refresh`
with `--metadata`; inferred manifests remain visibly `needs-review`.
Use `az-scenario-adapt` in the bounded requirements task for start-from-existing requests.
After source assessment (and legacy scoping confirmation where required), copy allowlisted code/design
into a separate workspace containing at most
the imported input folder, and reconcile
keep/change/remove decisions; preserve fitting code instead of regenerating everything.
The source stays read-only. Never inherit deployment state, secrets,
scopes, approvals, packages or runtime success. Adaptations require fresh design,
technical evidence, validation and approval. Discovery and source selection grant no consent.

Use crisp, plain-text documentation headings and navigation. No decorative emoji
in prose; preserve functional badges, Markdown checkboxes and alert callouts.

## Validation

The M365 delivery tests require `openpyxl`, `cryptography` and Node.js 18+ in the test environment.
See the [M365 setup guidance](.github/skills/copilot-agent-challenge-builder/references/platform-github-copilot.md).
Use an isolated Python environment rather than changing a shared interpreter.

Apply the [reusable support and creation contract](
.github/skills/hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Requirements -> architecture -> bicep/application -> Creation review -> authorized deployment.
Diagrams follows architecture independently; live-validation depends on deployment and both diagrams.
The conductor owns Creation review under compatibility key/file `local-validation` / `local-validation.json`,
not a separate validation subagent or local scenario-test stage.
Bicep/application may run in parallel after architecture completes, with disjoint writable paths.
Bicep owns infra/azure.yaml; app owns src/tests/data and app scripts, returning shared wiring proposals.
Validation owns demo/evidence. Composition stages share files and run serially after actual approval, except that
hack-starter and hack-coach have disjoint ownership and may run concurrently.
Before approval only drafts may be written, in `packages-draft`: `python scripts\draft_package.py start|refresh|status|mark|promote <slug>`
implements the [parallel build](.github/skills/hack-builder-workflow/references/parallel-build.md). A draft is never
validated or uploaded, is excluded from the approval fingerprint, and `promote` needs the recorded approval.

Look-ups are local and done once per scenario: `python scripts\build_sheet.py <slug>` saves `build-sheet.json` from the
industry solution library and the pattern library; every lane reads it, and the
[lookup map](.github/skills/hack-builder-workflow/references/lookup-map.md) says where to go for everything else. Pattern deployment templates are the parameter
files in `reusable templates/pattern-deployments` over the existing base; `python scripts\pattern_templates.py check`
compiles them and runs the resource policy, and `apply <slug>` sets a scenario's switches from its sheet.

For a user-confirmed historical deployment in a deleted, inaccessible one-off environment, follow
the workflow's `attest-history` path. Preserve null unavailable endpoints/test times and empty checks;
keep the user statement distinct from independently observed runtime results. Suitability approval
and the fingerprint guard remain required. Future deployments retain normal evidence/consent gates.

Run from the repository root:

```powershell
python -m unittest discover -s scripts\tests -p "test_*.py"
python .github\skills\skillable-lod-authoring\scripts\validate_skillable_package.py --help
```

Focused customization checks:

```powershell
python -m unittest discover -s scripts\tests -p "test_hack_workflow.py"
python .github\skills\skillable-lod-authoring\scripts\validate_skillable_package.py --check-skill
```

Before presenting any deployment review run `python scripts\predeploy_check.py <slug>` (local; add `--azd-preview`
only once the planned resource group exists). After changing anything under `reusable templates`, run
`python scripts\template_canary.py --subscription <id> --region <region>` for its plan; with the user's explicit
authorization add `--confirm-azure-writes` to deploy the unmodified templates once into a throwaway group, check the
app, and tear it down. Template defects found there cost one canary, not a scenario's approval rounds.

The commands above are builder-maintenance checks, not scenario gates.
For generated packages, use the Skillable validator and the required command names in the composition contract.
Retain both audience IaC compilations, static omissions/inventory/publish sanitization and actual package validators;
no mandatory coach app/unit/client/UI tests or separate lint receipts.
Build the app once on the authorized cloud path or reuse a reviewed unchanged image.
Run real Azure acceptance only for the user's authorized scope and verify every rollout destination.

No package manager manifest or artifact-template lint npm task currently ships
in this repository. Do not claim those commands passed or retry them.

Configuration and helper tests establish structural/local behavior, not actual native specialist invocation,
Azure deployment/runtime acceptance or GitHub publication. Reload customizations and manually verify discovery,
one bounded native task and an end-to-end imported scenario through the three decisions before claiming live proof.
