# M365 design patterns

Consult this folder after checking the incoming brief's M365 platform fit.
Follow the [library reuse/evidence contract](../README.md).

## Applicable restrictions

- [M365 platform, feature and Skillable delivery rules][m365-policy].
- [Intake fit, requirement mapping and protected-data rules][intake].
- [Repository execution and delivery setup][platform].
- [Shared clear-writing and challenge structure standard][writing].

These are the applicable M365 constraints, not a separate Azure resource allowance.
The [FBC Azure resource policy][azure-policy] governs the separate Azure workflow; it does not authorize
Azure resources, Bicep or Foundry inside this M365 experience.
No M365-specific Skillable Azure-resource allowlist is defined here.

Default to Copilot Chat and Microsoft 365 apps. Agents, other new tools and preview features require the
explicit requests and current feature/licensing evidence defined by the canonical M365 workflow.
Keep its not-a-fit/partial-fit rules, private coach boundary and separate publication decisions.
Do not import Foundry deployment or suitability gates into M365.

## Available assets

| Asset | Reuse | Evidence status |
| --- | --- | --- |
| [Copilot-first content specification][copilot-template] | Scenario-neutral authoring skeleton | Candidate |
| [Explicit-agent content specification][agent-template] | Only for a requested agent experience | Candidate |
| [Delivery engine][m365-policy] | Skillable Markdown, CIE site and private coach pack | Existing tooling |
| [Word/Excel shells][office-shells] | Neutral business brief and typed work-item workbook | Locally tested component |
| Complete successful experience designs | None curated yet | No qualifying retained execution evidence found |

Use the canonical templates in place; do not fork the delivery engine or duplicate it here.
Add sanitized successful experience designs in named subfolders when their evidence is retained.
Record the apps, licensing, data shape, workflow, tested delivery format and limitations.
Keep source data permission and learner/coach separation intact.
Never copy old unlock codes, held-back/protected data, answer keys, tenant identities or private coach content.

Reusing a pattern does not prove availability in another event tenant, Skillable import or a live cohort test.
Run the existing relevant content/build/separation checks; record tenant checks separately.
Do not add Azure CLI, azd, Bicep, Docker or an Azure deployment merely to author an M365 experience.

[m365-policy]: ../../.github/skills/copilot-agent-challenge-builder/SKILL.md
[intake]: ../../.github/skills/copilot-agent-challenge-builder/references/intake-brief-rules.md
[platform]: ../../.github/skills/copilot-agent-challenge-builder/references/platform-github-copilot.md
[writing]: ../../.github/skills/hack-builder-workflow/references/challenge-authoring.md
[azure-policy]: ../../.github/skills/hack-builder-workflow/references/allowed-azure-resources.md
[copilot-template]: ../../.github/skills/copilot-agent-challenge-builder/references/copilot-content-spec-template.json
[agent-template]: ../../.github/skills/copilot-agent-challenge-builder/references/content-spec-template.json
[office-shells]: ../../reusable%20templates/m365-document-shells/README.md
