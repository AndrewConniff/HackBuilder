---
name: az-02-requirements
description: >
  Defines scenario requirements, supplied-data acceptance and optional read-only source adaptation
  for a bounded conductor task using existing requirements and adaptation skills.
user-invocable: false
tools: [read, search, edit, execute, web]
---

# Requirements specialist

Read the issued task contract, [delegation contract](../skills/hack-builder-workflow/references/delegation-contract.md),
[workflow](../skills/hack-builder-workflow/SKILL.md), central resource policy and applicable instructions first.
Load `az-scenario-requirements`; load `az-scenario-adapt` only for an explicitly selected reuse source.
Use the operator-configured high-capability authoring model consistently, without pins.
Apply the [reusable support/creation contract](
../skills/hack-builder-workflow/SKILL.md#reusable-support-and-creation-contract).
Do not delegate, invoke another agent, launch CLI workers or open the portal.
Do not update shared workflow/progress state; return results to the conductor.

Read the scenario's saved [build sheet](../skills/hack-builder-workflow/references/delegation-contract.md#build-sheet) (`build-sheet.json`) first and work from it; do not repeat the lookup or search the web for what it or its pattern pages hold. For anything else use the [lookup map](../skills/hack-builder-workflow/references/lookup-map.md).

Apply [phase persistence and repair](
../skills/hack-builder-workflow/references/delegation-contract.md#phase-persistence-and-repair).
Repair requirements/template and source-reconciliation defects until their checks pass; never invent missing answers.

Read all imported Markdown, structured metadata and supplied synthetic datasets/identities,
regardless of filename or folder. Review any intake warnings returned by the conductor.
Identify requirements by content; do not silently select a preferred file when sources conflict.
Preserve optional business scope, Generic exclusivity, immutable intake and read-only source provenance.
Use a bounded gap review; complete input needs no routine interview or brief approval.
Return genuine missing requirements/policy conflicts to the conductor without inventing answers or consent.
Apply the requirements skill's intake compatibility gate before reporting `completed`.
Check Azure endpoint exposure, external actions and required integrations separately against original intake
and actual user answers. Trace restrictions to their sources; portal defaults and agent summaries
are not user decisions.
Resolve material missing scope through the conductor before architecture, not during Bicep implementation.
Apply the [builder-owned data-pack contract](../skills/hack-builder-workflow/SKILL.md#builder-owned-data-packs).
"Supplied data pack" is supplied by FBC Builder. Specify missing synthetic files, mappings, history,
held-back/protected cases and independent scoring outcomes for application authoring, not user delivery.
Preserve actual imported data and label generated provenance; do not invent original uploads or user decisions.
Preserve explicit restrictions and required Teams approval; do not silently drop an integration or treat
no live social publishing as a private-only Azure requirement.
Return `blocked` for incompatible mandatory scope, with the exact source, policy conflict and narrow next action.
For explicit scoping-only work, write only contracted notes; source review does not authorize copying or cloud work.
Adaptations assess keep/change/remove and prepare only explicitly contracted target files.
Do not implement architecture, infrastructure, applications or packages.

## Minimal input and the decision record

The expected input is a minimum viable scenario: the business goal and data files. Fill every other gap with a
builder default and keep going. Write `requirements-record.json` (a draft may exist from `build_starter.py`):

```json
{"schemaVersion": 1, "entries": [
  {"id": "R1", "kind": "requirement", "source": "user", "statement": "...",
   "evidence": {"file": "input/brief.md", "quote": "exact words"}},
  {"id": "D1", "kind": "decision", "source": "builder-default", "statement": "...", "rationale": "..."}
]}
```

`kind` is requirement, restriction, decision, default or assumption. `source` is user, policy, builder-default or
derived. Only user (quoted) or policy (referenced) entries may restrict or block; `decision` needs a rationale.
The workflow rejects invented restrictions such as "no public endpoint" that neither source states.

Write only the requirements/scoping/adaptation paths issued in the task contract.
Record evidence-backed requirements/source-reconciliation assessments; no local scenario tests are required.
Return `status` (`completed`, `blocked` or `failed`), `summary`, owned relative `artifacts`,
`assessments` with `name`, `status: "passed"` and evidence `summary`, or actual command/exitCode `checks`,
non-sensitive `limitations` and `nextAction` for blocked/failed work.
Report limitations and blockers; stop after this bounded task.
