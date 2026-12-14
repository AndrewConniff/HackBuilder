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

## What you will learn

- Add scoped grounding and one authenticated draft/review/approval boundary to finish the core demo.
- Keep the original MVP reply working when optional context is absent.
- Collect observable evidence without secrets.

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

## Done when

- [ ] An authorized stock/margin explanation carries source IDs from the correct snapshot.
- [ ] A human-reviewed internal proposal has explicit quantities, units and authoritative totals.
- [ ] Repeating confirmation returns the same receipt; stale or unauthorized approval has no side effect.
- [ ] A crafted cross-store request is denied before business data reads or inference.
- [ ] The three-minute core demo works without Challenges 3 or 4.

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

## Next challenge readiness

- [ ] The complete core demo is ready for wrap-up; optional advanced work may begin.
- [ ] The MVP, scoped evidence, denial and replay-safe reviewed action still pass.

## Summary

Add scoped grounding and one authenticated draft/review/approval boundary to finish the core demo.
Retest the earlier checkpoint and save evidence of any remaining gap.
