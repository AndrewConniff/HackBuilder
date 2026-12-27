# Running this skill in GitHub Copilot

The independent Copilot-first workflow in `SKILL.md` takes precedence over the historical agent-specific
instructions below. It writes one public-capable learner pack with Skillable Markdown folders and `CIE/`,
plus a separate private coach pack. The portal does not yet select this builder or expose feature choices.
The organizer supplies and verifies the M365 tenant, accounts and licenses; the package does not deploy them.
Check feature status using current official sources for every build. Public Markdown pages are independently
readable, so CIE checkpoints are for pacing, not confidentiality.

SKILL.md was written in Microsoft 365 Copilot Cowork. Where it names a Cowork tool or folder, use the equivalent below.
Nothing else changes: the rules, engine scripts, checks and outputs are the same on both platforms.

| SKILL.md says | In GitHub Copilot, do this |
|---|---|
| `AskUserQuestion` / ask once in one question set | Ask the user in chat, all questions in one message, and wait |
| `working/<slug>/` | `generated-scenarios/<slug>/m365-fallback/` (legacy compatibility path; git-ignored) |
| Hand over the two packs / zips | `pack/learner` goes to the **learner repository**; `pack/coach` goes to the **private coach repository**. Push only when the user asks and names both repos; otherwise give the paths |
| Optional SharePoint upload (coach material, restricted) | **User action.** List the files and sizes so the user can compare after uploading |
| Read a OneDrive/SharePoint folder URL | Ask the user to sync or download the brief folder and give a local path |
| Validate HTML with the `html` skill | Run any installed HTML validator; otherwise say it was not run |
| Memory, Teams, email | Not used by this skill |

## Run the scripts

From the run folder (the folder that holds `spec/`), with `S=<repo>/.github/skills/copilot-agent-challenge-builder/scripts`
and `CHALLENGE_SPEC=spec/content-spec.json`, run the commands in SKILL.md as `python $S/<script>.py` and
`node $S/test_unlock.js`.

Requirements: Python 3.10+ with `openpyxl` and `cryptography` (optional: `cairosvg` for diagram PNGs), and Node 18+.

## Two repositories for this output

This M365 output always goes to two repositories, separate from the repository the Azure version is deployed to:

| Repository | Visibility | Gets |
|---|---|---|
| Learner repo | Public or lab-platform visible | `pack/learner`: Skillable Markdown, learner data and the `CIE/` site |
| Coach repo | **Private**, MTT/coach GitHub team only | `pack/coach`: coach site with codes, answer key, held-back files, reference skills, expected results, delivery records, and `build/` (spec, data, `gate.json`, `.levelkeys.json`, intake record, mapping note, build manifest) |

- The coach opens the coach site from a clone or download (`index.html`); a private repo does not by itself make GitHub Pages private.
- Codes and keys never go in the learner repo, any public repo, or the Azure version's repo. A lab platform that publishes a repo gets only the learner repo.
- New cohort: run the new-delivery command in SKILL.md, then push both packs again. Old codes stop working; the coach repo keeps every delivery record.
- Run `check_build.py` on both packs and both zips before any push.
