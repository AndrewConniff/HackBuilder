---
lab:
  title: "Coordinate Evidence"
  module: "Fourth Coffee sales readiness and daily close"
  description: "Build the next safe sales-readiness checkpoint for Fourth Coffee."
  duration: "30 minutes"
  level: 200
  islab: true
  primarytopics:
    - Microsoft Foundry
    - AI agents
    - Hospitality & Travel
---

<!-- markdownlint-disable MD025 MD033 MD036 -->

# Challenge 3 — Coordinate Evidence

> ⏱️ **30 minutes** · Challenge 3 of 5 ·
> Track: Optional advanced ·
> Difficulty: ●●○ · Path: Low-code + Code-first

**By the end of this challenge, you can combine independent stock and margin evidence within explicit bounds.**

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

- Optionally add bounded independent evidence handling without changing the core architecture.
- Keep the model, MVP, citations, authorization and replay-safe human action working.
- Collect observable evidence without secrets.


<!-- coach-only:start -->
### Coach concept briefing

Concurrency is optional and justified only for independent evidence work. It does not make the business decision
authoritative, and it adds cost, latency variability and partial-failure states.
<!-- coach-only:end -->
## High-level lab steps

1. Identify independent work.
1. Bound combination.
1. Regress the core.

## Prerequisites

| Requirement | Evidence |
| --- | --- |
| Prior checkpoint | The core demo explains authorized 001 evidence and returns one human-reviewed internal receipt. |
| Files | Download the local Allfiles payloads and read workflow-contract.md. |


<!-- coach-only:start -->
### Coach readiness check

Require a complete Challenge 2 demo before this page. Confirm the team can rerun the explanation, denial and
replay-safe receipt. Teams without that checkpoint return to core recovery.
<!-- coach-only:end -->
## Goal

You can combine independent stock and margin evidence within explicit bounds.

## Why this matters

Sales managers need a defensible readiness decision, not an unreviewed model action.
Preserve the reviewed finance handoff without adding a selected business unit.

## Build on what works

**Starting checkpoint:** The core demo explains authorized 001 evidence and returns one human-reviewed internal
receipt.

**Smallest useful increment:** Optionally add bounded independent evidence handling without changing the core
architecture.

**Keep working:** Keep the model, MVP, citations, authorization and replay-safe human action working.


<!-- coach-only:start -->
### Coach progress signals

By minute 10, teams should name independent tasks and a simpler sequential alternative; by minute 20, they should
show a shared bound and branch receipts. If the core regresses, stop optional work. Early finishers compare latency
and failure trade-offs without raising concurrency.
<!-- coach-only:end -->
## Choose your path

**Path A — Foundry portal (low-code)**

### Step 1 — Identify independent work

Keep the core agent working while separating readiness and margin evidence.
Use independent calls only where they improve reviewability; retain deterministic totals.

### Step 2 — Bound combination

Choose an application/SDK boundary with one shared deadline, bounded concurrency and receipts.
Do not present this as a portal-hosted workflow or expose the private reference graph.

### Step 3 — Regress the core

Compare one coordinated result with the core result, then rerun the denial and replay checks.
Return to the core checkpoint if coordination is incomplete.

<details>
<summary><b>Path B — Foundry SDK (code-first)</b></summary>

Coordinate independent evidence calls in your application using a shared deadline and cancellation.
Record branch/completion events and preserve the complete core checkpoint.

Use the current verified SDK references in [resources](../../resources.md).

</details>

> [!IMPORTANT]
> Portal prompt tests do not implement durable actions, server authorization or application orchestration.
> Use your chosen application/SDK boundary for these requirements; do not replace them with model instructions.


<!-- coach-only:start -->
### Reference approach and alternatives

The reference runs stock and margin evidence independently, then synthesizes in application code. Accept sequential
calls, a single agent or another bounded coordination design if the team explains the trade-off and keeps
deterministic totals, source scope and the complete core result.
<!-- coach-only:end -->
## Done when

- [ ] Independent evidence work has a shared deadline, bounded concurrency and observable receipts.
- [ ] The combined result preserves deterministic totals and authorized source IDs.
- [ ] The core grounded reply, denial and replay-safe receipt still pass.
- [ ] Skipping this optional challenge leaves the core demo complete.


<!-- coach-only:start -->
### Coach assessment

Inspect the shared deadline, maximum parallel work and observable branch/completion events. Require the Challenge 2
explanation, denial and receipt to pass again. Do not grade against the private three-agent roster or accept
unbounded fan-out.
<!-- coach-only:end -->
## Stuck?

<details>
<summary>Hint 1 — nudge</summary>

Start with the complete core result before adding another call.

</details>

<details>
<summary>Hint 2 — narrower</summary>

Give all independent work one deadline and preserve deterministic totals outside model prose.

</details>

<details>
<summary>Hint 3 — recovery</summary>

If receipts or bounds are unclear, remove the optional branch and rerun the core demo.

</details>

## Stretch goal

Compare a second permitted store without broadening identity grants or making this a prerequisite.

## Fallback

Return to the complete Challenge 2 core demo and record this optional increment as not attempted.
Do not let incomplete coordination damage the grounded explanation or approval receipt.

## Guided recovery

Use this only after the progressive hints.

1. Restore this safe state: The core demo explains authorized 001 evidence and returns one human-reviewed internal
receipt.
1. Verify this retained behavior: Keep the model, MVP, citations, authorization and replay-safe human action working.
1. Record the unfinished capability honestly and continue only from the verified checkpoint.


<!-- coach-only:start -->
### Intervention and recovery

Symptom: combined result hangs or loses a branch receipt. Inspect the application coordination boundary and shared
cancellation/deadline. A branch-local timeout with later synthesis is unsafe. Cancel the whole combination, restore
the complete core route, then retest with one bounded pair. If still blocked, remove the optional branch and mark
Challenge 3 not attempted.

Use the least revealing intervention first. Preserve the last passing learner checkpoint, state what remains
incomplete, and have the team rerun the exact failed check plus one earlier regression.
<!-- coach-only:end -->
## Next challenge readiness

- [ ] The current checkpoint has observable evidence and no secret values.
- [ ] Keep the model, MVP, citations, authorization and replay-safe human action working.

## Summary


<!-- coach-only:start -->
### Coach debrief

Ask what the simpler single-agent or sequential baseline loses. Distinguish an optional design experiment from core
completion. Early finishers draw the failure states and review token bounds.
<!-- coach-only:end -->
Optionally add bounded independent evidence handling without changing the core architecture.
Retest the earlier checkpoint and save evidence of any remaining gap.
