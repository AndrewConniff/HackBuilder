# Lookup map

Where to go for each question. Every agent reads the scenario's `build-sheet.json` first; this page is for anything the
sheet does not answer. Use the command or file shown. Do not search the web for what one of them holds.

| Question | Go to |
| --- | --- |
| What is the business type, industry, story and challenge outline? | `build-sheet.json` (made once by `python scripts\build_sheet.py <slug>`) |
| What must the user confirm? | `askTheUser` in the sheet; record each answer with `build_sheet.py <slug> answer <n> "<answer>"` |
| Another business pattern than the one chosen | `python .github/skills/industry-solution-library/scripts/find.py "<brief>" --pattern BP05`, then `build_sheet.py <slug> --force --pattern BP05`. The sheet lists the next three |
| Which agent design pattern fits | [choose.md](../../foundry-agent-patterns/references/choose.md), then the pattern page named there |
| Steps, agent instructions, starter code and the failure test for a pattern | The page in `.github/skills/foundry-agent-patterns/references/`, named in the sheet's `deployment.pages` |
| Resources, roles and the template for a pattern or combination | `python .github/skills/foundry-agent-patterns/scripts/plan.py <IDs>`; the files in `reusable templates/pattern-deployments/` |
| Set a scenario's pattern switches | `python scripts\pattern_templates.py apply <slug>` |
| Does every pattern compile and pass the policy | `python scripts\pattern_templates.py check` |
| Is a resource, SKU or cap allowed | [allowed-azure-resources.md](allowed-azure-resources.md) and `python scripts\resource_policy.py <compiled.json>` |
| Is a region allowed | `python scripts\regions.py check --region <name> --template <compiled.json>` |
| Which photo is in a slot, and what does it show | `picturesShow` in the sheet. Never open the image files to find out |
| A different photo | `python .github/skills/industry-solution-library/scripts/photos.py find "<words>"`, then `photos.py use <photo> <hero\|story\|signin\|agent> generated-scenarios/<slug>`; all photos in [photo-index.md](../../industry-solution-library/references/photo-index.md) |
| Add an approved real photo | `python .github/skills/industry-solution-library/scripts/add_photo.py` (needs an approver) |
| Were the pictures AI-generated, and what must be declared | [pictures.md](../../industry-solution-library/references/pictures.md#ai-generated-pictures) |
| Customer examples for the story | `customerStories` in the sheet. Never use a customer's name, logo or numbers for the company in the hack |
| Are the official Foundry sources behind the pages still current | `az-10-source-check` (started by the conductor once per new scenario); `check_sources.py` reports |
| Draft the lab package and the GitHub files before approval | `python scripts\draft_package.py start\|refresh\|status\|mark\|promote <slug>`; rules in [parallel-build.md](parallel-build.md) |
| Does the scenario file, app and learner text pass | `python scripts\hack_spec.py check <slug>` |
| Anything about deployment, consent or approval | [SKILL.md](../SKILL.md) and the [delegation contract](delegation-contract.md) |
| A point no page above covers | Search Microsoft Learn once, then save the link with `build_sheet.py <slug> link <url> --about "<the point>"` |

If `build-sheet.json` is missing, run `python scripts\build_sheet.py <slug>` once. Never repeat the lookup by hand, and never
edit the sheet; the conductor refreshes it with `--force` only when the brief, industry or pattern changes.
