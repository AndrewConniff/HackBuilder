---
lab:
  title: "Secure Foundation"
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

# Challenge 0 — Secure Foundation

> ⏱️ **25 minutes** · Challenge 0 of 5 ·
> Track: Core ·
> Difficulty: ●●○ · Path: Low-code + Code-first

**By the end of this challenge, you can prove isolated, identity-based model access without exposing a key.**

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

- Choose the minimum foundation and prove one real model response.
- Keep synthetic files local and team isolation intact.
- Collect observable evidence without secrets.


<!-- coach-only:start -->
### Coach concept briefing

Separate the human operator, future workload identity and local application user. A successful portal session does
not prove a workload can call the model, and a local fixture name never grants Azure access.
<!-- coach-only:end -->
## High-level lab steps

1. Inspect the minimum starter.
1. Prove safe access.
1. Capture the baseline.

## Prerequisites

| Requirement | Evidence |
| --- | --- |
| Prior checkpoint | Local fixture files and an isolated team target are available; nothing is configured. |
| Files | Download the local Allfiles payloads and read workflow-contract.md. |


<!-- coach-only:start -->
### Coach readiness check

Before the room starts, verify the participant status command reports `not-configured`, the three payloads open, and
the separately prepared destination has an eligible model path. Do not disclose destination values in learner
evidence.
<!-- coach-only:end -->
## Goal

You can prove isolated, identity-based model access without exposing a key.

## Why this matters

Sales managers need a defensible readiness decision, not an unreviewed model action.
Preserve the reviewed finance handoff without adding a selected business unit.

## Build on what works

**Starting checkpoint:** Local fixture files and an isolated team target are available; nothing is configured.

**Smallest useful increment:** Choose the minimum foundation and prove one real model response.

**Keep working:** Keep synthetic files local and team isolation intact.


<!-- coach-only:start -->
### Coach progress signals

By minute 8, teams should name their identity boundary; by minute 18, they should have a real model response
receipt. Intervene if they are building an app before proving access. Early finishers compare operator and workload
permissions without adding roles.
<!-- coach-only:end -->
## Choose your path

**Path A — Foundry portal (low-code)**

### Step 1 — Inspect the minimum starter

Run the local status command and inspect the fixture scope; expect not-configured.
Choose foundation resources inside your isolated target; the starter contains no app or Foundry resources.

### Step 2 — Prove safe access

Use the Foundry portal to verify project access and select an eligible deployed model.
Prove one identity-authenticated model request; ask the facilitator about unavailable quota, not for keys.

### Step 3 — Capture the baseline

Record a real response receipt and the target isolation evidence without identifiers or secrets.
Verify no business data is publicly exposed and no finance or operations unit is added.

<details>
<summary><b>Path B — Foundry SDK (code-first)</b></summary>

Use the approved destination identity with DefaultAzureCredential in a local SDK client.
Make one model request with your selected configuration; keep endpoints in runtime configuration, not lab files.

Use the current verified SDK references in [resources](../../resources.md).

</details>

> [!IMPORTANT]
> Portal prompt tests do not implement durable actions, server authorization or application orchestration.
> Use your chosen application/SDK boundary for these requirements; do not replace them with model instructions.


<!-- coach-only:start -->
### Reference approach and alternatives

The reference uses managed identity at runtime and a separately authorized installer. Accept another least-privilege
identity design if it produces a real response and no key is pasted. Do not require the reference resource topology.
<!-- coach-only:end -->
## Done when

- [ ] A real identity-authenticated model request has a receipt.
- [ ] The target is isolated from other teams and no credentials appear in saved evidence.
- [ ] Local starter status remains explicitly not-configured until you supply your own integration.
- [ ] The fixture files remain readable and no business data is exposed anonymously.


<!-- coach-only:start -->
### Coach assessment

Ask the team to rerun one model request and identify which identity authorized it. A screenshot of a resource or a
local status page is incomplete; a real receipt plus isolated target evidence is usable. Reject copied keys, broad
shared access and claims based only on provisioning.
<!-- coach-only:end -->
## Stuck?

<details>
<summary>Hint 1 — nudge</summary>

Separate your operator access from the future application identity.

</details>

<details>
<summary>Hint 2 — narrower</summary>

An empty resource group is intentional; inspect available model/project access.

</details>

<details>
<summary>Hint 3 — recovery</summary>

Use a facilitator-approved, isolated project if quota blocks you; keep the same files and never paste a key.

</details>

## Stretch goal

Compare a second permitted store without broadening identity grants or making this a prerequisite.

## Fallback

Keep your isolated files and pair on facilitator-approved access to an eligible project.
Do not mark model access complete until a real request passes; use that request to start the MVP.

## Guided recovery

Use this only after the progressive hints.

1. Restore this safe state: Local fixture files and an isolated team target are available; nothing is configured.
1. Verify this retained behavior: Keep synthetic files local and team isolation intact.
1. Record the unfinished capability honestly and continue only from the verified checkpoint.


<!-- coach-only:start -->
### Intervention and recovery

Symptom: 401/403. Check the selected project/model and effective role for the calling identity; a valid result is a
real response, while denial means identity or scope is incomplete. Restore the reviewed least-privilege assignment,
wait only for bounded propagation, and retest the same request. If quota is unavailable, move the team only to a
facilitator-approved isolated path; never change target or model silently.

Use the least revealing intervention first. Preserve the last passing learner checkpoint, state what remains
incomplete, and have the team rerun the exact failed check plus one earlier regression.
<!-- coach-only:end -->
## Next challenge readiness

- [ ] The current checkpoint has observable evidence and no secret values.
- [ ] Keep synthetic files local and team isolation intact.

## Summary


<!-- coach-only:start -->
### Coach debrief

Ask what evidence distinguishes authentication from authorization. Record timing as estimated, not measured. The
next challenge needs only one real model response; all app work can wait.
<!-- coach-only:end -->
Choose the minimum foundation and prove one real model response.
Retest the earlier checkpoint and save evidence of any remaining gap.
