# Generator engine — scenario-neutral

The engine holds no scenario content, data, codes or salt. Every run supplies:

- `spec/content-spec.json` — all text, personas, challenges, skills, data declarations and the solution diagram (start from `references/content-spec-template.json`; fields in `references/content-spec-schema.md`)
- `spec/data/*.csv` — the source data the run creates
- `spec/gate.json` — salt, five unlock codes, master code, localStorage key, code set id and delivery (made by `new_gate.py`)
- `spec/.levelkeys.json` — the five AES level keys (made by `new_gate.py`; keep it so rebuilds keep the codes working)
- `spec/deliveries.json` — the delivery record: every delivery's date and code set id (retired code sets keep their codes)
- in the run folder (intake builds): `intake.json`, `mapping.md` and `intake/` (the brief copy, original layout)

`gate.json`, `.levelkeys.json` and `deliveries.json` are the experience's secrets. They go ONLY into the coach pack
(`coach/build/spec/`) and the coach zip: never into the learner pack, the learner repository, any public repository or
the Azure version's repository.

## Outputs: two packs for two repositories

| Pack | Folder | Repository | Holds |
|---|---|---|---|
| Learner pack | `pack/learner` | learner repository (may be public; the only one a lab platform may publish) | learner pages (`index.html` at the root) and `data/` (learner data, `data-manifest.xlsx` from learner files only) |
| Coach pack | `pack/coach` | private coach repository (coaches only) | `coach-site/` (codes), `held-back/` (held-back + protected files), `reference-skills/`, evaluations, expected results, reference instructions, `data-manifest.xlsx` (all files), `deliveries.md`, `build/` (spec + data, gate secrets, deliveries, intake record, mapping note, brief copy or reference, `build-manifest.json`) |

Zips (`--zips DIR`): `<Name> <version>[ DRAFT] - learner.zip` and `<Name> <version>[ DRAFT] - coach (private).zip`.
A private repository does not by itself make GitHub Pages private; the coach site is opened from a clone or download.

## Format: three core challenges plus two bonus challenges

The spec holds five challenges, `n` 0–4. The engine labels and gates them:

| `n` | Shown as | File | Opens when | Its code does |
|---|---|---|---|---|
| 0 | Challenge 1 | `challenge-1.html` | always open | opens Challenge 2 (level 1) |
| 1 | Challenge 2 | `challenge-2.html` | level 1 | opens Challenge 3 (level 2) |
| 2 | Challenge 3 — last core challenge | `challenge-3.html` | level 2 | **finishes the hack**: opens both bonus challenges and `finish.html` (level 3) |
| 3 | Bonus challenge 1 (optional) | `bonus-1.html` | level 3 | marks Bonus 1 done (level 4) |
| 4 | Bonus challenge 2 (optional) | `bonus-2.html` | level 3 | marks Bonus 2 done (level 5; also level 4 when `bonus.bonus2_builds_on_bonus1` is true) |

Each code unwraps a *set* of level keys, so the two bonus codes work in either order. Content that needs both bonuses
(for example the "both bonuses done" blueprint) is encrypted with SHA-256 of the two level keys joined together.

## Modules

| Module | Role |
|---|---|
| `spec.py` | Loads the spec (`--spec`, else `$CHALLENGE_SPEC`, else `spec/content-spec.json`), owns the core/bonus labels, file names and gate levels (`label`, `fname`, `need`, `version`, `minutes`), and checks the fixed format: 5 challenges (3 core + 2 bonus), 5 personas, no skills in Challenge 1, a first core skill in Challenge 2, at most 3 core skills and 8 in total, a `VALIDATION: FAIL` stop in every skill, any `READINESS` check in a bonus, no bonus skill named by a core challenge, the main `output` diagram node built in Challenges 1–3, an `explain` list (1–5 items) and `requirements` on every challenge, the time budget (kickoff + core minutes + wrap-up ≤ `session_minutes`), control totals, diagram tags 0–4 with readable label lengths, no placeholders, no Azure/Foundry/Copilot Studio/Cowork/code-first/Power Automate terms (except tools an intake brief explicitly requires, listed in `included_tools` with the brief quote; never Azure or Foundry), and for an intake build: `platform_fit` (direct/convertible/partial; not-a-fit refused), the review-draft label, protected files held back (`release: null` only for them), a `broken_test` file, `control_totals.basis` on brief files, the `counts` shape (with `where` filters), known dictionary types, and `experience.sharepoint` as an object or null. `python3 $S/spec.py` prints the problems |
| `readability.py` | **Plain-language + requirements-only check** on the spec (so locked, encrypted text is covered). Learner text: Flesch-Kincaid grade per challenge (FAIL above 9, WARN above 8, WARN below 4, target 6–8) and per long field (FAIL above 12), sentence length (FAIL over 30 words, WARN over 20), a jargon/idiom list with plain swaps (FAIL; quoted words, `<q>` and `class="quoted"` spans are exempt), harder words with meaning-keeping swaps, passive voice (be/get + past participle only) and long words (WARN), click-path or step-by-step wording in main challenge text or the explainer (FAIL), and technical terms used before any "In plain terms" box explains them (WARN). Status tokens (`VALIDATION: FAIL`) and file names count as one word. Coach text: WARN only. Exit 1 on FAIL; `pack.py` runs it too |
| `new_gate.py` | Generates fresh random codes (`WORD-NNNN`, word from each challenge's `code_word`), master `COACH-PREVIEW-NNNN`, salt, storage key, level keys and the delivery record (D1). Refuses to overwrite unless `--new-delivery` (alias `--rotate`, `--force`): that retires the current code set, issues new codes, salt, storage key and level keys, records the delivery (`--delivery-id`, `--date`, `--note`) and, with `--out [--zips]`, rebuilds both packs |
| `gate.py` | AES-GCM page/row encryption (`enc`, `seal`, `slot`, `state_slot`), set-based PBKDF2-SHA256 key wrapping (200,000 iterations, AAD `lvl`), browser unlock script (progress pill, lock screens, nested seals) |
| `diagrams.py` | Solution diagram from `spec.diagram` + `spec.skills`: `solution(done, now, visible)`, `arch(levels)`, `ladder(levels)`, `from_levels`. Core parts are tagged CH 1–3, bonus parts BONUS 1–2. Redacts locked parts at build time |
| `blueprint.py` | Blueprint band on every page (`band`, `for_challenge`, `live_band` with one encrypted variant per progress state, `full` for coaches) |
| `layout.py`, `icons.py` | Fluent 2 CSS (learner blue, coach purple/teal via `body.coach`), navigation (core group, Hack complete, Bonus group), page shell, the tinted `explain()` "In plain terms" box, inline Fluent SVG icons |
| `gen.py`, `gen_extra.py` | Learner site: index, architecture, challenge-1..3, bonus-1..2, team, finish (Hack complete) |
| `coach.py`, `copykit.py` | Coach site: index (codes, full diagram, time budget, agenda), coach-1..3, coach-bonus-1..2 (each with an explainer preview), copy.html with Copy buttons |
| `pack.py` | Runs the spec and plain-language checks, then builds the two packs: data (XLSX + CSV copies; typed cells and a Data dictionary sheet from `dictionary`; `broken_test` file exempt from type enforcement; asserted control totals incl. category `counts` with optional `where` filters; Word files for `.docx` docs via `mdword.py`; packet txt; a learner data-manifest from learner files only and a coach copy of all files, with Source and Totals columns), both sites, evaluations, expected results, reference instructions, reference-skill zips, deliveries.md, the rebuild inputs in `coach/build/` and `build-manifest.json`; with `--zips`, the learner zip and the coach zip. Review drafts get draft marks everywhere |
| `mdword.py` | Markdown → Word (.docx) with real headings, Word lists, bold/italic/code and Word tables (standard library only) |
| `check_build.py` | Scans both packs and both zips. Learner pack and zip: no code (current or retired), master code, level key, skill name, paste text or instructions; no held-back or protected file name, content, row or column name (headers included); learner manifest lists learner files only; no coach page, coach link or gate secret file. Coach pack: rebuild inputs, delivery record and delivery stamp present. Zips: exactly one learner and one coach zip; the learner zip equals the learner pack; gate secrets only in the coach zip. Also: platform terms (honours `included_tools`; `coach/build/` exempt), built-in HTML well-formedness check, review-draft marks, explainer on Challenge 1, no old 00–04 page names, spoiler WARNs (personas and kickoff files skipped) |
| `test_unlock.js` | Node WebCrypto test: wrong code stays locked; each core code opens exactly its page; the Challenge 3 code opens both bonus pages and Hack complete; bonus codes add only their own level; the combined-key view needs both; every challenge page (decrypted) holds the explainer; master opens all; with `deliveries.json`, every retired delivery's codes open nothing |
| `render_png.py` | Writes every diagram view (one per progress state, plus coach views) as SVG and PNG (cairosvg, rsvg-convert or a Chromium browser) and runs a built-in SVG check: locked parts redacted and unlocked parts shown per learner state, no overlapping node boxes, labels inside the drawing. Without a renderer it reports "checked on SVG, not rendered" |

## Run

Every command runs from the run folder, with the scripts path in a variable. Scripts also take `--spec` (or
`$CHALLENGE_SPEC`), and default their outputs (`pack/`, `zips/`, `diagrams/`) to the spec folder's parent.

```bash
cd working/<slug>                      # the run folder: spec/content-spec.json and spec/data/*.csv already written
S=<skill folder>/scripts
export CHALLENGE_SPEC=spec/content-spec.json
python3 $S/spec.py                     # fix every problem it lists
python3 $S/readability.py              # fix every FAIL; review each WARN
python3 $S/new_gate.py --spec $CHALLENGE_SPEC --date YYYY-MM-DD
python3 $S/pack.py --out pack --zips zips
python3 $S/check_build.py pack --zips zips
node $S/test_unlock.js pack/learner spec/gate.json spec/deliveries.json
python3 $S/render_png.py diagrams      # SVG check must PASS; then look at every PNG
```

New cohort (new delivery):

```bash
python3 $S/new_gate.py --spec $CHALLENGE_SPEC --new-delivery --date YYYY-MM-DD --out pack --zips zips
python3 $S/check_build.py pack --zips zips
node $S/test_unlock.js pack/learner spec/gate.json spec/deliveries.json
```

Needs Python 3 with `cryptography` and `openpyxl`, and Node 18+ for the unlock test.
