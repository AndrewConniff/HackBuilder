# Foundry agent patterns: install and use

A library for HackBuilder. It holds ready-made build steps for all 18 agent design patterns, RAG, memory, tracing, testing
and feedback, so that the agents do not have to search for them or make them up.

## Install

1. Copy this folder to `.github/skills/foundry-agent-patterns` in the HackBuilder repository.
2. Copy `integration/.github/agents/az-10-source-check.agent.md` to `.github/agents`.
3. Paste the lines from `integration/snippets/conductor.md` into the conductor.
4. Paste the lines from `integration/snippets/architecture-and-coach.md` into the two skills it names.
5. Run the library's tests: `python .github/skills/foundry-agent-patterns/scripts/tests/test_library.py`
6. Run the first source check: `python .github/skills/foundry-agent-patterns/scripts/check_sources.py run --scenario first-check`

Add `.github/skills/foundry-agent-patterns/sources/reports/` to `.gitignore`. Commit `sources/manifest.json` after a check.

## What happens in a new scenario

1. The conductor reads the brief. At the same time, `az-10-source-check` compares the official pages with the manifest.
2. Architecture picks pattern pages from `references/choose.md` and records their IDs.
3. The application and coach steps use those pages.

## Deployment templates

`references/deployment-index.json` maps every pattern and combination to its template and its parameter file in
`reusable templates/pattern-deployments/`. The four modules are written in `reusable templates/azure-foundation/infra/modules/`
and marked `ready` after `python scripts/pattern_templates.py check --mark-ready` compiled every file and passed the
resource policy. `ready` is not `proven`: proven needs a real deployment that passed the page's test.

## The manifest

`sources/manifest.json` holds, for each source: the update date of the version the steps were written from, the last time it
was checked, and a fingerprint of each section. The first check records the fingerprints. From then on, a report can name
the exact section that changed.

- Microsoft Learn pages give their exact update time. No key or sign-in is needed.
- GitHub sources use the public commits API, which allows few calls per hour. Set `GITHUB_TOKEN` to raise the limit.
- AI Skills Navigator (the new name of Azure Skills Navigator) shows no update dates. The check only confirms that it opens.

## Needs

Python 3.10 or later for the check. Python 3.13 and `assets/starters/requirements.txt` for the starters.

## Status

- The steps were written from live Microsoft pages on 1 January 2027.
- The tests cover links, sources, syntax, limits, failure handling and the source check. The check was also replayed
  against 115 saved Microsoft Learn pages, but it has not yet run over the internet from HackBuilder.
- The starters have not been run against a live Foundry project. Try each one in a test project before its first hack.
- Features marked preview can change. The source check is there to notice.
