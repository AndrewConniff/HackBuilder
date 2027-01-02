# M365 document and workbook shells

Reusable source templates, not a completed challenge, CIE site, answer key or approved experience.
Default to Copilot Chat, Word and Excel. No agents, preview features, Azure resources or tenant changes are implied.
Follow the [M365 platform/delivery rules][policy] and [clear-writing standard][writing].

## Generate

Run from the FBC Builder checkout with the existing isolated M365 Python environment:

```powershell
python "reusable templates\m365-document-shells\build_shells.py" --output "<new-output-folder>"
```

The parent must exist and the output folder must be new. No files are deleted or replaced.
This produces:

- `business-brief.docx`: decision, sourced facts, recommendation, open questions and human review.
- `work-items.xlsx`: an Excel table with preserved text IDs, numeric quantities, a data dictionary,
  frozen headers and plain-language cell notes explaining fields.

Edit the Markdown/CSV source for the incoming business scope, using supplied synthetic identities and data.
If the columns change, adapt the small workbook adapter and dictionary together.
Avoid jargon; keep essential instructions visible rather than only in a cell note/tooltip.
These two illustrative work items contain no invented companies or people and no expected solution.
No formulas, macros, credentials, protected material or coach answers are embedded.

## Reuse and dependencies

Word generation calls the canonical [Markdown-to-Word writer][word] directly; it does not fork Office XML generation.
Excel uses `openpyxl`, already declared in the existing M365 authoring profile.
The full pack generator is intentionally not imported: it parses CLI arguments and executes a full build on import.
Run this generator from the checkout so the canonical writer is available; generated Office files are portable.
No Azure CLI, azd, Bicep, Node, Docker or Office desktop installation is needed for this generator.
Use the [existing M365 setup][setup] for a missing package; do not change a shared interpreter.

For complete experiences, reuse the canonical [content specifications and delivery engine][library].
Keep learner and private coach outputs separate. Do not place protected data into these generic shells.
Local tests can inspect generated Office contents; they do not prove Copilot results, tenant licensing,
browser/desktop rendering, Skillable import or cohort usability.

[policy]: ../../.github/skills/copilot-agent-challenge-builder/SKILL.md
[writing]: ../../.github/skills/hack-builder-workflow/references/challenge-authoring.md
[word]: ../../.github/skills/copilot-agent-challenge-builder/scripts/mdword.py
[setup]: ../../.github/skills/copilot-agent-challenge-builder/references/platform-github-copilot.md
[library]: ../../Design%20Patterns/M365/README.md
