# FBC Builder customization and execution map

## One workflow, three phases

Select **az-01-conductor** and ask "build me a hack for ...".
The [workflow contract](.github/skills/hack-builder-workflow/SKILL.md) is the
single authority for ordering, review, approval, resumption and completion.

| Phase | User receives | Exit condition |
| --- | --- | --- |
| A: reference | Story, architecture, IaC, app, deployment, tests, demo guide | Explicit suitability approval |
| B: hack authoring | Minimum starter, challenges, learner/coach guides | Local package validation |
| C: optional rollout | Isolated coach and numbered team environments | Separate request and live acceptance |

Deployment confirmation is not scenario approval. Package creation is not event
deployment consent. Missing state on an existing scenario means unreviewed,
not implicitly approved. The helper in
[`scripts/hack_workflow.py`](scripts/hack_workflow.py) fingerprints the reference
and rejects missing or stale approval before authoring.

## Canonical agents

All active definitions live in [`.github/agents/`](.github/agents/). The two
Azure workflow agents and the separate M365 builder are user-invocable, have
`agents: []`, expose no delegation tool, and inherit the host's configured model
preferences without pins.

| Stable agent name | Visible role and responsibility | Phase |
| --- | --- | --- |
| `az-01-conductor` | Scenario orchestrator: story through live demonstration | A; explicitly requested C |
| `HackCreator Agent` | Hack composition: approved reference to starter and materials | B only |
| `m365-challenge-builder` | Independent Copilot-first M365 experience with Skillable and CIE output | Separate M365 path |

The scenario orchestrator owns requirements, architecture, AVM-first Bicep, both
diagrams, application development, authorized deployment, runtime acceptance and
demonstration. The composition agent distills the minimum starter and authors
challenges, learner content and coach materials only after approval.
Each performs every procedure directly in its own context through skills.
There is no specialist fanout, deployment agent, nested conductor or automatic
cross-agent handoff. Scenario jobs stop at review; they never auto-start composition.

The M365 builder is independent of the Azure reference and Skillable composition
phases. It writes under `generated-scenarios/<slug>/m365-fallback/` and always
produces a learner pack for a learner repository plus a coach pack for a private
coach repository. The learner pack includes Skillable Markdown and a `CIE/` site;
the public coach checklist has no private codes or answers. It defaults to Copilot
Chat and Microsoft 365 apps, while agents, Cowork, other new tools and preview
features require an explicit request. Feature selection and M365 routing are not
yet available in the portal. Both repositories are separate from the Azure deployment
repository; neither pack is pushed without a separate explicit request.

Both authoring paths use the
[shared challenge authoring standard](.github/skills/hack-builder-workflow/references/challenge-authoring.md)
for core/bonus structure and clear learner and coach content. Platform-specific
formats, audience boundaries and existing checks remain in their respective skills.
The standard is applied during authoring; it adds no separate review gate.
New challenge-authoring entry points must link to and apply the same standard,
including skills that can be invoked without their associated agent.

Final composition also produces the public-ready `packages/Skillable Repository/`.
It contains separate challenger and coach deployment assets and instruction folders.
Coach guidance and solutions in this repository are public.
After validation, the composition agent offers GitHub publication and guides authentication and repository
selection; creation and publication require explicit confirmation.
The [delivery contract](.github/skills/skillable-lod-authoring/references/skillable-deployment-package.md)
and `scripts/skillable_delivery.py` define repository validation and the no-deployment boundary.

For explicitly requested delivery of an existing Skillable repository, the scenario orchestrator
follows the delivery contract without inventing a scenario, approval or deployment evidence.
The **Skillable Deploy** portal page previews external packages and hands publication review to
that context. The separate test-data button uses local ignored fixture files. Resource-policy and
public-content review still apply; delivery does not unlock composition or Azure deployment.

On **2026-10-22**, the former requirements, architecture, diagram, Bicep,
development, deployment, demonstration and contribution agent bodies were moved
into their owning skills' `references/historical-*.md`. These preserve technical
detail and original historical text; their old frontmatter/tool lists/roles/
first-action gates/handoffs are not active instructions. The old conductor body
is historical workflow evidence, not a runnable pipeline. Composition procedure
content lives in the authoring skill's `references/composition-procedure.md`.

## Skills: canonical procedures and resources

FBC Builder is the product name. `az-01-conductor`, `HackCreator Agent`,
canonical skill folder IDs, executable script names and environment variables
remain stable compatibility APIs; branding does not rename them.
See the [FBC Builder how-to guide](FBC-Builder-HOWTO.md) and
[FBCBuilder DEV Guide](FBCBuilder-DEV-Guide.md).

Canonical reusable knowledge lives under [`.github/skills/`](.github/skills/).
Discoverable skills use `<name>/SKILL.md`, with matching folder and skill names.
Discovery does not prove invocation: the host may load a skill on demand, or an
agent can explicitly read it. Reload customizations/start a new chat after changes.

| Skill | Role |
| --- | --- |
| `hack-builder-workflow` | Phase boundaries and approval; invoked for "build a hack" |
| `azure-foundry-hack-builder` | Post-approval challenge/content rules |
| `skillable-lod-authoring` | Page templates, industry catalog, coach Finale, repository validator |
| `az-consolidated` | Technical defaults, AVM, synthetic identity catalogs, diagram patterns |
| `az-scenario-requirements` | Story, industry, services and requirements evidence |
| `az-scenario-architecture` | Reference design, identity/data flows, SKUs and deployment evidence |
| `az-scenario-bicep` | Governance, AVM-first IaC, azd wiring and local validation |
| `az-azure-diagrams` | Architecture/runtime and standalone diagrams |
| `az-webapp-development` | .NET scaffolding and azd application wiring |
| `az-azure-deploy` | Deployment mechanics and recovery |
| `az-azure-validate` | Pre/post-deployment checks |
| `az-scenario-demonstration` | Business walkthrough, evidence and recovery runbook |
| `az-scenario-contribution` | Explicitly requested publication and registry PR via gh CLI |
| `az-multi-team-deployment` | Post-approval manifest planning and explicitly requested event rollout |

Former public skill names `azd-demo-builder`, `webapp-development`,
`azure-deploy` and `azure-validate` now match their existing canonical directory
names above. Explicit file references stay valid; use the new names for skill
invocation. The formerly loose `azure-foundry-hack-builder-SKILL.md` is now a
proper skill folder. Its former location was not a standard discoverable skill,
although HackCreator explicitly read it.

The `az-azure-artifacts` directory is a template library, **not** a discoverable
skill: it has no `SKILL.md`. `az-azure-diagrams` now has a concise discovery entry
that reuses the existing scripts/references. The application companion
`az-webapp-development/app-creation-SKILL.md` is explicitly read by the scenario
orchestrator, not a separately discoverable `app-creation` skill.

## Agentic pattern guidance

The portal hands imported requirements to `az-01-conductor` in the existing scenario conversation.
The requirements skill's adaptive prompt review generates scenario-specific follow-ups, not a fixed question bank.
It preserves original intake, records actual answers/refined scope in local `scoping.md` and stops for confirmation.
**Confirm brief** sends a fixed continuation to that same scenario conversation, resuming the normal workflow.
**Save changes** requests only a scoping revision and fresh review. Users do not write continuation prompts.
The native bridge retains the existing agent/model/permissions; polling never sends or retries work.
Normal build handoffs use the same gap review without forcing an interview for already complete briefs.
This adds no agent context, model API, background worker, consent grant or scenario approval.
Local tests can prove routing and boundaries; they cannot prove the quality of a live AI interview.

On 2026-10-22, the
[18-pattern business-scenario guide](.github/skills/az-scenario-requirements/references/agentic-patterns.md)
was added as a requirements-skill reference, not another discoverable skill or agent.
It uses the supplied PDF as background and official Microsoft guidance for technical boundaries.
Requirements, architecture templates, app development, validation and demonstration reference the same contract.
Post-approval composition preserves that behavior while keeping completed solution details private.

Industry and any supplied business scope drive pattern selection, tools, synthetic data and evidence.
Single-agent designs remain valid; multi-agent coordination needs a business justification.
The patterns describe the generated Foundry runtime, never implementation delegation or additional Copilot contexts.
Existing scenarios, catalog schemas, approval fingerprints and deployment permissions are not automatically changed.

Local regression checks establish reference wiring and preserved approval boundaries.
They do not prove a live scenario invoked a pattern or that every pattern is a native Foundry/low-code feature.
Future execution evidence must show actual supported SDK/hosting and correlated runtime success/failure results.
See also the [prerequisite setup](PREREQUISITES.md) for preparing the toolchain before workers start.

## Sample application development observations

On 2026-12-27, local checkpoints for the Contoso, Proseware and Lamna scenario chats
reported repeated application work around missing referenced fixtures, account/session setup,
Foundry initialization and app-to-deployment wiring. One earlier app had been reported complete
despite placeholder behavior and narrow tests; its status was subsequently corrected. The Proseware
checkpoint also recorded a .NET 11 template default being changed back to the required .NET 10 target.
These are reported observations, not comparable timing measurements or proof of a common root cause.

The [application skill](.github/skills/az-webapp-development/SKILL.md#proof-of-concept-delivery)
now scopes the smallest complete proof of concept, audits input references early, selects the framework
explicitly and implements a tested vertical slice before optional work. It retains the required security,
data boundaries, live acceptance and consent gates. Future timing and invocation evidence is needed
to establish whether these guidance changes improve execution.

## Scenario work tracking and stop checks

The scenario agent maintains coarse, scenario-scoped work reports through
[`scenario_work.py`](scripts/scenario_work.py), including dependencies, completion evidence and blocker owners.
The portal shows these reports without scheduling or authorizing work. A normal first stop check can include
reported dependency-ready candidates, but they may be stale and must be reconciled with actual evidence and the
latest user request. A new prompt can receive the same advisory candidates, prioritizing local work.
The portal summarizes the queue and identifies unresolved prerequisites, including reopened completion claims.
Interrupted stops and the host's second stop are never blocked by this continuation check.
The hook cannot guarantee continued execution or that the agent follows the reminder; approval and pause
boundaries always take precedence. Existing dated session observations are not proof that the updated hook ran.

On 2026-12-27, the Proseware session ended normally after reporting unfinished Bicep and application work as
`handed_off`; the stop hook emitted no reminder because that status was excluded from its continuation predicate.
The observed ending was not an Azure denial or timeout. The updated predicate includes pending and partial-stage
handoff reports, and reference reporting rejects new `handed_off` stage reports in favor of explicit pending work.
Focused regressions cover next-task dependencies, cancellation, second stops and passive portal display.
These local checks do not guarantee future host hook execution or model compliance.

## The colleague's `.agents/skills` directory

These files are **skills, not agents**. Both `.github/skills` and `.agents/skills`
are supported skill locations, and workspace settings now explicitly list both.
Previously the settings listed only `.github/skills`, but the test session
explicitly read `.agents/skills/run-conductor/SKILL.md` eight times. Both sources
therefore affected the run; presence/settings alone cannot establish precedence.

All seven alternate skills are manual-only (`disable-model-invocation: true`):

| Launcher | Canonical target |
| --- | --- |
| `run-conductor` | `az-01-conductor` and the workflow contract |
| `assess-architecture` | Load `az-scenario-architecture` directly |
| `generate-bicep` | Load `az-scenario-bicep` directly |
| `generate-webapp` | Load `az-webapp-development` directly |
| `generate-demoguide` | Load `az-scenario-demonstration` directly |
| `design-diagram` | Load `az-azure-diagrams` directly |
| `oilgas-field-ops-agent` | Oil/gas business input to `az-01-conductor` |

They now contain only routing and boundary reminders, not duplicate pipelines.
The original oil/gas scenario is preserved as a clearly marked
[historical input reference](.github/skills/hack-builder-workflow/references/oilgas-legacy-input.md),
not an active workflow.

## Local portal and industry boundary

Industry and optional `businessUnits` are independent intake dimensions. Preserve
supplied labels and historical IDs under the
[workflow scope contract](.github/skills/hack-builder-workflow/SKILL.md):
Generic means an industry workflow without unit targeting; missing units are not Generic. Scope flows into
requirements, personas, business story, app/data, tests and learner/coach content.

The portal's read-only catalog discovers
`generated-scenarios\*\scenario-manifest.json`, schema version 1. Workers curate
title, summary, industry, businessUnits, services, domains, reference-only
artifact paths and nullable `{scenarioId, manifestDigest}` source provenance via
`scripts\scenario_catalog.py refresh --metadata`. Inferred entries stay visibly
`needs-review` until curated. Discovery and source selection grant no consent.
Adaptations use source architecture as read-only guidance and regenerate target
business app/data, refresh technical evidence and require new design, validation
and approval. Never inherit source deployment state, secrets, scopes, approvals,
packages or runtime success.

The [local portal](portal/README.md) is now visualization only. From the repository root:

```powershell
python scripts\start_portal.py
```

The portal saves intake, opens the Azure scenario or composition VS Code agent
(`az-01-conductor` or `HackCreator Agent`),
reads `portal_status.py` JSON reports and displays/exports files.
All actual implementation, permissions, approvals and deployment happen in VS Code.
It has no Copilot CLI runner, stage scheduler, Azure setup pipeline or portal decision queue.
The retired runner code and dashboard have been removed; private state remains diagnostic history only.
No new timing or successful-agent-execution claim is inferred from this implementation change.

The portal does not yet offer M365 route selection or an M365 fallback handoff.
The separate M365 agent can be selected directly in VS Code for an explicit M365 request.

### Portal cleanup and retained evidence

On **2026-10-25**, the owner approved the VS Code handoff/visualization experience.
The former CLI runner, backend setup/repair pipeline, dashboard and runner-only tests
were removed. Copilot CLI and Python Playwright/Chromium are no longer baseline dependencies.
The local portal does not install browsers or inherit CLI-worker filesystem trust.

The October 22 launcher test established startup/reuse and the fallback helper,
not reliable scoped-hook execution. Keep the interactive fallback and workspace-trust boundary.
Historical authorizations and diagnostic records remain private and readable for continuity;
removing the old implementation neither revokes consent nor grants new authority.
Current execution is documented in the [portal guide](portal/README.md), not a second historical runbook.

The intake catalog is repository `microsoft_industry_verticals.csv`. Skillable
currently supports eight slugs: `financial-services`, `healthcare`, `manufacturing`,
`retail`, `energy-oil-gas`, `government-public-sector`, `hospitality-travel` and
`media-communications`. Unsupported selections
block composition pending an explicit support-extension or revised/reapproved
scenario decision. Never silently map another industry.

## Instructions: discovery versus explicit reading

| Surface | Activation and ownership |
| --- | --- |
| `AGENTS.md` | Repository-wide conventions in hosts that support it |
| `.github/copilot-instructions.md` | Copilot repository defaults and entry-point routing |
| `az-agent-research-first.instructions.md` | Matching agent/skill/scenario Markdown; bounded evidence reuse |
| `az-foundry.instructions.md` | Matching Azure/agent artifacts; current resource model and phase-specific acceptance |
| `hack-authoring.instructions.md` | Package/contract/inventory content; also explicitly read by authoring |
| [Skillable ARM instructions][skillable-arm-instructions] | ARM/delivery files; explicit delivery-contract reading |
| `az-markdown.instructions.md` | Markdown style and template requirements |
| Bicep, .NET, PowerShell, Python instructions | Their matching file types |
| `az-code-commenting.instructions.md` | Cross-cutting comment guidance |
| `az-azure-artifacts.instructions.md` | Generated artifact template headings |
| `style-guide.md` | Explicit authoring reference, not an automatically applied instruction file |

[skillable-arm-instructions]: .github/instructions/skillable-arm.instructions.md

The former `hack-authoring-instructions.md` was a personal-instruction note
without discovery metadata. It now has scoped frontmatter and the conventional
`.instructions.md` suffix. It no longer directs agents to search personal mail
or Teams for missing scenario context.

Earlier guidance referenced nonexistent `AGENTS.md`, default-account/policy
instruction files, Microsoft-docs/code-reference skills and npm lint commands.
The repository guide now exists. Active workflow agents use available official
documentation/metadata tools and confirmed Azure targets instead of retrying
missing resources. A locally supplied default-account rule is still honored;
its absence requires explicit target confirmation, not an invented account.

## Evidence from the October 21 test

Source: the local retail test session starting **2026-10-21 15:44:29 UTC**,
with activity through **2026-10-22 04:39:44 UTC**. Debug-export logs were not
present in the checked VS Code log directories; the findings below use the
session's persisted event history. This is one test, not a performance benchmark.
No private prompts, resource identifiers, deployed URLs or credentials are
copied here.

Observed invocations included the conductor, Validations, HackCreator plan,
Architect and several general-purpose implementation/deployment/repair agents.
The log explicitly recorded loading the old-name skills `azure-deploy` (9),
`az-multi-team-deployment` (6), `azd-demo-builder` (4), `azure-validate` (4),
`skillable-lod-authoring` (2) and `webapp-development` (1).
Those counts do not include every explicit file read. The event history does
not independently prove every scoped instruction was injected.

Explicit read attempts also show the effective cross-cutting context:
consolidated skill (26), Markdown instructions (23), Foundry instructions (18),
research instructions (13), artifact instructions (13), and Bicep instructions
(12). The missing default-account instruction was requested six times.
These are attempted file reads, not counts of successful instruction injection.

| Observation | Measured evidence | Change |
| --- | --- | --- |
| Broad run | About 12h55 elapsed, including pauses/resumes | Separate phase time from waits |
| User-response waits | 8 forms; 175.5 min total; longest 137.9 min | Keep gates; exclude waits from compute |
| Early hack planning | About 14m22 across two plan workers before architecture | No pre-approval HackCreator |
| Requirements repeats | About 29m35 across validation and replacement writer | One owner, persisted evidence |
| Unavailable model pins | Four failures named an unavailable pinned model | Inherit host model preferences |
| Tool-call failure | One task lacked a required name | Remove implementation subagent delegation |
| Heavy re-reading | 595 view calls, 28 failed; 66 searches | Reuse valid evidence; fix stale mandatory paths |
| Nested execution | 20 task calls; summed spans about 244 min | Two direct skill-driven contexts; no fanout |
| Deployment/bootstrap effort | Bootstrap span about 32m52 | Preflight tools, identity and deployment wiring once |
| Azure capacity | Search S1 failed in-region, then again on retry | Recheck constrained supporting services |
| App not proven | Repairs needed after infrastructure deployment | Test model, agent, chat and error path |
| Private ingestion | Upload failed with data-plane authorization/network evidence | Test actual principal/path first |
| Recovery spans | Chat about 48m19; ingestion about 14m40 | Repair components, not whole environments |

Tool durations overlap parent/child work and may include waiting. They must not
be added together or represented as pure model time. The Architect's recorded
span lasted several hours across interrupted work; it does not establish hours
of active architecture computation. Some "successful" shell tool calls contained
failing deployment commands, so tool success was not treated as Azure success.

The refactored contract prohibits pre-approval packaging and automatic team fan-out. It
does not promise a fixed build duration or eliminate Azure capacity/network
delays. The same Standard/private-network requirements still need real proof.
Current [Foundry setup guidance][foundry-setup] confirms that Standard requires
customer-owned Storage, Search and Cosmos; a smaller design must not silently
discard required security or data-ownership constraints.

## Verification

The **2026-10-26** private-management guidance distinguishes the complete setup/operator architecture from
the hack/learner architecture. Private references need verified human browser/CLI access as well as automation;
a management VM usable only through Run Command is insufficient. Architecture, IaC, deployment, diagrams,
validation and templates consume the shared
[management-access contract](.github/skills/hack-builder-workflow/SKILL.md#private-workload-management-access).
Post-approval composition applies the
[setup/learner boundary](.github/skills/hack-builder-workflow/SKILL.md#setup-architecture-versus-hack-architecture):
private access can be learner-built without copying the full operator setup or depending on learners for coach access.
Local customization tests check these requirements and links, not live administration or guaranteed agent compliance.
This guidance update does not provision a management path or change existing scenario validation.

The **2026-10-22** two-agent refactor is configuration and local regression work.
The October 21 invocation counts above describe the old flow only. No new actual
agent invocation, Azure deployment, performance gain or portal acceptance is
claimed from those historical logs.

Run the focused repository tests:

```powershell
python -m unittest discover -s scripts\tests -p "test_*.py"
python .github\skills\skillable-lod-authoring\scripts\validate_skillable_package.py --check-skill
```

These verify local workflow guards and customization contracts, not real cloud
deployment or deterministic LLM compliance. Test the new end-to-end agent flow
in a fresh chat against an explicitly authorized Azure target.

[foundry-setup]: https://learn.microsoft.com/azure/foundry/agents/environment-setup

## Start-from-existing scenario skill

The canonical [az-scenario-adapt skill](.github/skills/az-scenario-adapt/SKILL.md) runs directly inside
`az-01-conductor`; it adds no agent context or delegation.
The portal's source picker preloads editable intake and the source brief, then uses the existing
scoping conversation and brief confirmation. After confirmation, the conductor prepares an isolated,
fingerprint-bound artifact copy and reconciles keep/change/remove decisions through the normal workflow.
Source files stay read-only; source cloud state, consent, approvals and runtime success never transfer.

`scripts\scenario_adapt.py` provides read-only preview, empty-target preparation and hash-checked reconciliation.
The new skill is discoverable and explicitly referenced by adaptation handoffs and the workflow contract.
Local automated tests and browser checks verify these integration surfaces, not actual skill invocation,
scenario-agent execution or cloud deployment.
