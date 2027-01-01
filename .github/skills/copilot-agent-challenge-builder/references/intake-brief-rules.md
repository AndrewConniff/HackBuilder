# Intake brief rules (input **c**)

An **intake brief** is the output of a front-end intake tool: a folder with a markdown requirements brief, one or
more JSON files and a data pack. The same brief also feeds a separate GitHub/Azure builder. This skill builds the
**Microsoft 365 version** ("fallback M365 version") from the same input, so both builds can be compared.

These rules add to the rest of the skill. All v1.1 rules still apply: 3 core + 2 bonus challenges, plain language
(grade 6–8), requirements not steps, the "In plain terms" box, the leak checks and the gating.

**Keep the engine scenario-neutral.** Nothing from any brief (company, product, people, data, numbers) goes into the
skill's own files. Brief content goes only into `working/<slug>/` for that run.

Run order for input (c): **0 recognise → 1 read → 2 platform fit → 3 scope → 4 data → 5 convert to M365 → 6 checks.**

## Tool default: no agents or Cowork unless asked

Write challenges for **Copilot Chat and Copilot in Microsoft 365 apps** (`experience.mode: "copilot"`, `agent: null`,
empty `skills`). **Agents** (Agent Builder and agent skills) and **Copilot Cowork** are separate options, each used
only when asked: the portal's `m365Options` in `request.json` (`agents`, `cowork`) or an exact sentence in the brief.
Naming Microsoft 365 Copilot, or leaving the tool open, asks for neither.

- Without an agent request, read every Agent Builder capability, mapping and rule below as a person using Copilot
  Chat or Copilot in an app with the team files: instructions become the challenge requirements, skills become a
  written prompt and checklist, and hard rules become coach pass rules.
- With agents requested, use `experience.mode: "agent"` with `experience.request_quote` and the legacy agent workflow.
- With Cowork requested, add a `features` entry (`kind: "other"`, `request_quote`) and an `included_tools` entry, and
  add its tenant setup to the coach prerequisites. The FBC workbook sets up the tenant (including Cowork
  usage-based billing), so assume it works; don't block the build or add caveats about it.
- For a portal selection, quote it as `Include agents (portal selection)` or `Include Cowork (portal selection)`.

---

## 0. Recognise an intake brief

Treat the input as an intake brief when the folder (local path, or a OneDrive/SharePoint folder URL) holds most of:

| Part | Typical name / shape | Role |
|---|---|---|
| Markdown brief | `*/01-requirements.md` or similar: a Project Overview table, a problem paragraph, Personas and scope, Functional Requirements (`R1..Rn` + acceptance), agentic workflow, security and data, NFRs, learning objectives + validation IDs, critical failures, decisions/open items, test prompts | **THE BRIEF** (authoritative) |
| JSON files | `request.json`, `scenario_request.json`, `*proposals*.json`, schema/type files, others | Metadata, status flags, data types |
| Data README | `README*data*.md`: file table, field guide, expected distributions, traps, held-back curveball, learning experiences, confirmed decisions | Column meanings, counts, release rules |
| Data folders | `start/` (given to learners), `heldback/` (released mid-challenge), `protected/` (answer key + reference counts) | The data pack. A prose file in a data folder is a document (role `doc`), not data |
| Traceability | `*traceability*.csv` | Requirement/learning/validation IDs, links between them, and criticality |
| Reports | run logs or reports the intake tool wrote about its own run (for example `*run_report*.md`) | Role `report`: read for open items and IDs; never learner content |

Copy the whole folder into `working/<slug>/intake/` **with its original layout** (same subfolders and file names) and never edit those copies. The coach pack keeps this copy in `coach/build/intake/` so a coach can rebuild. For a OneDrive/SharePoint URL, read
the files with the file tools first. If the markdown brief is missing, stop and ask for it: the JSON and data alone are
not enough to build from.

---

## 1. Read the brief

### 1.1 Authority and precedence

| Source | Authoritative for |
|---|---|
| Markdown brief | Story, problem, personas, requirements, scope, acceptance, guardrails, learning objectives, test prompts, critical failures |
| JSON files | Metadata: slug, industry, business units, prompt, services/pillars/domains, approval and handoff flags, state; data types when a schema/type file is present |
| Data README | Column meanings, record counts, distributions, traps, which files are start / held back / protected |
| Inferred | Anything none of the above states |

**On conflict: markdown brief > JSON > README > inferred.** Never drop a conflict silently: list it in the mapping
note under **Conflicts** (what each source says, which one won, why).

### 1.2 Read every JSON file

Read every `*.json` anywhere in the brief folder and give each one a role:

| Role | How to recognise it | What to take |
|---|---|---|
| `request` | `schemaVersion`, `projectSlug`, `prompt`, `industry`, `businessUnits` | slug, industry, business units, prompt text, services/pillars/domains |
| `proposals-status` | sections with `summary`, `recommendations`, `questions`, `citations`, `status`, `handoffAuthorized`, `releaseAuthorized` | state per section, open questions, approval/handoff flags |
| `schema-types` | field lists with types, formats or allowed values for data files | data types and allowed values (highest priority for types, see 4.2) |
| `other` | anything else | list it with its top-level keys; never ignore it |

An unknown JSON file is **listed, not ignored**. If two JSON files with **different** roles disagree, the more specific
one wins (a schema file beats a request for types; a proposals/status file beats a request for approval state) and the
conflict is recorded.

**Two files with the same role** (for example two request files) that disagree: the file stored with the markdown
brief (same folder) wins; if neither or both are, the newest by stated version or date wins. Record the other in
`intake.json` as superseded (`"superseded_by": "<path>"`) and list every difference in the mapping note under
**Conflicts**. If neither placement nor a version or date decides it, ask the CSM/MTT and say which one you used.

### 1.3 Intake record — `working/<slug>/intake.json`

Write it before building anything. It lets the user and the GitHub/Azure builder compare outputs made from the same
brief. Example shape (generic values):

```json
{
  "intake_version": "1",
  "read_at": "2026-01-01T09:00:00Z",
  "source": "<local path or folder URL>",
  "brief": {"slug": "example-slug", "version": "<as stated or 'not stated'>", "state": "<as stated>",
            "approved": false, "handoff_authorized": false, "release_authorized": false,
            "policy_tag": "<box/policy tag if declared, else null>", "platform_flag": "<if declared, else null>"},
  "files": [
    {"path": "intake/<same relative path as in the brief folder>/requirements.md", "bytes": 12345, "sha256": "<hex>", "role": "brief"},
    {"path": "intake/<…>/request.json", "bytes": 456, "sha256": "<hex>", "role": "request"},
    {"path": "intake/<…>/request-older.json", "bytes": 430, "sha256": "<hex>", "role": "request", "superseded_by": "intake/<…>/request.json"},
    {"path": "intake/<…>/start/records.csv", "bytes": 7890, "sha256": "<hex>", "role": "data-start"},
    {"path": "intake/<…>/start/notes.md", "bytes": 900, "sha256": "<hex>", "role": "doc"},
    {"path": "intake/<…>/protected/answer_key.csv", "bytes": 321, "sha256": "<hex>", "role": "data-protected"},
    {"path": "intake/<…>/run_report.md", "bytes": 2000, "sha256": "<hex>", "role": "report"}
  ],
  "platform_fit": {"verdict": "convertible", "reason": "<one line>", "per_requirement": "see mapping.md"},
  "review_draft": true,
  "conflicts": 0
}
```

Paths mirror the brief folder exactly (`intake/` + the path inside the brief folder). Hash every file with SHA-256 over its bytes.

| Role | Meaning |
|---|---|
| `brief` | The markdown requirements brief (authoritative) |
| `request`, `proposals-status`, `schema-types` | JSON roles (1.2) |
| `traceability` | Table of IDs, links between them and criticality |
| `readme` | The data README / field guide |
| `data-start`, `data-heldback`, `data-protected` | Tabular data from the start, held-back and protected folders |
| `doc` | A prose document wherever it sits, data folders included. Learner-facing docs become Word knowledge files; others stay coach-side |
| `report` | A run log or report the intake tool wrote about its own run. Read it for open items; never learner content |
| `other` | Anything else, listed with what it holds |

### 1.4 Approval gating

If the brief or a JSON flag says approvals are pending, the state is not approved, or handoff/release is not
authorised, the build may go ahead **as a review draft only**:
- set `intake.review_draft: true` in the spec;
- start `story.headline` (learner index) and `coach.title` (coach index) with **"Draft – scenario not yet approved"**
  (`spec.py` checks this);
- the engine then marks everything: a draft banner on every learner and coach page, a "Draft note" sheet in every
  workbook, a draft line at the top of every Word file and text file, and " DRAFT" in both zip names
  (`check_build.py` checks this);
- hand it over as the two packs only (`output/` is fine): no repository push and no upload to any shared site or
  library until the user confirms.

### 1.5 Field mapping (brief → content spec)

| Brief item | Goes to |
|---|---|
| Project slug / company / title | `experience` (name, slug, brand, org) |
| Problem paragraph + request `prompt` | `story` (headline, lede, paragraphs, scenario) |
| Personas and scope table | 5 team roles in `personas` + story characters (see 5.5) |
| In scope / out of scope | `story.scope_html`, `agent.cannot`, `limits` |
| Functional requirements `R1..Rn` + acceptance | `challenges[].requirements` and `doneWhen` (traced in the mapping note) |
| Agentic workflow (pattern, flow, guardrails) | `diagram` nodes/edges, `agent.instructions_*`, skill validation steps |
| Learning objectives / experiences, validation IDs | Core/bonus plan, `learn`, coach `evidence` |
| Test prompts + expected outcomes | `evaluations` (+ skill `tests`) |
| Critical failures | Coach pass rules, `evaluations[].prohibited`, agent guardrails |
| NFR session length / team size / reset | `experience.session_minutes`, `team.sizes`, `coach.cleanup` |
| Security and data | `policy`, coach `security`, library/list permissions |
| Held-back data | Bonus 1 packet (or the challenge the brief names) |
| Protected answer key / reference counts | `coach.expected_results_md`, coach `expected`, control totals — coach only |
| Decisions / open items | Mapping note: **Open items from the brief** |

Brief IDs (R, LRN, VAL, BUS, CAP, ENV) may appear on coach pages to help tracing. Learner text stays plain and does not
need them.

---

## 2. Platform fit — is this a direct Microsoft 365 Copilot scenario?

**First step after reading the brief.** Decide one verdict, write it to `intake.json` (`platform_fit`) and to the
mapping note, then follow it.

### 2.1 Capability list (Agent Builder in Microsoft 365)

Check **every** requirement ID against this list: every ID family the brief uses (functional, business, learning,
capability, validation, environment or any other), and the non-functional requirements (session length, team size,
volume, performance, reset, accessibility), whether or not they carry IDs. "Can" means a team can meet it in the
session without code.

| Agent Builder agents **can** | Agent Builder agents **cannot** (without code, flows or connectors) |
|---|---|
| Answer from knowledge sources: SharePoint/OneDrive files and folders, Excel, Lists, uploaded files | Send, post, notify or publish to people or external channels on their own |
| Follow instructions and refuse out-of-scope or unsafe asks | Run on a schedule or a trigger, or watch for new items |
| Use skills: repeatable, named procedures with their own checks and output format | Write to or update records, lists or files in another system on their own |
| Use Code interpreter: calculate, count, group, compare and chart data from files | Call custom APIs, live external services or databases |
| Draft messages, replies, summaries and reports for a person to review and send | Keep long-running state or memory across sessions beyond the files and lists it reads |
| Cite the file and the record/rule IDs behind an answer | Host a custom app, web UI or runtime |
| Stop with `VALIDATION: FAIL` on bad or missing input | Guarantee real-time data; it reads what is in the files at the time |
| Work alongside people who act in Teams, Outlook, SharePoint and Lists (they record the action in a list or log) | Use custom-trained models, vector indexes or model hosting |
| Prepare an item for a **human approval**: a person approves in Teams (the Approvals app, or a reply to a channel message) and the decision is recorded in a list or log. If the brief doesn't say which, use a channel message + a list a manager writes to, and say so in the mapping note | Approve, reject or record an approval on its own |
| Process **record sets in batches** across chat turns (for example a few dozen records per turn), with a check that every batch adds up | Process a large record set in one turn, or run unattended over all of it |

A person on the team can always do what the agent cannot (send, post, approve, publish, update a list, act when a new
item arrives) using the agent's prepared output, and the challenge checks the record (a list item or log row).

**Sizing rule (volume).** Agents work in chat turns, so for each challenge estimate the records the team must handle
and the turns that takes against the challenge's minutes. Set a batch size (records per turn) in the requirements and
the coach notes. If the work does not fit, reduce the scope to a representative sample (state how it is chosen, and
keep every category or trap type in it), keep the full set for a bonus or leave it out, and record a **scope decision**.
Approvals are sized the same way: how many decisions a person can make in the time.

### 2.2 Verdicts

| Verdict | When | What happens |
|---|---|---|
| **direct** | The brief itself targets Microsoft 365: it names Microsoft 365 Copilot, Agent Builder, declarative/Copilot agents, or only Microsoft 365 apps as the build platform | Build it as written, with **no platform conversion**. Keep the brief's tools and wording. The mapping note says **"direct – no conversion"**. Brief-named tools the term check blocks by default still need `included_tools` (6.1) |
| **convertible** | The brief leaves the tool open or names other platforms, but every requirement can be met with Agent Builder agents/skills + SharePoint/OneDrive/Excel/Lists/Teams and a person doing what agents can't (send/notify/publish) | Convert per section 5. List each **original → M365 equivalent** in the mapping note |
| **partial** | Some requirements need code, flows, connectors, custom runtimes or Azure/Foundry | List each such requirement ID with its closest M365 stand-in and how it changes the acceptance test. Mark each as a **scope decision for the CSM/MTT**. Build only as a **review draft** (`intake.review_draft: true`) |
| **not a fit** | The main business outcome (the requirements that must land in Challenges 1–3) cannot be met in M365, even with stand-ins | **Stop before building.** Report why (the requirement IDs and the missing capability) and recommend the Azure/GitHub builder instead. Write `intake.json` and the mapping note; write no spec, data or pages |

How to decide:
1. Give every requirement ID one per-requirement verdict: **M365 as written**, **M365 with a person acting**,
   **stand-in** (closest M365 substitute changes the acceptance test), or **cannot**. A requirement met by a person
   acting on the agent's prepared output (send, notify, approve, post, publish, act when an item arrives) is
   **M365 with a person acting**; it does not by itself make the verdict partial.
2. The overall verdict: all "as written" (or "with a person acting") and the brief targets M365 → **direct**; no
   "stand-in" or "cannot" → **convertible**; any "stand-in", or a "cannot" only in work that can go to a bonus or be left out → **partial**;
   a "cannot" in a requirement the main outcome needs (Challenges 1–3) → **not a fit**.
3. When unsure between two verdicts, take the stricter one and say why.

Record the table in the mapping note:

| Req ID | Capability needed | Per-requirement verdict | M365 way to meet it (or stand-in) | Change to the acceptance test | Scope decision? |
|---|---|---|---|---|---|

In the spec, set `intake.platform_fit` to `direct`, `convertible` or `partial`. `spec.py` refuses `not-a-fit` and
requires `review_draft: true` for `partial`.

---

## 3. Scope: brief → 3 core + 2 bonus

- Map the brief's requirements and learning experiences onto **Challenges 1–3** (the main business outcome; must fit
  the session time) and **Bonus 1–2** (stretch only).
- The brief's held-back curveball goes to **Bonus 1** by default (or the challenge the brief names, if that is core
  and needed for the main outcome).
- **Trace every brief requirement ID** to a challenge, a bonus, or **"left out (reason)"**. Never drop one silently.
- **Criticality.** A requirement is **critical** when (a) the brief marks it critical, or (b) it links, in a
  traceability file or in the brief's text, to a business or validation item marked critical, or (c) it maps to an
  item in the brief's list of critical failures. Otherwise record **"criticality not stated"** and list it as a
  question for the CSM/MTT. Never guess criticality silently.
- Any **critical** requirement that lands in a bonus or is left out is listed under **Scope decisions to confirm**
  (for the CSM/MTT), with the reason. So are all **partial** stand-ins (section 2) and every sizing cut (2.1).
- **Labels only in protected files.** When learners need values that exist only in protected files to meet an
  acceptance test (for example category names needed to match reference counts), record a scope decision and either
  give learners the label list (the labels, never the answers) in a learner reference file (`data.docs[]` or a lookup
  workbook, `origin: "added"`), or change the acceptance test. Never copy protected rows to do this.
- The brief's learning objectives and named learning experiences are traced the same way: which challenge practises
  each one.
- The time plan still holds: kickoff + Challenges 1–3 + wrap-up ≤ the brief's session length (`spec.py` checks it).

---

## 4. Data: everything in Excel

### 4.1 Workbooks

- Every tabular data file becomes an **Excel workbook (.xlsx)**: one sheet per table, formatted as a named Excel table,
  header row frozen, plus a **Data dictionary** sheet. CSV copies are optional extras, never the only copy.
- The dictionary lists, for every column: **column**, plain-language **meaning**, **type**, **allowed values / format**,
  **example**, and **type source** (`declared`, `README` or `inferred`). In the spec this is `data.files[].dictionary`;
  for an intake build `pack.py` requires it and checks it names exactly the file's columns.
- Prose documents (policies, guides) become **Word (.docx)** knowledge files with the original wording
  (`data.docs[]` with a `.docx` file name).

### 4.2 Types

Use, in order: types declared in a JSON schema/type file → the README field guide → inferred from the values (mark
inferred types `inferred` in the dictionary and list them in the mapping note).

| Dictionary type | Written to Excel as |
|---|---|
| `text`, `id` | Text, exactly as given. IDs and codes stay text, so no leading zeros are lost |
| `whole`, `decimal` | Numbers |
| `currency` | Number with a currency format; state the currency in the dictionary |
| `date` | Excel date (from `YYYY-MM-DD`) |
| `datetime` | Excel date-time; state the time zone in the dictionary if the brief does. Values with mixed time-zone offsets stay text |
| `yesno` | Text as given (for example Yes/No), with a drop-down of the allowed values |
| `choice` | Text with a drop-down (data validation) of the allowed values |

Pipe-separated multi-values stay text; explain the separator in the dictionary. Keep emoji and accents (UTF-8). A value
that does not fit its declared type stops the build, in every file except the deliberately broken test file: flag it
`broken_test: true` and its bad values are kept exactly, as text.

### 4.3 Keep the brief's records unchanged

- Same IDs, values and counts. Never fix, clean or reorder brief data.
- Set `control_totals.rows` (and any `counts` per category) **from the brief's stated counts and the reference
  counts**, and set `control_totals.basis` to `stated` or `reference`. `pack.py` then stops the build on any mismatch.
- **No stated count:** count the file, set `basis: "counted"`, and record it as **"counted, not stated"** (the
  manifests' Totals column shows it; list it in the mapping note under Data).
- Category counts from a reference-counts file go in `control_totals.counts`, either as `{column: {value: count}}` or,
  when the reference counts are broken down by source file or table, as a list of
  `{"column": "<col>", "where": {"<source column>": "<value>"}, "values": {"<value>": <count>}}` so each breakdown is
  asserted exactly. `where` may also hold a list of values.

### 4.4 Folder mapping

| Brief folder | Goes to | Spec |
|---|---|---|
| `start/` | learner pack `learner/data` | `held_back: false` |
| `heldback/` | coach pack `coach/held-back`, released at Bonus 1 (or the challenge the brief names) | `held_back: true`, `release` = that challenge |
| `protected/` (answer key, reference counts) | coach pack `coach/held-back` only, never released | `held_back: true`, `protected: true`, `release: null` ("Coach only") |

`check_build.py` fails if a held-back or protected file's name, content, any of its rows, or a column name only it has
appears in any learner file (headers included), in the learner pack or the learner zip.

### 4.5 Expand the data to help the challenges (required)

Label every addition **"illustrative – added for this hack"** (in its purpose, its dictionary and the manifest
`Source` column = `added`). Set `origin: "added"` on the file in the spec (`"brief"` for brief files).

1. **Practice slice** — a small copy of the start data (for example 15–25 records) so teams get a first working result
   fast in Challenge 1. Same IDs and values as the brief. Choose it **on the coach side**: use the protected answer key
   to pick records that cover every category and trap type the key lists, where possible (a coach-only step; never
   copy the key's columns). Draw from **every** start table: one practice table per differently shaped start table, or
   one union table with a source column when the shapes match. Flag it `practice_slice: true`; the learner slice never
   holds answer columns (`pack.py` stops on a column only a protected file has).
2. **Broken test workbook** — built from the brief's own columns, with deliberately bad values; its IDs use a distinct
   prefix (for example `TEST-`). It must make every core skill return `VALIDATION: FAIL`. Set
   `origin: "added"` and `broken_test: true` (only this file is exempt from type enforcement, 4.2).
3. **Tracking workbooks or list templates** the challenges need, empty, with typed columns — derived from the brief's
   workflow (for example a decisions/approvals log, a release or action log, a notification log, an evidence log).
   Never hard-code names; name them from the scenario.
4. **Lookup or reference tables** the agent needs that the brief only describes in prose (for example rules or contact
   tables), when they help grounding. Quote the brief sentence each row comes from in the mapping note.
5. **Extra records only when a challenge needs coverage the brief's data lacks.** Put them in their own table (own
   sheet or workbook) with the same columns and a distinct ID prefix, so the brief table's totals still match the
   brief. Add their answers to the coach answer key, recompute that table's control totals, never contradict brief
   data, and list every addition in the mapping note.

### 4.6 Manifest

- `learner/data/data-manifest.xlsx` (learners) is built **only from learner files**: file, purpose, sheet, rows,
  columns, the learner files' own sum columns, released at, `Source` (brief / added) and `Totals` (stated / from the
  reference counts / counted, not stated). No file name, column name or total from a held-back or protected file
  appears in it.
- `coach/data-manifest.xlsx` (coach copy) lists **every** workbook, held-back and protected included, with its folder;
  protected files show "Coach only".

---

## 5. Convert the story to Microsoft 365 Copilot

For a **direct** brief, skip 5.1–5.3 (no conversion) but still apply 5.4–5.5.

### 5.1 Tools

- If the brief names Microsoft 365 apps (for example Teams, Outlook, SharePoint, Excel, Lists), keep them in the story
  and use them.
- If the brief has **no** Microsoft 365 references, assume every participant has a Microsoft 365 Copilot premium
  licence with Copilot Chat, SharePoint, OneDrive, Excel, Lists and Teams.
- If the brief leaves the tool open ("teams choose their own AI tooling"), use **Copilot Chat and the Microsoft 365
  apps** and say so in the mapping note. Use Agent Builder only when agents are requested (see the tool default).
- Code-first development, Cowork, Copilot Studio and Power Automate flows are used **only** when asked (Cowork) or
  named in the brief as required tools (then add them to `included_tools`, 6.1). Otherwise they appear nowhere.
- Cloud platform services (for example Azure or Foundry) and custom app/runtime components **never** appear in the M365
  version. Map each to its M365 equivalent in the mapping note (original → M365 equivalent,
  `source_architecture_mapping`), never on learner or coach pages.

Typical mappings (generic; without an agent request, read "Agent Builder agent" as Copilot Chat over the team files
and "skill" as a written prompt and checklist):

| Original component | M365 equivalent |
|---|---|
| Web app / chat front end | Agent Builder agent in Microsoft 365 Copilot |
| Backend function / API that applies a rule or calculation | Agent Builder skill with a validation step (Code interpreter for maths) |
| Database / table store | Excel workbook in a team library, or a SharePoint list |
| Vector index / retrieval service | SharePoint/OneDrive library as a knowledge source |
| Workflow engine / queue / approvals service | SharePoint list with a status column + a named person who approves |
| Notification / messaging / publishing service | Agent drafts the message; a person sends or posts it and records it in a log |
| Live external channel or API feed | The provided Excel export + a log that stands in for "publishing" |
| Model evaluation pipeline | Evaluation prompts + pass rules on the coach page + an evidence log |
| Secrets store / service identity | Not needed: every read uses the signed-in person's own access |

### 5.2 Actions Copilot or an agent cannot do

Where the brief expects automation (send, post, notify, publish, schedule), a **team persona does the action** using
the prepared output, and the challenge checks the **record** (a list item or a log row), never a live send.

### 5.3 Hard rules from the brief

Rules such as "never reply to X", "never promise Y", "never invent facts" and "a person approves before release"
become coach pass rules and `evaluations[].prohibited`. In agent mode they also become:
- lines in `agent.instructions_*` and `agent.cannot`;
- validation steps in the skills that touch them (stop with `VALIDATION: FAIL`).

The brief's critical failures each map to at least one evaluation or coach pass rule.

### 5.4 Personas → exactly 5 team roles

- Derive 5 roles from the **work** in the brief (for example builder, data steward, approver, tester, presenter —
  rename to fit the scenario).
- A brief persona who is a **simulated recipient** becomes a story character or a notification target, not a team role.
- The **facilitator** becomes the coach.
- A **designated approver** named in the brief is one of the 5 roles, and separation of duties applies (the approver is
  not the drafter).

---

## 6. Checks

### 6.1 Brief-included tools (`included_tools`)

By default `spec.py` and `check_build.py` block platform terms in all content (Azure, Foundry, code-first, Copilot
Studio, Cowork, Power Automate). Only when the brief **explicitly includes** one of these as a required tool may it
be allowed, and only these four: **code-first, Copilot Studio, Cowork, Power Automate**. Azure and Foundry can never be
allowed.

```json
"included_tools": [
  {"tool": "<one of the four>", "quote": "<exact brief sentence that requires it>", "where": "01-requirements.md, <section>"}
]
```

`included_tools` needs an `intake` block, and every entry needs the quote. The checks then allow only those terms.

### 6.2 Self-checks before the build

From the run folder (`working/<slug>`):
```bash
S=<skill folder>/scripts
export CHALLENGE_SPEC=spec/content-spec.json
python3 $S/spec.py          # includes intake, platform fit, draft label, data and included_tools rules
python3 $S/readability.py
```
Then build and run `check_build.py` and `test_unlock.js` as in the main workflow (SKILL.md step 6). `pack.py` needs
`intake.json` and `mapping.md` in the run folder for an intake build: they go into the coach pack.

---

## 7. Mapping note sections for an intake build (`working/<slug>/mapping.md`)

1. **Intake summary** — brief files read (from `intake.json`) with roles, superseded files, state, approval/handoff
   flags, review-draft yes/no.
2. **Platform fit** — the verdict, one-line reason, and the per-requirement table (section 2). For a direct brief:
   "direct – no conversion".
3. **Conflicts** — each conflict, the winning source and why; for a superseded file, every difference.
4. **Requirement trace** — every requirement and learning-objective ID → challenge / bonus / left out (reason).
5. **Scope decisions to confirm** — critical requirements in a bonus or left out, all partial stand-ins, sizing cuts
   (batch size, sample), labels given from protected files, and every "criticality not stated" question.
6. **Data** — every workbook (source = brief or added), type sources (inferred types listed), "counted, not stated"
   totals, how the practice slice was chosen, every addition and why.
7. **Original → M365 equivalent** — every component and tool mapped (not for a direct brief).
8. **Brief-included tools** — each `included_tools` entry with its quote.
9. **Open items from the brief** — decisions and questions the brief leaves open.

## 8. Report lines (add to the final report)

- Platform fit verdict and the count per per-requirement verdict.
- Review draft: yes/no, and why.
- Scope decisions to confirm (IDs + one line each).
- Data additions (file, what, why) and inferred types.
- Conflicts found and how they were resolved, and superseded files.
- Any line that does not apply is reported as "n/a (reason)", for example "SharePoint: n/a (review draft)".
