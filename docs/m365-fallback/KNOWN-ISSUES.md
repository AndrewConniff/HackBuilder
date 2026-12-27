# Known issues in copilot-agent-challenge-builder 1.3.0

From the end-to-end test on a sample intake brief (22 Dec 2026). The two leaks and 22 problems found in 1.2.0 are fixed. None of these is a leak.

## Open problems

Each fix is written to work for any scenario.

| # | Severity | File / section | What happened | Generic fix |
|---|---|---|---|---|
| N1 | Medium | intake-brief-rules §3 (criticality) | Rule (b), "links to a critical item", also fires on items that already have their own lower criticality: a High BUS or VAL linked to a Critical one. Following it literally makes almost every linked item critical | Say that a criticality the brief states for an item wins; apply (b) and (c) only to items with no stated criticality. Also say how to read non-critical labels such as "Assessed", "Required" or "High" |
| N2 | Medium | intake-brief-rules §2.2 (verdicts) | A timing NFR ("notify as soon as a record is classified", "within 15 minutes") met by a person acting after each batch could be read as "with a person acting" (convertible) or as a stand-in (partial). The fit verdict depends on which | State it directly. When the brief measures the order or behaviour of a timing target and the record carries timestamps, a person acting after the agent's output is "with a person acting". When it measures elapsed time a person can't reliably meet, it is a stand-in |
| N3 | Low | content-spec-schema `control_totals.basis`; pack.py manifest Totals | The basis is set once per file, but rows can be stated while sums are always counted (and counts may come from reference counts). The manifest says "stated in the brief" next to a counted sum | Record a basis per total (rows, sums, counts), or always label sums "counted" in the manifests and expected results |
| N4 | Low | intake-brief-rules §4.5.1 | "Draw from every start table" is unclear for small reference tables (catalogue, FAQ, contacts) that the answer key doesn't score | Say "every start record table the answer key scores; reference and lookup tables are given whole" |
| N5 | Low | check_build.py, spoiler WARN | A later diagram node title that appears in the kickoff story or scope text on the index is still flagged | Also skip titles that appear in fields visible at kickoff (story, scope, level-0 policy) |
| N6 | Low | readability.py / writing rules | The "below grade 4" WARN fires on text that follows the 20-word, everyday-word rules. It is applied to challenges but not to Story or Personas (3.6 and 2.8 here) | Apply it the same way everywhere, and match the target range to the sentence rule, or demote it to a note |
| N7 | Low–Medium | pack.py and new_gate.py, zip names | A new delivery rebuilds the zips under the same names and overwrites the earlier delivery's zips. A stale zip can't be told apart by its name | Put the delivery id or code set id in both zip names, or in a learner-visible stamp and the README, and have `check_build` compare it with `gate.json` |
| N8 | Low | check_build.py (zip check) | It extracts the learner zip into the system temp folder (`tempfile`), which fails or is not allowed in sandboxes that block it. I worked around it with `TMPDIR` set under the run folder | Read the zip in memory, or extract it under the run folder |
| N9 | Low | new_gate.py `--out` | Its code-set summary is buffered and printed after the `pack.py` output when redirected, so the log order is misleading | Flush stdout before starting the rebuild |
| N10 | Low–Medium | spec.py / check_build.py (leaks) | A learner file's dictionary text named a held-back file. `check_build` caught it, but only after a full build. A held-back ID prefix in learner text (a spoiler) is not detected at all | Make `spec.py` scan learner files' `purpose` and `dictionary` text for held-back or protected names, and have `check_build` WARN on ID prefixes that only held-back data uses |
| N11 | Low | SKILL.md §6 (HTML validation) | It says to run the html skill's validator "if available", but gives no way to find or run it. I found it only by loading the `html` skill | Say "load the `html` skill and run its `scripts/validate.py` on every page", and report the per-page status |
| N12 | Low | intake-brief-rules §1.4 (draft marks) | CSV copies of learner workbooks carry no draft mark, and can't without changing the data. The rule says every workbook and data file is marked | Say CSV copies are exempt (the manifest and README carry the mark), or turn off CSV copies for review drafts |


## Not tested yet

- How the agent behaves in a real Agent Builder tenant:
  - classification accuracy, batches, and whether the skills really emit `VALIDATION: FAIL`;
  - Code interpreter counts;
  - the limits of 8 skills, 8,000 characters and 20,000 characters, beyond the static checks.
- Teams channel approvals and red-note posting, list permissions, and resetting Teams approval history.
- Unlocking in a real browser and how the pages look. Only Node WebCrypto ran (`test_unlock.js`).
- Diagram appearance. The SVG check passed, but no PNG renderer or browser was available, so I couldn't look at any view.
- Opening the .xlsx and .docx files in Excel or Word. I checked them with openpyxl and by reading the XML.
- Repository push, the GitHub Pages visibility behaviour, a SharePoint upload with size checks, and the `output/` handover. All are forbidden in this test.
- Timings with real teams (the 170/180-minute plan and the batch sizing).
