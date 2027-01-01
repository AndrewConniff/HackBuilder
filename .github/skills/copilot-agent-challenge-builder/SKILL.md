---
name: copilot-agent-challenge-builder
description: >
  Builds Microsoft 365 Copilot experiences with Skillable Markdown and a CIE site from one brief.
  Default to Copilot Chat and Microsoft 365 apps; agents and other tools require an explicit request.
  Do not use for general Azure, Foundry or Copilot Studio requests.
license: Proprietary
metadata:
  version: "1.4.3"
  updated: "2026-12-31"
  author: "Andrew Conniff"
  category: productivity
  icon: Trophy
---

# Microsoft 365 Copilot Experience Builder

**Version 1.4.3** (31 Dec 2026). Preserve this skill's identifier for compatibility.

## Copilot-first workflow

Use this workflow for an explicitly requested M365 Copilot experience. It is an independent delivery,
not a Foundry fallback. The portal can route a brief here with `m365Options` (`agents`, `cowork`) in `request.json`;
a selected option is the explicit request for it, and an absent option means do not use it unless the brief asks.
Read the supplied brief, data and approval flags.
Classify every requirement and retain the original input, mapping note, protected-data boundaries and
review-draft rules from the legacy intake guidance below. Assess fit against the tools actually selected,
not against agents by default; document changed acceptance criteria and stop on a bad fit.

Apply the [shared challenge authoring standard](../hack-builder-workflow/references/challenge-authoring.md)
to learner and coach content in both Copilot-first and legacy agent experiences. Retain this skill's
requirements-only writing, readability checks, format and private coach boundaries.

After platform fit, consult the [M365 design library](../../../Design%20Patterns/M365/README.md)
before creating new content structures or data tooling. Reuse fitting, sanitized designs and canonical templates;
record their source, evidence status and required differences in the existing mapping note.
The library adds no approval gate or Azure dependencies and never supplies reusable unlock codes or protected data.
No retained successful pattern is not a blocker; use the existing scenario-neutral engine and report evidence honestly.

Default to Copilot Chat and Copilot within Microsoft 365 products. Do not require agents, Cowork or other
new tools unless the user or brief explicitly asks for them. Do not include preview features unless
explicitly requested. Before each build, search and read current official Microsoft documentation for every
selected capability. Record the date, exact source URL, GA or preview status, licensing, supported platform
and known tenant rollout limitations in `features`. The
[release notes](https://learn.microsoft.com/en-us/copilot/improve/release-notes) list Current Channel
GA changes; they do not prove availability in an event tenant. Use specific documentation for each selected
capability; the FBC workbook sets up the event tenant, so do not block on or caveat tenant availability. When
current status is unknown or research is unavailable,
stop rather than label it GA. The spec checker validates evidence fields and freshness, not the truth of claims.

For each feature set `kind` to `copilot-chat`, `m365-app`, or `other`. An `other` feature or preview
requires the exact request in `request_quote`. For a blocked optional tool such as Cowork, also add the
tool and request quote to `included_tools`. For an explicitly requested agent experience use
`experience.mode: "agent"` and `experience.request_quote`; use the legacy agent workflow below.
Keep old agent specs without a mode usable for rebuilds.

Start Copilot-first specs with [the Copilot content template](references/copilot-content-spec-template.json).
Use three core challenges and two optional bonuses, five personas, observable outcomes, three progressive
hints per challenge and a fallback. The core must fit the session; no bonus may be essential.
Add necessary source data and evidence using the existing schema's data, intake and protected-file rules.
The user must supply data or approve illustrative data. Include `spec/data/` even when no data files are needed.
Use `experience.mode: "copilot"`, `agent: null` and an empty `skills` array.
Make the diagram reflect the actual apps and human review, never a fictional agent.

From the run folder, use `S` as the absolute path to this skill's `scripts` directory:

```powershell
python "$S\spec.py" --spec spec\content-spec.json
python "$S\readability.py" --spec spec\content-spec.json
python "$S\new_gate.py" --spec spec\content-spec.json
python "$S\pack.py" --spec spec\content-spec.json --out pack --zips zips
python "$S\check_build.py" --spec spec\content-spec.json pack --zips zips
node "$S\test_unlock.js" pack\learner\CIE spec\gate.json spec\deliveries.json
python "$S\render_png.py" diagrams --spec spec\content-spec.json
```

Inspect the diagram renderings when available. Run the existing browser, HTML and data checks described below.
Do not claim live tenant access, Skillable Studio import or an event test without actually performing it.
The Skillable instructions need a separately provisioned M365 tenant, accounts and licenses; this output does
not deploy Azure resources or manufacture deployment assets.

The public-capable `pack/learner` contains separate `Challenger Instructions/` and `Coach Instructions/`
Markdown pages, and `CIE/` with the learner site. The root site is retained for compatibility. Skillable's
public coach checklist contains only learner-visible completion checks. The CIE site uses coach checkpoints
for pacing; the Markdown pages are readable independently, so these checkpoints are not confidentiality.
`pack/coach` and its separate ZIP remain private: unlock codes, held-back and protected data, answers and
rebuild inputs never belong in the learner repository. Run the existing separation checker on both packs and
ZIPs. New cohorts require the existing new-delivery process. Publish only after a separate explicit request
and confirmation; do not treat a local build as publication or as a live Skillable deployment.

## Legacy agent-specific workflow

The following instructions apply **only** when agents are explicitly requested or when rebuilding a
pre-existing agent spec. They do not override the Copilot-first workflow above.

On every change, bump `metadata.version` and add a CHANGELOG entry.

Every run builds a NEW experience as **two packs for two repositories**: a **learner pack** (learner repository; may be public) and a **coach pack** (private coach repository, coaches only). Nothing coach-only ever goes in the learner pack. Its story, data, challenges, skills, diagram and codes come from the source
folder or prompt given to this run. The skill ships only a scenario-neutral engine (`scripts/`), a content-spec
template, its field guide and the intake-brief rules (`references/`).

**Bundled files:** `assets/favicon/` holds the tool's own icon and favicon set for the GitHub/VS Code integration and README art. It is NOT used in generated hack sites (each hack stays self-contained).

## When to Use
- "Turn this hack/folder into a Copilot agents challenge" (input **a**: a path to an existing experience)
- "Build a challenge like FBC Universal", "create a gated challenge with bonus challenges" (input **b**: requirements)
- "Make learner and coach pages with unlock codes"
- "Build from the intake brief", "use Bob's brief", "use the front-end output", "make the fallback M365 version" (input **c**: an intake brief folder)

## When NOT to Use
- A single page, report or app → `create`
- Building a Copilot Studio agent or workflow → `copilot-studio`
- A slide deck or Word doc about a hack → `pptx` / `docx`

## Hard content rules
- Learners and coaches use ONLY a Microsoft 365 Copilot premium licence, Agent Builder (agents, skills, Code interpreter), SharePoint, OneDrive, Excel, Lists and Teams.
- Nothing about Azure, Foundry, code-first, Copilot Studio, Cowork or Power Automate in learner or coach content, diagrams included. **One exception:** an intake brief (input c) that explicitly names code-first, Copilot Studio, Cowork or Power Automate as a required tool; list it in `included_tools` with the brief quote. Azure and Foundry are never allowed.
- Fluent 2 design, inline Fluent SVG icons, self-contained pages (GitHub Pages or open by click), no login.
- Data is the user's, or illustrative data created with their permission and labelled as illustrative.
- **The main outcome must be reachable in the session.** Everything essential to solving the main scenario, including the core skills work, sits in Challenges 1–3, and the three core challenges together fit the build time. Finishing Challenge 3 means the team has completed the hack. The two bonus challenges hold only stretch work (extra validation, polish, extra sources) and are never needed for the main outcome.

## Writing rules (all learner text)
- **Plain language, about US grade 6–8.** Short sentences (20 words or fewer), common everyday words, active voice. No jargon, idioms or rarely used phrases. When a product term is needed (agent, skill, knowledge source, library), keep it simple and explain it.
- **Requirements only, never steps.** Challenge text says *what* the solution must do and how the coach will know it is done. Never step-by-step or click-by-click instructions, menu paths or "go to … then select …". Learners work out the how.
- **An "In plain terms" box under each challenge's main text** (`explain` in the spec): 1–5 technical ideas, each with what it is (1–2 short sentences) and why it matters. It explains concepts, never how to do the task. It is a visible, tinted, semantic `<aside>` that people who already understood can skip.
- Coach text is plain too, but may keep needed technical terms.
- `scripts/readability.py` checks all of this before anything is built (step 3).

## Workflow

### 1. Gather input
- **(a) Folder path:** read every challenge, coach note, data file and architecture diagram in full. Keep the story and the intent of the challenges, but rewrite the wording to the writing rules.
- **(b) Prompt/requirements:** use them as the spec.
- **(c) Intake brief:** the folder a front-end intake tool produces (a markdown requirements brief, JSON files, a data README and `start/`, `heldback/`, `protected/` data). The same brief also feeds a separate GitHub/Azure builder, which deploys the Azure version to its own repository; this run builds only the Microsoft 365 version, and nothing here touches that repository. Follow `references/intake-brief-rules.md` **in full** before step 2. In short:
  1. **Read** every file. The markdown brief is authoritative for story, personas, requirements, scope and acceptance; JSON supplies metadata, flags and data types; the README supplies column meanings, counts, traps and which files are start / held back / protected. On conflict: **brief > JSON > README > inferred**, and record each conflict. Read and classify every JSON file; list unknown ones. Two files with the same role that disagree: the one stored with the markdown brief wins, else the newest by stated version or date; the other is recorded as superseded. Copy the brief folder into `working/<slug>/intake/` with its original layout and write `working/<slug>/intake.json` (every file read with size, SHA-256 and role; brief version/state; approval and handoff flags; any policy tag or platform flag).
  2. **Platform fit (first decision):** check every requirement ID of every ID family, non-functional requirements included, against the capability list (it covers human approvals and data volume too) and record a per-requirement verdict. Work a person does with the agent's prepared output (send, notify, approve, post, publish, act when an item arrives) is "M365 with a person acting" and does not by itself make the fit partial; only a stand-in that changes the acceptance test, or a "cannot", does. Overall: **direct** (the brief already targets Microsoft 365 Copilot agents: build as written, no conversion, mapping note says "direct – no conversion"), **convertible** (convert; list each original → M365 equivalent), **partial** (some requirements need code, flows, connectors, custom runtimes or Azure/Foundry: list each with its closest M365 stand-in and the changed acceptance test, mark them as scope decisions, build only as a review draft) or **not a fit** (the main outcome can't be met in M365: **stop before building**, say why, recommend the Azure/GitHub builder). Write it to `intake.json` (`platform_fit`) and the mapping note.
  3. **Approval gate:** if approvals are pending or handoff is not authorised, build only as a review draft (`intake.review_draft: true`): every learner and coach page gets a draft banner, every workbook a "Draft note" sheet, every Word file a draft line, and both zip names " DRAFT". A review draft is handed over as the two packs only: no repository push, no shared upload, until the user confirms.
  4. **Scope:** map the brief's requirements and learning experiences to Challenges 1–3 (main outcome, fits the session) and Bonus 1–2 (the held-back curveball goes to Bonus 1 by default). Trace every requirement ID to a challenge, a bonus or "left out (reason)". A requirement is critical if the brief marks it critical, links it (traceability file or text) to a critical business or validation item, or maps it to a listed critical failure; otherwise mark it "criticality not stated" and list it as a question for the CSM/MTT. Never guess silently. A critical requirement in a bonus or left out is a scope decision for the CSM/MTT to confirm. **Size the work:** agents work in chat turns, so estimate the records each challenge handles against its minutes, set a batch size, and if the work won't fit, cut it to a representative sample and record a scope decision.
  5. **Data, all in Excel:** one workbook per table file (named table, frozen header, a **Data dictionary** sheet with typed columns); prose files (also prose found in data folders) as Word files; brief records unchanged, with control totals taken from the brief's stated and reference counts (where none is stated, count the file and record "counted, not stated"). `start/` → learner pack, `heldback/` → coach pack (released later), `protected/` → coach pack only, never released (`release: null`). Add the data the challenges need, labelled "illustrative – added for this hack": a practice slice (chosen on the coach side with the answer key, from every start table, covering every category or trap type, never with answer columns), the broken test workbook (`broken_test: true`), empty typed tracking workbooks or list templates, lookup tables the brief only describes in prose, and extra records only when a challenge needs them (own table, distinct ID prefix, added to the answer key). Labels that exist only in protected files but that learners need to meet an acceptance test go in a learner reference file as a list (labels, never answers), or the acceptance test changes; either way it is a scope decision.
  6. **Tools in Microsoft 365:** keep any M365 apps the brief names. By default use Copilot Chat and Copilot in those apps; use Agent Builder agents and skills only when agents are requested, and Cowork only when requested (see the tool default in `intake-brief-rules.md`). A person does what Copilot or an agent can't (send, post, notify, publish, schedule), and the challenge checks the record. Brief hard rules become coach pass rules (in agent mode also agent instructions and skill validation steps). Derive exactly 5 team roles from the work (a named approver is one of them); simulated recipients become story characters; the facilitator becomes the coach.
- **Gaps:** if there is neither a complete experience nor enough requirements, ask ONCE, in one question set (`AskUserQuestion` if available), for: the scenario/company story, the business problem (the main outcome), the data (or permission to create illustrative data), the session length, the themes for the 3 core challenges and any bonus ideas, the personas, the learner and coach repository names (if known) and the output name (e.g. "FBC Universal 1"). Do not build until they answer.

### 2. Write the mapping note (`working/<slug>/mapping.md`)
- Map each original section to its M365 outcome and challenge. List every item that does not map (cloud resource, code, model evaluation, flow) with its M365 alternative (SharePoint library or list, Agent Builder skill, Excel, Code interpreter, manager approval). If the source has an architecture, map it here as **original → M365 equivalent** (also stored in `source_architecture_mapping`). It never appears on learner pages.
- **Intake brief (c):** add the sections listed in `references/intake-brief-rules.md` §7: intake summary, platform fit with the per-requirement verdict table, conflicts, the requirement trace, **scope decisions to confirm**, data (sources, inferred types, every addition), original → M365 equivalent (not for a direct brief), brief-included tools and the brief's open items.
- **Core vs bonus (conversion).** Classify every original section as **core** (needed to solve the main scenario) or **bonus** (hardening, validation batteries, polish, extra sources, demo prep). Condense the core into exactly 3 challenges sized to fit the session (merge sections; cut sub-steps that don't change the outcome). Move the rest into the 2 bonus challenges. If more remains than fits two bonuses, list it in the note as "left out" with a one-line reason. Write the time plan: kickoff + Challenge 1–3 minutes + wrap-up ≤ session length.

### 3. Generate the content spec and the data
`working/<slug>/` is the **run folder**; every command runs from it, with the scripts path in a variable:
```bash
cd working/<slug>
S=<skill folder>/scripts
export CHALLENGE_SPEC=spec/content-spec.json
```
Copy `references/content-spec-template.json` to `spec/content-spec.json` and replace every `<<PLACEHOLDER>>`, using `references/content-spec-schema.md` as the field guide. Write the source CSVs to `spec/data/` and declare each file's control totals (rows, columns, column sums). Include a deliberately broken test file (`broken_test: true`) and the held-back packets for later challenges. For an intake brief also fill `intake`, `included_tools` (if any), and on every data file `origin`, `dictionary`, `protected` (`release: null` for a coach-only file), `control_totals.basis` (stated / reference / counted) and, from the brief's reference counts, `control_totals.counts` (a `where` filter narrows a count to one source file or table; see the schema). Name the repositories in `experience.learner_repo` / `coach_repo` if known; `experience.sharepoint` is optional (null for repository-only delivery or a review draft). Then run both checks and fix everything they list:
```bash
python3 $S/spec.py          # structure, core/bonus rules, time budget, data and intake rules
python3 $S/readability.py   # plain language + requirements only: fix every FAIL, review each WARN
```

**Fixed format (always):** 3 core challenges, then 2 optional bonus challenges, one challenge per page, plus a **Hack complete** page. The spec indexes them `n` 0–4; the engine labels them.

| Shown as (`n`) | Pattern (adapt titles to the scenario) | Agent | Skills added |
|---|---|---|---|
| Challenge 1 (0) | Set up and first answer: locate the data, one team-only source-of-truth library, prove members can reach it and other teams can't, check it with the manifest and control totals, get an answer that cites the file | v1 | none: one knowledge source that it cites |
| Challenge 2 (1) | Add the core skill(s) that do the main task (e.g. a calculator), each stopping with `VALIDATION: FAIL` on bad input; answers cite approved evidence (report / rule IDs) | v2 | 1–2 |
| Challenge 3 (2) | Deliver the main outcome with human review: the brief or answer the business needs; a person decides in a list only managers can write to; the agent never decides or edits. **Hack complete** | v3 | 0–1 (max 3 core skills in total) |
| Bonus challenge 1 (3) | Optional stretch, e.g. harden: an unexpected held-back packet, guardrails, a standard refusal, the evaluation prompts | v3 + bonus | 0–2 |
| Bonus challenge 2 (4) | Optional stretch, e.g. a readiness check (`READINESS: PASS/FAIL`), an extra source, demo polish | v3 + bonus | 0–2 |

- **Sizing:** set each challenge's `minutes` and `experience.session_minutes`; `spec.py` fails if kickoff + Challenges 1–3 + wrap-up exceed the session. Bonus time comes only from teams that finish early. Prefer fewer, sharper requirements over more.
- **Bonus dependency:** both bonus challenges open when Challenge 3 is verified. If Bonus 2 genuinely builds on Bonus 1's agent, set `bonus.bonus2_builds_on_bonus1: true`; the Bonus 2 page and coach page then say clearly to finish Bonus 1 first. Otherwise write them so they can be done in either order.
- Every skill has an explicit validation step: it checks inputs, matches totals two ways and stops with `VALIDATION: FAIL` instead of guessing.
- **Every challenge page has:** a story recap, the challenge (goal), the outcomes ("By the end, your team has…"), **What your solution must do** (requirements, never steps), skill cards (what it must do, what it checks first, what it gives back and tests ONLY, never the paste-ready text), the **In plain terms** box, success checks, persona work and the Coach check box. Bonus pages also say the team has already finished the hack and that the bonus is optional.
- **Five personas**, each with owns / can do / must not do; `team.html` shows the persona × challenge matrix.
- **Each coach page has:** the goals, what "done" looks like and how to verify it, the unlock code and what it opens, persona checklists, expected numbers and control totals, a preview of the team's In plain terms box, common problems and hints, the FULL paste-ready agent instructions and skill text, list/library setup text, release messages, and the evaluation prompts and pass rules. Every copyable item sits in a block with a Copy button. The coach index shows the time budget and says finishing Challenge 3 = hack complete.

### 4. Derive the solution diagram (`diagram` in the spec)
Build it from THIS hack's content. Never reuse a previous diagram, and never hard-code one.
1. **Nodes:** the data sources and the source-of-truth location (SharePoint/OneDrive libraries, Lists, Excel), the agent and its version, the human review/approval points, the personas who act, and the outputs. Skill nodes, each with its validation step (`validation_short`), are added automatically from `skills`.
2. **Edges:** the data and decision flow, with short labels.
3. **Parts:** tag every node and edge with the challenge index (`ch` 0–4) that adds it. Each challenge must add a part. **The core solution diagram is complete at `ch` 2** (it includes the main output); bonus parts (`ch` 3–4) add to it and show a BONUS tag.
4. **M365 only:** no Azure, Foundry, Copilot Studio or Cowork component. Original components go only in the mapping note.
5. The engine uses the diagram in these places:
   - **Blueprint band** at the top of EVERY learner and coach page, sized for the full diagram. Completed parts are filled in and the current part is highlighted. Locked parts are redacted at build time and revealed only by decryption: one encrypted variant per progress state (start, after Challenge 1, 2, 3, then each bonus).
   - **Architecture page:** unlocked parts plus the current challenge.
   - **Agent version ladder:** Challenge 1–3 (v1–v3), then Bonus 1 and Bonus 2, with the skills added at each step.
   - **Coach site:** the full diagram plus a view per challenge.
6. Run `python3 $S/render_png.py diagrams`. It writes every view and runs a built-in SVG check (locked parts redacted and unlocked parts shown in each learner state, no overlapping boxes, labels inside the drawing); it must PASS. Then LOOK at every PNG (labels readable at page width). If no PNG renderer is available, the result says "checked on SVG, not rendered": report it that way, and open the SVGs in a browser only if one is available.

### 5. Generate fresh codes, salt and keys
Run `python3 $S/new_gate.py --spec $CHALLENGE_SPEC [--date YYYY-MM-DD]`. It writes `spec/gate.json`: 5 random `WORD-NNNN` codes (one after each of Challenge 1, 2, 3, Bonus 1 and Bonus 2), a master `COACH-PREVIEW-NNNN`, a per-experience salt, a versioned localStorage key, the code set id and delivery; `spec/.levelkeys.json` (the five level keys); and `spec/deliveries.json` (delivery D1: date, code set id). Keep them for rebuilds so issued codes keep working. They go ONLY into the coach pack (`coach/build/spec/`) and the coach zip; never into the learner pack, the learner repository, any public repository or the Azure version's repository, and never reuse them for another experience.

**New delivery (each new cohort):** `python3 $S/new_gate.py --spec $CHALLENGE_SPEC --new-delivery --date YYYY-MM-DD [--delivery-id D2] [--note "..."] --out pack --zips zips` (`--rotate` is the same). It retires the current code set, issues new codes, salt, storage key and level keys, records the new delivery in `deliveries.json` (earlier deliveries stay, marked retired), rebuilds both packs and stamps the delivery id and date on the coach site. Codes a previous cohort saw open nothing. Then rerun step 6's checks (`test_unlock.js` with `spec/deliveries.json` proves the retired codes stay locked) and hand over the new packs.

**How the lock works (in `scripts/gate.py`):**
- Content is AES-GCM encrypted with a random level key: level 1 = Challenge 2, level 2 = Challenge 3, level 3 = both bonus challenges + the Hack complete page, level 4 = Bonus 1 verified, level 5 = Bonus 2 verified.
- Each code wraps a SET of level keys with PBKDF2-SHA256 (200,000 iterations, salt, AAD `lvl`): after Challenge 1 → {1}; after Challenge 2 → {1,2}; **after Challenge 3 → {1,2,3}, which opens both bonus challenges and Hack complete**; after Bonus 1 → adds 4; after Bonus 2 → adds 5 (and 4 when Bonus 2 builds on Bonus 1). The master wraps all five. Bonus codes work in either order.
- Content that needs both bonuses uses SHA-256 of the two level keys as its key. The browser unlocks with WebCrypto, stores the keys it has in localStorage and opens nested seals.
- Locked pages are fully encrypted, the In plain terms box included. Index, architecture and team use sealed rows and per-state variants.
- Unlocking needs https, or a local file in Edge or Chrome.

### 6. Build and test (all must pass before publishing)
```bash
python3 $S/readability.py                        # plain-language + requirements-only check (pack.py also refuses on a FAIL)
python3 $S/pack.py --out pack --zips zips        # pack/learner + pack/coach, and the two zips
python3 $S/check_build.py pack --zips zips       # both packs and both zips: leaks, separation, HTML, draft marks
node $S/test_unlock.js pack/learner spec/gate.json spec/deliveries.json
python3 $S/render_png.py diagrams                # step 4.6
```
The scripts also work from elsewhere: `--spec` (or `$CHALLENGE_SPEC`) locates the spec, and the run folder (the spec folder's parent) is the default home of `pack/`, `zips/` and `diagrams/`.

**Two packs** (`pack.py`):
- `pack/learner/` = **learner pack** → learner repository: the learner pages (`index.html` at the root) and `data/` (learner data and a `data-manifest.xlsx` built from learner files only). Zip: `<Name> <version> - learner.zip`.
- `pack/coach/` = **coach pack** → private coach repository: `coach-site/` (codes), `held-back/` (held-back and protected files), `reference-skills/`, evaluations, expected results, reference instructions, `data-manifest.xlsx` (all files), `deliveries.md` and `build/` (the content spec and data, `gate.json`, `.levelkeys.json`, `deliveries.json`, `intake.json`, `mapping.md`, the brief copy or a reference to it, and `build-manifest.json`). Zip: `<Name> <version> - coach (private).zip`.
- Review drafts add " DRAFT" after the version in both zip names.
- `readability.py` must show 0 FAIL: every challenge's learner text at grade 9 or below (target 6–8), no sentence over 30 words, no jargon or idioms from its list, no step-by-step or click-path wording in a challenge's main text or explainer. Fix or justify each WARN (long sentences, harder words, passive voice, a technical term used before any In plain terms box explains it).
- `pack.py` asserts every declared control total against the built files. Fix the data or the spec on a mismatch, never the check.
- **HTML validation:** `check_build.py` runs a built-in well-formedness check on every learner and coach page (tags closed and nested, unique ids, doctype, `lang`, title). If the `html` skill's validator is available, run it as well; if it is not, say "html skill validator not available: built-in check only".
- `check_build.py` must PASS. It scans BOTH packs and BOTH zips and FAILs on: any code (current or retired), master code, level key, skill name, paste-ready skill text or agent instructions in the learner pack or zip; any protected or held-back file name, content, row or column name (headers included) in a learner file; a learner data manifest that lists anything but learner files; a coach page or a link to coach material in the learner pack; a gate secret (`gate.json`, `.levelkeys.json`, `deliveries.json`) anywhere but the coach pack's `build/spec/` and the coach zip; a learner zip that differs from the learner pack; an extra zip holding coach material; a coach pack missing its rebuild inputs or its delivery stamp; an HTML error; on a review draft, a page without the draft banner, a workbook without the "Draft note" sheet, a Word file without the draft line or a zip name without "DRAFT"; platform terms outside `included_tools` (`coach/build/` is exempt: it holds the brief copy and mapping note). It reads text, CSV, Excel and Word files. Review its WARN lines for spoilers (persona labels and anything released at kickoff are skipped).
- `test_unlock.js` must print ALL PASS (core codes open exactly their page; the Challenge 3 code opens both bonus pages and Hack complete; bonus codes add only their own state; every challenge page holds its explainer; with `deliveries.json`, every retired delivery's codes open nothing).

### 7. Publish (hand over the two packs)
1. **Hand over** both zips (and, if asked, the two pack folders) by copying them to `output/` (`CopyArtifact`, `surface="output"`). Say which repository each goes to: the learner zip → the **learner repository** (may be public; it is the only repository a lab platform may publish); the coach zip → the **private coach repository** that only the MTT and coaches can open (a GitHub team). The coach repository is the coach's single place for delivery day (codes, answers, hints, release messages, held-back files) and for rebuilds; nothing is tracked outside the two repositories.
2. Push to a repository only when the user asks and a GitHub tool is available; otherwise the user or MTT pushes. Never push the coach pack, or any of its files, to the learner repository, a public repository or the Azure version's repository.
3. **Visibility:** a private repository does not by itself make GitHub Pages private (that depends on the organisation's plan). The coach site never depends on Pages: coaches open `coach-site/index.html` from a clone or download.
4. **Review draft** (intake brief not approved, or a partial fit): hand over the two packs only (step 1). No repository push and no SharePoint upload until the user confirms.
5. **SharePoint (optional):** only if the user asks for a copy there, and coach material only in a location that only coaches can open. Ask before overwriting existing files, then **check every file size in SharePoint against the local copy**: an upload can report success yet keep old content, so re-send any mismatch until the sizes match.
6. **Next cohort:** run the new-delivery step (step 5) before every new delivery, rerun the checks and hand over the new packs.

## Output format (final report to the user)
- **Handover:** the two zips (names) and which repository each goes to; repository URLs if known. Write "n/a (reason)" for any line that doesn't apply, e.g. "SharePoint: n/a (repository-only delivery)" or "Repository URLs: n/a (review draft, not pushed)"
- Delivery id, date and code set id
- Codes table: code → what it opens (Challenge 2, Challenge 3, both bonus challenges + Hack complete, Bonus 1 done, Bonus 2 done), plus the master code (marked coach-only)
- Time plan: kickoff + Challenges 1–3 + wrap-up against the session length, and the bonus time for early finishers
- One paragraph per challenge (core or bonus, agent version, skills, persona highlights, diagram part)
- The mapping note: what went to core, what went to bonus, what was left out, and what didn't map with its M365 alternative
- **Intake brief (c) only:** platform fit verdict (with counts per per-requirement verdict); review draft yes/no and why; **scope decisions to confirm** (requirement IDs + one line each), including "criticality not stated" questions and sizing cuts; **data additions** (file, what, why), inferred types and "counted, not stated" totals; conflicts and superseded files and how they were resolved; brief-included tools with their quotes
- Readability results (grade per challenge, FAIL/WARN counts), test results (`check_build.py`, `test_unlock.js`, the SVG check, HTML validation) and what is untested
- User actions: keep the coach repository private (coach team only); give lab platforms only the learner repository; test unlocking in a real browser; run the new-delivery step before the next cohort

## Guardrails
- Never put codes, later skill names or paste-ready skill text in learner HTML. The leak check is mandatory.
- **Two packs, two repositories.** Nothing coach-only (codes, keys, answers, held-back or protected data, coach pages, rebuild inputs) in the learner pack, the learner zip or the learner repository. Gate secrets only in the coach pack and the coach zip; never in any public repository or the Azure version's repository. Never make one zip that holds both packs.
- Run the new-delivery step before every new cohort; never reuse one cohort's codes for the next.
- Never put anything the main outcome needs into a bonus challenge, and never make a bonus a gate for the Hack complete page.
- Never give step-by-step or click-path instructions on learner pages; the In plain terms box explains ideas, not steps.
- Never ship learner text with a `readability.py` FAIL.
- Never reuse codes, salt, level keys, data or diagrams from another experience.
- Never show an original (non-M365) architecture on learner or coach pages.
- Never report an upload or push as done until it is confirmed (sizes match for SharePoint).
- If a bundled script can't be read or fails, say which one and continue with the rest. Never claim a test ran that didn't.
- Keep the skill an engine only: no customer- or scenario-specific content in the skill's files.
- **Intake briefs:** never build a "not a fit" brief; never drop a brief requirement or conflict silently; never change, clean or recount brief records (added data goes in its own labelled table); never put protected or held-back data (answer key, reference counts, their names, rows or column names) in learner files; never guess a requirement's criticality (ask); never push or upload a review draft to a shared location before the user confirms; never use Azure, Foundry or a custom runtime in the M365 version, and code-first, Copilot Studio, Cowork or Power Automate only when the brief names them as required (`included_tools`).

## CHANGELOG
- **1.4.3 - 31 Dec 2026** - Intake briefs default to Copilot Chat and Microsoft 365 apps; agents and Cowork are opt-in (brief or portal `m365Options`). Tenant setup is assumed from the FBC workbook.
- **1.4.2 - 29 Dec 2026** - Added policy-linked design reuse without Azure dependencies or a new approval gate.
- **1.4.1 — 27 Dec 2026** — Linked both M365 authoring paths to the shared challenge writing standard.
- **1.4.0 — 27 Dec 2026** — Added an independent Copilot-first experience path with current feature evidence,
  separate Skillable Markdown and CIE output, and a private coach pack. Preserved legacy agent specs.
- **1.3.1 — 22 Dec 2026** — Narrowed skill discovery to explicit Microsoft 365 Copilot
  requests. Closed read-only workbooks after checks to support Windows zip cleanup.
- **1.3.0 — 22 Dec 2026** — Two outputs for two repositories, two leaks fixed and 22 problems from an end-to-end intake-brief test fixed as generic rules.
  1. **Learner pack + coach pack.** `pack.py` builds `pack/learner` (learner pages + learner data; learner repository, may be public) and `pack/coach` (coach site, held-back and protected files, reference skills, expected results, evaluations, deliveries, and `build/` with the spec, data, `gate.json`, `.levelkeys.json`, `deliveries.json`, `intake.json`, `mapping.md`, the brief copy or reference and `build-manifest.json`; private coach repository). `--zips DIR` writes `<Name> <version> - learner.zip` and `<Name> <version> - coach (private).zip` (`--zip` removed). Publish = hand over the two packs and say which repository each goes to; SharePoint is optional and coach-only; Pages-visibility note added.
  2. **New delivery:** `new_gate.py --new-delivery` (`--rotate`) issues a new code set and level keys, records deliveries in `spec/deliveries.json` / `coach/deliveries.md`, stamps the coach site and rebuilds; `test_unlock.js` takes `deliveries.json` and proves retired codes open nothing.
  3. **Leaks fixed:** the learner data manifest is built from learner files only; `check_build.py` scans both packs and both zips and fails on any code, key, protected or held-back name, row, content or column name in learner files, gate secrets outside the coach pack/zip, coach pages in the learner pack, and a missing coach rebuild input.
  4. **Rules (intake-brief-rules.md):** criticality from links or critical failures, else "criticality not stated" (ask); platform fit covers every ID family and NFRs, and "a person acting" is not partial; capability rows for human approvals and volume, plus a sizing rule; protected-only labels as a scope decision with a learner label list; practice slice chosen coach-side from every start table, never with answer columns; same-role file tie-break (beside the brief, then newest; other recorded as superseded); "counted, not stated" totals; `doc` and `report` roles; brief layout kept in `intake/`.
  5. **Engine:** `control_totals.counts` accepts a list with `where` filters (per source file or table) and `control_totals.basis`; `broken_test: true` exempts only the broken file from type enforcement; protected files may have `release: null` ("Coach only"); Word files get real headings, lists, bold/italic and tables (`mdword.py`); review drafts get a banner on every page, a "Draft note" sheet, a Word draft line and DRAFT zip names, all checked; built-in HTML well-formedness check; `render_png.py` runs a built-in SVG check and says "checked on SVG, not rendered" without a renderer; unique SVG marker ids; SVG font quoting fixed; `readability.py` fixes (no "is <adjective>" passive, status tokens like `VALIDATION: FAIL` kept whole, Office/PDF/JSON file names, quoted words exempt from the jargon FAIL, meaning-changing swaps removed, WARN below grade 4); spoiler WARNs skip personas and kickoff files; every command uses `S=<skill>/scripts` from the run folder and scripts accept `--spec`.
  6. **Template and schema:** broken test file `origin: "added"` + `broken_test`; sample doc `.docx`; `experience.sharepoint` optional (null); `learner_repo`, `coach_repo`, `learner_url`; coach intro no longer repeats the engine's "Challenge 3 completes the hack" line; `_protected_example`.
- **1.2.2 — 22 Dec 2026** — Favicon set made smaller (optimized PNGs, 16/32/48 px .ico, added 64 px PNG); same design; no rule or engine change.
- **1.2.1 — 22 Dec 2026** — Added the tool's icon and favicon set in `assets/favicon/` for the GitHub Copilot integration; no rule or engine change.
- **1.2.0 — 21 Dec 2026** — Build the Microsoft 365 "fallback" version from a front-end intake brief (input **c**), the same brief that feeds the GitHub/Azure builder.
  1. **New input (c) intake brief** and `references/intake-brief-rules.md`: how to read the brief (markdown brief > JSON > README > inferred, every JSON classified, conflicts recorded), an `intake.json` record (files with size, hash and role; state and approval flags), approval gating (review draft labelled "Draft – scenario not yet approved", no shared upload until the user confirms) and a brief → content-spec field mapping table.
  2. **Platform fit check**, first after reading: every requirement ID checked against an Agent Builder capability list; verdict **direct** (build as written, no conversion), **convertible**, **partial** (stand-ins as scope decisions, review draft) or **not a fit** (stop, recommend the Azure/GitHub builder). Stored in `intake.json` and the mapping note; `intake.platform_fit` in the spec.
  3. **Scope and trace:** brief requirements and learning experiences → Challenges 1–3 / Bonus 1–2 / left out, curveball to Bonus 1 by default, critical items outside the core listed as scope decisions for the CSM/MTT.
  4. **Data in Excel:** typed workbooks with a Data dictionary sheet, Word knowledge files, brief records and counts unchanged, start / held-back / protected mapping, required data expansion (practice slice, broken test workbook, tracking workbooks, lookup tables, labelled extra records), Source column in the manifest.
  5. **Story → agents in M365:** tool rules, a person does what agents can't, brief hard rules → instructions, skill checks and coach pass rules, 5 team roles from the brief's work.
  6. **Scripts:** `spec.py` checks the `intake` block (platform fit, draft label) and `included_tools` (brief-required tools only, with the quote; never Azure or Foundry) and adds Power Automate to the blocked terms; `check_build.py` honours `included_tools`, also reads Excel and Word files and fails on protected data in learner files; `pack.py` writes the Data dictionary sheet and typed cells, category `counts`, Word `.docx` docs, valid empty tracking tables, the manifest Source column and a coach copy listing all files. Template and schema document the new fields. Specs from 1.1.0 still build unchanged unless they mention Power Automate (now blocked by default).
- **1.1.0 — 18 Dec 2026** — Attendees weren't finishing in time, so the scope is cut and the text made easier to read.
  1. **Three core challenges, then two bonus challenges.** The main outcome, including the core skills work, now fits in Challenges 1–3 (agent v1–v3, at most 3 core skills), sized against a new `session_minutes` time budget. Challenges 4 and 5 become optional **Bonus challenge 1 / 2**, holding only stretch work. Both open when Challenge 3 is verified, which also opens a new **Hack complete** page (the celebration point). An optional `bonus2_builds_on_bonus1` flag keeps a Bonus 1 → 2 dependency and says so on the page. Updated labels, file names (`challenge-1..3`, `bonus-1..2`, `coach-1..3`, `coach-bonus-1..2`), navigation, progress pill, the per-challenge diagram reveal (core diagram complete after Challenge 3; bonus parts add to it with a BONUS tag), the agent ladder, coach goals, codes and copy center, held-back packets, time guidance and the conversion logic (condense a longer hack's main outcome into 3 core challenges, move the rest to bonus). The gate now unwraps level-key sets, so bonus codes work in either order. New agent fields `instructions_v1`/`v2`/`v3`/`final` replace `v0`/`v1`/`v4`; specs from 1.0.0 must be regenerated from the 1.1 template.
  2. **Plain-language challenge text.** New writing rules (about US grade 6–8, short sentences, everyday words, active voice, no jargon or idioms; explain product terms) and a new `scripts/readability.py` check (Flesch-Kincaid grade per challenge and per field, sentence length, jargon/idiom list with plain swaps, harder words, passive voice, unexplained technical terms; coach text WARN-only). `pack.py` refuses to build on a FAIL. The engine's own learner text was rewritten to the same rules.
  3. **Requirements only, plus an "In plain terms" box.** Challenge `build` steps became `requirements` (what, never how); click paths were removed from skill cards and the architecture page, and `readability.py` fails click-path wording. Each challenge gets a tinted, accessible `<aside>` explainer (`explain`: term, what, why) under its main text, inside the encrypted payload for locked challenges and previewed on the coach page. `check_build.py` and `test_unlock.js` check it.
  Also fixed: the template's `_readme` note no longer trips the placeholder check (`_` keys are skipped).
- **1.0.0 — 2 Dec 2026** — Initial version. Based on FBC Universal 1.2 (Adatum scheduling investigations), as the origin of the process only. The engine is scenario-neutral and holds no content, data or codes from that build.
