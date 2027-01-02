# Parallel build

Goal: when the Azure deployment works, everything else is already finished. Only the parts that changed are built again.

**Canary build:** the first compiled build of the reference solution, and its first test deployment. It may still fail. Its
templates, data and scripts are good enough to draft the lab package from.

## Lanes

The conductor starts lanes 2 to 4 as background tasks and keeps working on lane 1. Each lane writes only to its own folder.

| Lane | Starts when | Does | Writes to |
| --- | --- | --- | --- |
| 1. Azure | The build sheet and `hack-spec.json` are ready | Compile, check the policy, deploy after approval, fix, run the live check | The scenario |
| 2. Story and challenges | Same moment as lane 1 | The four learner pages, then the coach guide with exact steps from the pattern pages | `packages-draft/hack`, `packages-draft/coach-guide` |
| 3. Lab package | The canary build compiles | `azuredeploy.json`, `Deploy.ps1`, `Initialize.ps1`, data, app files and manifests, for learners and for the coach | `packages-draft/assets` |
| 4. GitHub | Same moment as lane 3 | The repository README, licence notes, release notes and the file list for the upload | `packages-draft/repository` |

Lane 2 does not wait for Azure. Lane 3 waits only for a successful compile, not for a successful deployment.

## Look up, do not search

Every lane starts from the saved build sheet (`python scripts\build_sheet.py <slug>`, which runs
`industry-solution-library/scripts/find.py` once) and the deployment plan inside it
(`foundry-agent-patterns/scripts/plan.py`). Search the web only for a point that no page covers, and record the link with
`build_sheet.py <slug> link`.

## The draft record

`packages-draft/draft-manifest.json` lists every part, with the fingerprint of each input it was made from:

```json
{
  "schemaVersion": 1,
  "status": "draft",
  "canary": "<fingerprint of infra, data and app>",
  "parts": [
    {
      "name": "learner-template",
      "files": ["assets/learner/azuredeploy.json"],
      "inputs": {"infra/main.bicep": "<sha256>"},
      "state": "current"
    }
  ]
}
```

## When something changes

After each fix in lane 1, compare the fingerprints. Build again only what is out of date.

| What changed | Build again |
| --- | --- |
| Bicep, model or region | Both `azuredeploy.json` files, `Deploy.ps1`, the manifests, and any step that names a resource |
| Data | The data folders, expected results, and sample answers in the coach guide |
| Agent instructions or tools | The coach guide and the coach assets |
| App files or pictures | The app folders in both asset folders |
| A pattern page, after the source check | The coach steps from that page |
| The story, names or business pattern | The learner pages and the README |
| The design pattern itself | Stop lanes 2 to 4 and start them again from the new plan |

## The release

1. The live check passes, and lane 1 reports the confirmed fingerprint.
2. Build the out-of-date parts again, until every part is `current`.
3. The user approves the working scenario.
4. Move the drafts to `packages`, and build the final package with `package_skillable.py` and its validators.
5. Put the live results into the coach guide: real names, real output, real timings. Remove every placeholder.
6. The user approves the GitHub upload. Upload once.

## What stays the same

- The three approvals: Azure deployment, working scenario, GitHub upload. Drafting early replaces none of them.
- A draft is never uploaded, never called validated, and never counts as proof that something works.
- `check_approval` still guards `package_skillable.py`, `record-packages` and the upload.
- Learner drafts hold no agent instructions, expected answers or coach text. The leak check also runs on drafts.
- If a lane fails, the others continue. Lane 1 never waits for a draft.
- On resume, read the draft record first. Never start a second copy of a lane.

## Commands

```text
python scripts\draft_package.py start <slug>          scaffold the pages and build every draft part once
python scripts\draft_package.py refresh <slug>        rebuild only the parts whose inputs changed
python scripts\draft_package.py status <slug>         each part: current, outdated or failed; leaks in drafts
python scripts\draft_package.py mark <slug> <part>    an authored part (learner-pages, coach-guide) was rewritten
python scripts\draft_package.py promote <slug>        after approval: move the pages, build and validate the package
```

Parts are `learner-pages`, `coach-guide`, `<challenger|coach>-<template|scripts|data|app|spec|readme>` and `repository`.
The script rebuilds asset parts itself. The two authored parts are written by the story lane; the script only flags them.

Where this is wired: `packages-draft` is excluded from the approval fingerprint (`hack_workflow.py`, `agent_workflow.py`,
the portal exports) and from Git (`.gitignore`); `fast_build.pages` can write to it; the conductor, `HackCreator Agent`,
`AGENTS.md`, this skill, `azure-foundry-hack-builder` and `skillable-lod-authoring` say "drafts only before suitability
approval". Tests: `scripts/tests/test_draft_package.py`.