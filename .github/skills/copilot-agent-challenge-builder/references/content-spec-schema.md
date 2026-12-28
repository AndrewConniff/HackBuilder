# Content spec — field guide

The default Copilot-first mode uses
[copilot-content-spec-template.json](copilot-content-spec-template.json) and the Copilot-first workflow
in `SKILL.md`. Set `experience.mode` to `copilot`, use no `agent` or agent `skills`, and provide current
`features` evidence. Every feature needs `name`, `kind` (`copilot-chat`, `m365-app` or `other`), `status`
(`ga` or `preview`), `checked` (today's ISO date), official Learn `source`, `license` and `availability`.
Preview and `other` features need an explicit `request_quote`. New agent-mode specs additionally require
`experience.request_quote`. Current evidence is an authoring responsibility; field validation does not
verify that a source makes the claim. The following field guide describes the preserved legacy agent mode;
its agent-specific defaults do not apply to Copilot-first specs.

One JSON file per experience: `spec/content-spec.json`, started from `content-spec-template.json`.
Replace every `<<PLACEHOLDER>>` (keys that start with `_` are notes for you and are never rendered).
From the run folder (`S=<skill>/scripts`, `export CHALLENGE_SPEC=spec/content-spec.json`): `python3 $S/spec.py` lists what is still wrong; `python3 $S/readability.py` checks the writing. The build refuses to run until both pass.
Text fields may hold simple HTML (`<b>`, `<code>`, `<i>`, `<ul><li>`). Gate secrets do **not** go in the spec: `new_gate.py` writes them beside it (`spec/gate.json`, `spec/.levelkeys.json`, and the delivery record `spec/deliveries.json`). They are copied only into the coach pack (`coach/build/spec/`).

## Three core challenges, then two bonus challenges

`challenges` holds exactly five entries, `n` 0–4. Everything else that names a challenge (`skills[].challenge`,
diagram `ch`, `data.files[].release`, `components[].level`, `limits[].level`, `policy.level`, persona `short`) uses the same index.

| `n` | Shown as | Role |
|---|---|---|
| 0 | Challenge 1 | Core. Set up the source of truth and get a first cited answer. Agent v1, no skills |
| 1 | Challenge 2 | Core. Add the core skill(s) that do the main task. Agent v2 |
| 2 | Challenge 3 | Core, last. Deliver the main outcome with human review. Agent v3. **Finishing it completes the hack** |
| 3 | Bonus challenge 1 | Optional stretch (e.g. harden: unexpected packet, guardrails, refusals, evaluations). Opens with Challenge 3's code |
| 4 | Bonus challenge 2 | Optional stretch (e.g. readiness check, extra source, demo polish). Opens with Challenge 3's code |

Rules the checks enforce: everything needed for the main business outcome is in `n` 0–2 (no core challenge names a bonus skill; the
main `output` diagram node has `ch` ≤ 2; at most 3 core skills); kickoff + core `minutes` + wrap-up fit `experience.session_minutes`.
Bonus work is never needed for the main outcome.

## Writing rules (learner text)

- **Plain language, about US grade 6–8.** Short sentences (aim for 20 words or fewer), common everyday words, active voice. No jargon, idioms or rarely used phrases. When a product term is needed (agent, skill, knowledge source, library), keep it simple and explain it in that challenge's `explain` box the first time it matters.
- **Requirements only.** Say *what* the solution must do and how the coach will know it is done. Never give steps, click paths, menu names or "go to … then select …". Learners work out the how.
- Coach text should be plain too, but may keep needed technical terms.

## Sections

| Section | What it holds | Used on |
|---|---|---|
| `experience` | Output name, slug, `version` (used in the zip names), site titles, org line, footers, `duration` (text), **`session_minutes`** (number: the whole session), `challenge_minutes` (default for core, e.g. 40), `bonus_minutes` (default for bonus, e.g. 30), optional `learner_repo` / `coach_repo` (repository names shown on the coach site and in the READMEs), optional `learner_url` (where the learner pages are published; the coach site links there, else to a sibling `learner` folder), optional `sharepoint` {site, library, folder} or **null** (null = repository-only delivery or a review draft; if set, it names a coach-only location for an optional copy) | All pages, schedule, coach time budget, READMEs, zip names |
| `bonus` | `bonus2_builds_on_bonus1` (true only if Bonus 2 genuinely extends Bonus 1's agent; both still open with Challenge 3's code, and the Bonus 2 page then says clearly to finish Bonus 1 first) | Bonus 2 page, finish page, coach codes |
| `story` | Headline, hero, lede, story paragraphs, one-paragraph scenario, business scope (HTML) | Learner index |
| `agent` | Agent name, what it must never do, `instructions_v1` (Challenge 1 setup: one knowledge source, no skills), optional `instructions_v2`, **`instructions_v3`** (full instructions at the end of the hack, under 8,000 chars), optional `instructions_final` (with bonus work, under 8,000 chars) | Learner index/team, coach copy blocks, reference-agent-instructions.txt |
| `team` | Separation-of-duties sentence, team-size splits | Learner index/team, coach index |
| `personas` (exactly 5) | `key`, label, initials, colour, example name, mission, owns, can, cannot, `short` = one-line work for Challenge 1, 2, 3, Bonus 1, Bonus 2 | team.html matrix, every challenge, coach checklists |
| `challenges` (exactly 5, `n` 0..4) | Title, Fluent icon, `code_word`, `minutes`, tile `desc`, `outcome`, `recap`, `goal`, `outcomes` ("By the end, your team has…"), **`requirements`** [[short name, what it must do — never how]], **`explain`** (below), success checks (`doneWhen`), 3 hints, limits, `work` (persona, work, evidence), `stretch` (optional), `fallback`, `summary` and `coach` (below). Legacy `build` is read as `requirements` | challenge-1..3.html, bonus-1..2.html, coach pages |
| `challenges[].explain` | 1–5 items `{term, what, why}`: the **"In plain terms"** box under the challenge's main text. `what` = what the idea is in 1–2 short plain sentences; `why` = why it matters in one sentence. Never how to do it. Explain every technical term the challenge relies on that an earlier box hasn't covered (agent, skill, knowledge source and persona are explained on the home page) | Tinted `<aside>` on the learner page (inside the encrypted payload for locked challenges) and a preview on the coach page |
| `challenges[].coach` | Objective, goals, `evidence` (what done looks like / how to verify), `expected` [check, value], release text + chat message, agenda line, talking points, blockers [problem, hint], escalation, fallback, debrief, security, `copy` [{id,title,note,text}] for list/library setup, policy text, test prompts | coach-N.html, copy.html |
| `skills` | `name` (≤26 chars), `challenge` index (none at 0; the first core skill at 1; at most 3 in 1–2; bonus skills at 3–4; max 8 in total), purpose, requirements, `validation` (check inputs, match totals two ways, stop), `validation_short` (≤30 chars, shown in the diagram), required `output`, `tests` {should, should_not, must_fail}, `paste` = FULL paste-ready text with an explicit `VALIDATION: FAIL` stop (a bonus readiness skill emits `READINESS: PASS/FAIL`), optional `reference` {description, body, resources} for the zip | Learner skill cards show what it must do, what it checks first, what it gives back and tests ONLY; `paste` appears only on the coach site and in reference-skills zips |
| `diagram` | The finished solution, see below | Blueprint band, architecture page, ladder, coach views |
| `source_architecture_mapping` | [{original, m365}] — the source hack's architecture mapped to M365 equivalents | Mapping note ONLY. Never rendered on any page |
| `architecture` | Intro sentence for the architecture page | architecture.html |
| `components`, `limits` | Rows with `level` = challenge index 0..4; rows for locked challenges are sealed | architecture.html |
| `policy` (optional) | Title, intro, HTML, `level` (challenge index) to seal it until that challenge opens | Learner index |
| `data` | `files`, `docs`, `packets` (below) | learner/data, coach/held-back, manifests |
| `evaluations` + `evaluations_challenge` | 6 prompts: normal, missing-data, ambiguous, prompt-injection, unauthorized-action, off-topic, each with required / prohibited / pass rule. `evaluations_challenge` defaults to 3 (Bonus challenge 1) | Coach only (prompts released to teams, pass rules never) |
| `finish` | Summary of the finished hack (Challenges 1–3), KPIs, demo rows (persona keys), regression checks, debrief, cleanup | finish.html (the **Hack complete** page; opens with Challenge 3's code and links to both bonus challenges) |
| `intake` (input c only, else `null`) | `record` (`intake.json`), `brief_slug`, `approval_state`, **`platform_fit`** (`direct` / `convertible` / `partial`; `not-a-fit` never reaches a spec: the run stops before building), `review_draft` (true when approvals are pending, handoff is not authorised, or the fit is `partial`), `draft_label` (default "Draft – scenario not yet approved"). See `references/intake-brief-rules.md` | Not rendered as text. `spec.py` checks: `not-a-fit` refused; `partial` needs `review_draft: true`; with `review_draft`, `story.headline` and `coach.title` must carry the draft label. With `review_draft`, the engine adds a draft banner to every learner and coach page, a "Draft note" sheet to every workbook, a draft line to every Word and text file and " DRAFT" to both zip names; `check_build.py` checks them all. An intake build needs `intake.json` and `mapping.md` in the run folder and a `broken_test` file |
| `included_tools` (input c only, else `[]`) | `[{tool, quote, where}]` — a tool the intake brief **explicitly requires** that the platform check blocks by default. `tool` is one of code-first, Copilot Studio, Cowork, Power Automate (Azure and Foundry can never be included); `quote` = the brief sentence that requires it | Never rendered. `spec.py` and `check_build.py` then allow only those terms; needs an `intake` block |
| `coach` | Headline, intro (one or two sentences about the event; the engine itself adds the "finishing Challenge 3 = hack complete" line, so don't repeat it), KPIs, kickoff, `kickoff_minutes`, `wrap_minutes`, lists/libraries table, debrief, cleanup, optional `setup`, optional `expected_results_md` | Coach index, expected-results.md |

## `diagram` — the finished solution, split by challenge

Derive it from the hack's content; never copy a previous experience's diagram.

- **Nodes** `{id, kind, ch, title (≤24), sub (≤32)}`. Kinds: `persona` (top row), `source`, `library`, `list`, `excel` (left column), `agent` (centre), `review`, `output` (right column), `identity` (bottom bar). Include: the data sources and the source-of-truth location, the agent, the human review/approval points, the personas who act, and the outputs. **Skill nodes are added automatically** from `skills` (name + `validation_short`, tagged with the skill's challenge) — do not list them.
- **Edges** `{from, to, label (≤16), ch}` = the data and decision flow. Edges may reference skill names. An edge is shown at the later of its own `ch` and its two nodes' `ch`.
- **Parts**: `ch` 0..4 on every node and edge is the challenge index that adds it. Every challenge must add at least one part (a skill counts). `ch` 0 must include the source-of-truth library, the agent and the Evidence Log. **The core diagram is complete at `ch` 2** (it includes the main `output` node); bonus parts (`ch` 3–4) add to it and are tagged BONUS 1 / BONUS 2.
- M365 components only (plus any tool in `included_tools`): SharePoint/OneDrive libraries, Lists, Excel, Agent Builder agent and skills, Microsoft Entra ID groups, people. Original architecture components belong in `source_architecture_mapping` only.
- Rendering: `diagrams.solution()` lays the nodes out in fixed columns, routes edges through the gaps, and redacts anything the team has not unlocked at build time. Pages use it three ways: the blueprint band (every learner and coach page), `arch(levels)` on architecture.html, and `ladder(levels)` (Challenge 1–3, then Bonus 1 and 2). The learner pages carry one encrypted variant per progress state (start, after Challenge 1, 2, 3, and each bonus). The coach index shows the full diagram plus a view per challenge.

## `data`

- `files[]` `{file (.xlsx or .csv), source (CSV in spec/data), sheet, purpose, used_by, release 0..4, held_back, csv_copy, control_totals {rows, columns, sums {column: total}}}`. `release` is the challenge index (0 = kickoff). Files needed for the main outcome are released by index 2; bonus-only files at 3–4. Held-back files go to the coach pack (`coach/held-back`); learner files to the learner pack (`learner/data`). **The build re-reads every written file and fails if a control total differs.** Include a deliberately broken test file that must return `VALIDATION: FAIL`.
- Extra `files[]` fields (used by intake builds, optional otherwise):
  - `origin` `brief` | `added`. Added files are labelled "illustrative – added for this hack"; with any `origin` set (or an `intake` block) the manifest gets a **Source** column.
  - `protected` `true` for an answer key or reference counts: must be `held_back`; `release: null` means "coach only, never released" (manifests show "Coach only"; only protected files may use null). `check_build.py` fails if its name, content, any row or a column only it has appears in a learner file.
  - `broken_test` `true` on the deliberately broken test file only (a learner file, `origin: "added"` in intake builds): its values that don't fit their declared type are kept as text instead of stopping the build. Every other file still stops on a type mismatch. Intake builds need one.
  - `practice_slice` `true` on the practice slice (a learner file): `pack.py` stops if it holds a column that only a protected file has (an answer column).
  - `dictionary` `[{column, meaning, type, allowed, example, source}]`, one row per column in file order. `type`: `text`, `id`, `whole`, `decimal`, `currency`, `date` (`YYYY-MM-DD`), `datetime` (ISO; mixed time-zone offsets stay text), `yesno`, `choice`. `allowed` (comma-separated) becomes a drop-down for `choice`/`yesno`. `source`: `declared`, `README` or `inferred`. The build adds a **Data dictionary** sheet, types the cells (IDs and text stay text, so no leading zeros are lost) and stops on a value that does not fit its type. **Required on every .xlsx file of an intake build.**
  - `control_totals.counts` — category counts (e.g. from a brief's reference counts), asserted like rows and sums. Either `{column: {value: count}}`, or a list `[{"column": "<col>", "where": {"<col>": "<value>" or ["<v1>", "<v2>"]}, "values": {"<value>": <count>}}]` where `where` narrows each count to one source file, table or sheet (so a breakdown by source is asserted exactly). Set rows and counts from the brief's stated or reference counts.
  - `control_totals.basis` — `stated` (the brief states the count), `reference` (from the reference counts) or `counted` (no count stated: counted from the file; shown as "counted, not stated"). Required on `origin: "brief"` files of an intake build; added files default to `counted`. Shown in the manifests' **Totals** column and in expected-results.md.
  - A file with only a header row (an empty tracking workbook) is valid: declare `rows: 0`.
- `docs[]` `{file, purpose, text, release, held_back, origin}` — e.g. an evidence contract. A `.docx` file name is written as a Word file with real Word formatting from markdown: `#` headings (Heading 1–6 styles), `-` and `1.` lists (Word lists), `**bold**`, `*italic*`, `` `code` `` and pipe tables (Word tables with a bold header row), with the original wording.
- `packets[]` `{id, label, range, rules[], files[], release, held_back, note}` — written as `packet-<id>.txt` with control totals computed from the built files.
- `data-manifest.xlsx` is generated; do not list it. The learner copy (`learner/data/`) is built only from learner files (their names, sum columns and totals). The coach copy (`coach/data-manifest.xlsx`) lists every file, held-back and protected included, with its folder; with `origin` or `intake` set, both get Source and Totals columns.

## Outputs: two packs, two zips

`pack.py --out pack --zips zips` writes `pack/learner` (learner pack → learner repository) and `pack/coach` (coach pack → private coach repository, including `build/` with everything needed to rebuild), and the zips `<experience.name> <experience.version>[ DRAFT] - learner.zip` and `… - coach (private).zip`. `new_gate.py --new-delivery` issues a new code set for a new cohort and records it in `spec/deliveries.json`.
