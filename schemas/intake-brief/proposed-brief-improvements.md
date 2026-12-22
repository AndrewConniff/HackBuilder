# Intake brief: suggested improvements

Based on a test build from the Harbor & Pine brief (harbor-pine-sample-data2) through the Microsoft 365 challenge builder, 21 Dec 2026. These changes would let both builders (the Azure/GitHub tool and the M365 fallback) read the brief the same way, with less guessing.

## 1. Add machine-readable fields to request.json

| Field | Example | Why |
|---|---|---|
| `targetPlatform` | `"open"`, `"m365-agents"`, `"copilot-studio"`, `"foundry"` | Decides direct / convert / not a fit without reading prose |
| `policyTag` (box) | `"FBC"` | Tells each builder which lab box and restrictions apply (FBC is the default) |
| `sessionMinutes` | `180` | The 3 core challenges are sized against this |
| `kickoffMinutes`, `wrapupMinutes` | `15`, `20` | Today the builder has to guess the split |
| `teamCount`, `teamSize` | `4`, `5` | Sizes approvals, roles and data workload |
| `requiredTools` | `["Microsoft Teams"]` | Tools the customer requires, as opposed to tools teams may choose |
| `briefVersion`, `state` | `3`, `"pending-approval"` | Lets builds record exactly which brief they came from |

## 2. Keep one request file

The brief folder had two request files (`request.json` and `scenario_request.json`) with different prompt wording, and a slug that differed from the markdown brief. Keep one, or mark the other as superseded. The slug should match across all files.

## 3. Give each requirement a criticality and links

Add **Critical (yes/no)** and **Linked IDs** columns to the R1–Rn table, and include the R rows in the traceability CSV. Today criticality exists only on BUS/VAL rows, so a builder can't tell which requirements must be in the core challenges.

Also rename the proposed refinements (currently "R1–R3") to something like **REF-1–REF-3** so they don't collide with the requirement IDs.

## 4. Add a data types file

Add one JSON schema/types file per data pack, listing for every column: type (text, ID, whole number, decimal, date, date-time + time zone, yes/no, choice), allowed values, and a one-line meaning. The M365 build turns every table into an Excel workbook with a data dictionary, and today all types have to be inferred.

## 5. Make the data pack match its README

- The held-back zipper file's columns differ from the README field guide (for example `likes_or_reactions` vs `likes`, plus a `channel` column).
- The answer key notes for one injury record say "route to Legal and Safety", but `escalate_to` lists one owner. The brief says both injury records go to Product Safety.
- `reference_counts.csv` has no stated row count ("n/a").

A short self-check before handoff (columns match the field guide, counts match the README) would catch these.

## 6. Make every acceptance test checkable

- R7 asks for counts by product, but the reference counts have no product dimension. Add one, or drop it from R7.
- The category labels needed to match the summary counts exist only in the protected answer key. Either give learners the category list or say it is part of the challenge.
- "Top themes" has no reference to check against.
- The VAL-01 agreement threshold is still open (proposed 90%).

## 7. Size the work to the session

- 105 yellow records need human approval, in a roughly 3-hour session. Say how many approvals a team must show (for example "at least 10").
- Give the held-back release a session time (for example "at minute 120"), not just story time ("Wednesday 16 September").
- Mark which learning experiences must be in the core and which can be bonus. In this test, Adapt (the zipper week, R8) is critical but landed in Bonus 1, which most teams won't reach.

## 8. List the team roles

The brief has 2 participant personas (builder and approver) for teams of about 5. List the work for every team member (for example data steward, tester, presenter), or say the builder should derive them.

## 9. Say how approvals and alerts happen

"Approvals in Teams" could mean the Approvals app, a channel post, or a list. Say which. Also say whether "notify within 15 minutes" may be done by a person. For an M365 agent build it must be, because agents can't send on their own.

## 10. Keep test prompts verbatim

Sample prompts should match the data exactly (for example, keep the quotes and emoji in the sarcasm example), so expected outcomes can be checked against the answer key.
