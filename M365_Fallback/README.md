# M365 challenge builder: integration package

Version 1.3.0 · 22 Dec 2026 · Andrew Conniff

Adds the **Microsoft 365 Copilot agents fallback** to the hack builder repo. It reads the same intake brief as the
Azure builder and produces a gated hack (3 core + 2 bonus challenges) built on Agent Builder, SharePoint, Excel and Teams.

## What to copy where (merge into the repo root)

| From this package | To the repo | What it is |
|---|---|---|
| `.github/skills/copilot-agent-challenge-builder/` | same path | The skill: rules, engine scripts, spec template, intake-brief rules, GitHub platform notes, favicon set |
| `.github/agents/m365-challenge-builder.agent.md` | same path | Custom agent that runs the skill from a brief |
| `schemas/intake-brief/` | same path | Shared brief layout, proposed brief fields, build-manifest template |
| `docs/m365-fallback/` | same path | Known issues and `.gitignore` lines to add |
| `package-manifest.json` | keep with the release | Every file in this package with its size and SHA-256 |

The favicon set is in `.github/skills/copilot-agent-challenge-builder/assets/favicon/`; its README shows the `<head>` lines.

## Setup
1. Merge the folders above on a branch; append `docs/m365-fallback/gitignore-additions.txt` to `.gitignore`.
2. Python 3.10+ with `openpyxl` and `cryptography`; Node 18+.
3. In VS Code agent mode, choose **m365-challenge-builder** and say "build the M365 version from <brief folder>".

## Status
- Each build makes a **learner pack** (learner repo, may be public) and a **coach pack** (private coach repo, MTT/coach
  team only). This is separate from the Azure version's repo. See `references/platform-github-copilot.md` in the skill.
- End-to-end test on a real brief: every check passed, no leaks in the learner pack, and code rotation for a new cohort works.
- 12 minor open problems (none are leaks) are in `docs/m365-fallback/KNOWN-ISSUES.md`.
- Never commit `gate.json`, `.levelkeys.json` or the coach pack anywhere except the private coach repo.
