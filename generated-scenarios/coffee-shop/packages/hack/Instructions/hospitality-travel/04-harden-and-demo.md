---
lab:
  title: "Harden & Demo"
  module: "Fourth Coffee sales readiness and daily close"
  description: "Build the next safe sales-readiness checkpoint for Fourth Coffee."
  duration: "25 minutes"
  level: 200
  islab: true
  primarytopics:
    - Microsoft Foundry
    - AI agents
    - Hospitality & Travel
---

<!-- markdownlint-disable MD025 MD033 MD036 -->

# Challenge 4 — Harden & Demo

> ⏱️ **25 minutes** · Challenge 4 of 5 ·
> Track: Optional advanced ·
> Difficulty: ●●○ · Path: Low-code + Code-first

**By the end of this challenge, you can demonstrate safe failure, recovery and retained earlier behavior.**

## Scenario

Fourth Coffee sales managers need stores ready to sell tomorrow and a defensible daily margin review.
Help store managers inspect only their own store and the north-area manager compare 001/002, never 003.
Prepare an internal replenishment proposal for human approval and a reviewed managerial close for finance;
do not transmit supplier orders, spend money or post a ledger.

Hospitality & Travel; businessUnits `["sales"]`. Store managers: Airi Ilves (001),
Hasan Ibrahimov (002), Nino Kapanadze (003); north-area manager: Nemanja Milatovic.
Finance is a reviewed-report recipient only, not a selected unit or implemented login.

## What you will learn

- Optionally add repeatable failure, recovery and regression evidence without redesign.
- Keep the complete core demo working and treat coordination as optional.
- Collect observable evidence without secrets.

## High-level lab steps

1. Select repeatable probes.
1. Fail safely and recover.
1. Demonstrate the business outcome.

## Prerequisites

| Requirement | Evidence |
| --- | --- |
| Prior checkpoint | The demo-ready core works without either optional advanced challenge. |
| Files | Download the local Allfiles payloads and read workflow-contract.md. |

## Goal

You can demonstrate safe failure, recovery and retained earlier behavior.

## Why this matters

Sales managers need a defensible readiness decision, not an unreviewed model action.
Preserve the reviewed finance handoff without adding a selected business unit.

## Build on what works

**Starting checkpoint:** The demo-ready core works without either optional advanced challenge.

**Smallest useful increment:** Optionally add repeatable failure, recovery and regression evidence without redesign.

**Keep working:** Keep the complete core demo working and treat coordination as optional.

## Choose your path

**Path A — Foundry portal (low-code)**

### Step 1 — Select repeatable probes

Use evaluation-cases.json to cover success, denied scope, missing evidence, replay and stale data.
Keep optional coordination out of the pass criteria when Challenge 3 was skipped.

### Step 2 — Fail safely and recover

Use an isolated dependency fault; a failed branch must block a completed close.
Restore the dependency and retest earlier checkpoints; do not alter store grants or ledger completeness.

### Step 3 — Demonstrate the business outcome

Show authorized evidence, one real completed agent response and a human-reviewed internal receipt.
Separate passed, rejected, failed and unmeasured behavior; do not claim performance certification.

<details>
<summary><b>Path B — Foundry SDK (code-first)</b></summary>

Run the supplied probes against your chosen boundary, inject one isolated failure and restore it.
Record observable results without changing identity grants or claiming an SLO.

Use the current verified SDK references in [resources](../../resources.md).

</details>

> [!IMPORTANT]
> Portal prompt tests do not implement durable actions, server authorization or application orchestration.
> Use your chosen application/SDK boundary for these requirements; do not replace them with model instructions.

## Done when

- [ ] A real core success has response receipts and source IDs, not just plausible prose.
- [ ] An injected dependency failure prevents a completed close.
- [ ] Recovery reruns the prior grounded response and replay-safe action without privilege expansion.
- [ ] Your demo separates passed, rejected, failed and unmeasured scaling.

## Stuck?

<details>
<summary>Hint 1 — nudge</summary>

A completed narrative cannot hide a failed dependency.

</details>

<details>
<summary>Hint 2 — narrower</summary>

Use one repeatable probe at a time and restore the dependency before regression.

</details>

<details>
<summary>Hint 3 — recovery</summary>

Assert no completed close on failure, restore it, then rerun the core explanation, denial and receipt.

</details>

## Stretch goal

Compare a second permitted store without broadening identity grants or making this a prerequisite.

## Fallback

Demonstrate the complete core checkpoint and any failed-test evidence honestly.
Do not label unproved hardening, coordination or scale targets as complete.

## Guided recovery

Use this only after the progressive hints.

1. Restore this safe state: The demo-ready core works without either optional advanced challenge.
1. Verify this retained behavior: Keep the complete core demo working and treat coordination as optional.
1. Record the unfinished capability honestly and continue only from the verified checkpoint.

## Next challenge readiness

- [ ] The current checkpoint has observable evidence and no secret values.
- [ ] Keep the complete core demo working and treat coordination as optional.

## Summary

Optionally add repeatable failure, recovery and regression evidence without redesign.
Retest the earlier checkpoint and save evidence of any remaining gap.
