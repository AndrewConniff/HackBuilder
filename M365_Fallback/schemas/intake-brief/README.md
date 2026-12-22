# Intake brief: shared input for both builders

The front-end intake tool writes one brief folder. The Azure builder (`az-01-conductor`) and the M365 fallback
(`m365-challenge-builder`) both read it, so outputs can be compared build for build.

## Folder layout (as of the 21 Dec 2026 sample)

| Part | Example | Role |
|---|---|---|
| Markdown brief | `demo-deploy-intake/01-requirements.md` | Authoritative: story, personas, requirements R1..Rn with acceptance, workflow, NFRs, learning objectives, critical failures, test prompts |
| Request JSON | `demo-deploy-intake/request.json` | schemaVersion, projectSlug, prompt, industry, businessUnits |
| Status JSON | `coordinator-run/coordinator_proposals.json` | Proposal status, approval and handoff flags |
| Traceability | `coordinator-run/requirements_traceability_matrix.csv` | BUS/LRN/CAP/VAL/ENV IDs, criticality, links |
| Data README | `README_sample_data_description.md` | File table, field guide, counts, traps, release rules |
| Data | `start/`, `heldback/`, `protected/` | Learner files, mid-session release, facilitator-only answer key |

Precedence on conflict: markdown brief > JSON > data README > inferred.

## Proposed additions
See `proposed-brief-improvements.md` (targetPlatform, policyTag, sessionMinutes, team size, per-requirement
criticality, a data types file, one request file). Agree them with the front-end owner before either builder relies on them.

## Build manifest
Every build writes `build-manifest.json` beside its output (template: `build-manifest.template.json`), so any
output can be traced to the exact brief files and builder version.
