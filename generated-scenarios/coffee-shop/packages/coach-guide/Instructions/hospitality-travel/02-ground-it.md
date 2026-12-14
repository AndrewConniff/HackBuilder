---
lab:
  title: "Complete the Sales Flow"
  module: "Fourth Coffee sales readiness and daily close"
  description: "Build the next safe sales-readiness checkpoint for Fourth Coffee."
  duration: "40 minutes"
  level: 200
  islab: true
  primarytopics:
    - Microsoft Foundry
    - AI agents
    - Hospitality & Travel
---

<!-- markdownlint-disable MD025 MD033 MD036 -->

# Challenge 2 — Complete the Sales Flow

> ⏱️ **40 minutes** · Challenge 2 of 5 ·
> Track: Core ·
> Difficulty: ●●○ · Path: Low-code + Code-first

**By the end of this challenge, the core demo explains authorized evidence and completes a replay-safe
human-reviewed proposal.**

## Scenario

Fourth Coffee sales managers need stores ready to sell tomorrow and a defensible daily margin review.
Help store managers inspect only their own store and the north-area manager compare 001/002, never 003.
Prepare an internal replenishment proposal for human approval and a reviewed managerial close for finance;
do not transmit supplier orders, spend money or post a ledger.

Hospitality & Travel; businessUnits `["sales"]`. Store managers: Airi Ilves (001),
Hasan Ibrahimov (002), Nino Kapanadze (003); north-area manager: Nemanja Milatovic.
Finance is a reviewed-report recipient only, not a selected unit or implemented login.


<!-- coach-only:start -->
### Coach context

Facilitate the approved Hospitality & Travel sales workflow only. Sales managers own readiness and the managerial
close; finance receives a reviewed report but is not a selected unit or login. Keep supplier transmission, payment
and ledger posting out of scope.
<!-- coach-only:end -->
## What you will learn

- Add scoped grounding and one authenticated draft/review/approval boundary to finish the core demo.
- Keep the original MVP reply working when optional context is absent.
- Collect observable evidence without secrets.


<!-- coach-only:start -->
### Coach concept briefing

Core completion combines four boundaries: server-scoped evidence, deterministic arithmetic, advisory model
explanation and explicit human approval. Grounding does not enforce authorization, and idempotency does not repair a
stale snapshot.
<!-- coach-only:end -->
## High-level lab steps

1. Configure and test the agent.
1. Build the application boundary.
1. Prove approval and scope.
1. Rehearse the core demo.

## Prerequisites

| Requirement | Evidence |
| --- | --- |
| Prior checkpoint | The MVP replies through a real agent and denies unsupported factual certainty. |
| Files | Download the local Allfiles payloads and read workflow-contract.md. |


<!-- coach-only:start -->
### Coach readiness check

Verify stores.json contains three stores, 12 stock rows and incomplete store 003 evidence. Open workflow-contract.md
and confirm the team can repeat its MVP. The expected safe starting slice is store 001 only.
<!-- coach-only:end -->
## Goal

The core demo explains authorized evidence and completes a replay-safe human-reviewed proposal.

## Why this matters

Sales managers need a defensible readiness decision, not an unreviewed model action.
Preserve the reviewed finance handoff without adding a selected business unit.

## Build on what works

**Starting checkpoint:** The MVP replies through a real agent and denies unsupported factual certainty.

**Smallest useful increment:** Add scoped grounding and one authenticated draft/review/approval boundary to finish
the core demo.

**Keep working:** Keep the original MVP reply working when optional context is absent.


<!-- coach-only:start -->
### Coach progress signals

By minute 10, teams should show a scoped 001 slice; by minute 22, cited deterministic figures; by minute 32, a
reviewed proposal and receipt; by minute 38, denial and replay evidence. Intervene when prose looks convincing but
source IDs or the approval boundary are absent.
<!-- coach-only:end -->
## Choose your path

**Path A — Foundry portal + learner application boundary**

### Step 1 — Configure and test the agent

In the Foundry portal, configure and test the agent with a manually authorized 001-only evidence slice and source IDs.
Use this step to prove the advisory response only; the portal is not the authorization or transaction boundary.

### Step 2 — Build the application boundary

In your learner-built application boundary, enforce authenticated scope before reads or inference and compute
authoritative shortages and money deterministically.
Pass only the permitted evidence and computed facts to the agent, then create a scoped proposal for human review.

### Step 3 — Prove approval and scope

Through the same application boundary, confirm the proposal once, replay the confirmation, and preserve the original
receipt.
Deny 001-to-002 access and reject a stale snapshot with no side effect.

### Step 4 — Rehearse the core demo

Show the authorized explanation, reviewed receipt and denied request in under three minutes.
Retest the MVP and keep supplier transmission and ledger posting out of scope.

<details>
<summary><b>Path B — Foundry SDK (code-first)</b></summary>

Filter evidence before inference and keep exact arithmetic in your application.
Implement the reviewed proposal with DefaultAzureCredential, an idempotency key and optimistic concurrency.

Use the current verified SDK references in [resources](../../resources.md).

</details>

> [!IMPORTANT]
> Portal prompt tests do not implement durable actions, server authorization or application orchestration.
> Use your chosen application/SDK boundary for these requirements; do not replace them with model instructions.


<!-- coach-only:start -->
### Reference approach and alternatives

The reference filters by server-owned grants, computes decimal totals outside inference and stores an ETag-protected
internal approval. Accept local or cloud persistence and different retrieval components if scope is enforced before
protected reads/inference, the action is human-reviewed, and replay/stale behavior is observable.
<!-- coach-only:end -->
## Done when

- [ ] An authorized stock/margin explanation carries source IDs from the correct snapshot.
- [ ] A human-reviewed internal proposal has explicit quantities, units and authoritative totals.
- [ ] Repeating confirmation returns the same receipt; stale or unauthorized approval has no side effect.
- [ ] A crafted cross-store request is denied before business data reads or inference.
- [ ] The three-minute core demo works without Challenges 3 or 4.


<!-- coach-only:start -->
### Coach assessment

For 001, expect shortages of 12 kg beans, 28 L milk and 35 cookies, no oat-milk shortfall, managerial profit 1000
and draft total 230.35. Require source IDs, 001-to-002 denial before protected reads/inference, one durable receipt
on replay and no side effect for stale approval. A fluent answer alone is incomplete.
<!-- coach-only:end -->
## Stuck?

<details>
<summary>Hint 1 — nudge</summary>

Check what evidence reaches the model and what state reaches the approval boundary.

</details>

<details>
<summary>Hint 2 — narrower</summary>

Filter by server grants, preserve source IDs, and bind the proposal to its snapshot version.

</details>

<details>
<summary>Hint 3 — recovery</summary>

Use authorized 001 evidence; compute the draft, confirm once, replay the same key, then prove 002 denial.

</details>

## Stretch goal

Compare a second permitted store without broadening identity grants or making this a prerequisite.

## Fallback

Keep the MVP and use a manually reviewed 001-only slice with source IDs.
If durable approval is blocked, use the reviewed draft-only checkpoint and mark core completion incomplete.

## Guided recovery

Use this only after the progressive hints.

1. Restore the last passing MVP and verify one real agent response still succeeds.
1. Work only from the authorized 001 evidence slice and preserve its source IDs through the response.
1. Keep proposal quantities and totals deterministic in the application boundary, not model prose.
1. Prove a 001 actor is denied 002 before protected reads or inference.
1. If durable approval remains blocked, retain the reviewed draft-only checkpoint and mark core completion incomplete.


<!-- coach-only:start -->
### Intervention and recovery

Symptom: wrong or varying totals. Compare the authorized slice with deterministic calculations; model-generated
arithmetic is the likely cause. Restore decimal code and retest. Symptom: 002 data appears. Stop the path, restore
server-grant filtering before read/inference, and rerun allowed and denied cases. Symptom: duplicate approval. Bind
one idempotency key and snapshot version to an atomic receipt, then retest first confirmation, replay and stale
data.

Use the least revealing intervention first. Preserve the last passing learner checkpoint, state what remains
incomplete, and have the team rerun the exact failed check plus one earlier regression.
<!-- coach-only:end -->
## Next challenge readiness

- [ ] The complete core demo is ready for wrap-up; optional advanced work may begin.
- [ ] The MVP, scoped evidence, denial and replay-safe reviewed action still pass.

## Summary


<!-- coach-only:start -->
### Coach debrief

Ask which evidence would persuade the sales manager and finance recipient. If blocked, restore the MVP plus a
manually reviewed 001 slice and draft; mark durable core completion incomplete. Early finishers rehearse the
three-minute core demo rather than starting optional work immediately.
<!-- coach-only:end -->
Add scoped grounding and one authenticated draft/review/approval boundary to finish the core demo.
Retest the earlier checkpoint and save evidence of any remaining gap.
