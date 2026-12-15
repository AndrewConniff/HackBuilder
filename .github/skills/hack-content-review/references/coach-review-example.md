# Coach-readiness desk review example

This is an instructional before/after example, not a completed package review, approved rewrite or executed test.
The read-only sample is the existing coffee-shop package, Challenge 2, Ground It.
Do not edit that scenario, inherit its approval or copy its business values into another scenario.

## Baseline and finding

The sample learner task requires evidence filtering before inference, source IDs, deterministic arithmetic,
cross-store denial and missing-ledger handling. The private notes provide expected figures and a fallback,
but a brief instruction to check scope does not explain how another coach distinguishes the likely causes.

Provisional finding: **coach-readiness is weak for independent diagnosis**.
The guide needs a diagnostic sequence, result interpretation and a bounded recovery/retest path.
This does not assess the package's complete technical behavior or prove that its runtime is defective.

## Improved private guidance pattern

Place the following guidance inside marked coach-only blocks beside the relevant
learner sections. Do not collect it only in Finale.

**Business and concept briefing**

The manager needs a defensible decision using only authorized store evidence.
Grounding improves answer support; it does not itself enforce authorization or guarantee accurate arithmetic.
The application selects authorized rows before sending context to the agent.
Calculations remain deterministic. The model explains results and preserves source references.

**Completion assessment and alternatives**

Ask the team to demonstrate an authorized request with source row/version identifiers,
a cross-store request rejected before protected reads/inference, and an incomplete-ledger request that cannot
produce a completed close. Inspect the enforcement boundary, not just reassuring model text.
Accept different retrieval implementations when the same authorization and evidence constraints hold.
A successful response alone is not sufficient.

**Diagnostic walkthrough**

### Authorized reply lacks source IDs

1. Compare the permitted input slice with the model request and returned evidence.
1. Restore source metadata at the point it is dropped.
1. Rerun the same request and verify identifiers.

### Out-of-scope evidence appears

1. Inspect server-assigned grants and filtering before any protected read or inference.
1. Stop the path and restore grant-based filtering.
1. Recheck both allowed and denied requests before continuing.

### Totals vary across repeated replies

1. Determine whether the model calculates totals or explains deterministic results.
1. Restore deterministic arithmetic outside the model.
1. Compare repeat results against the same source rows.

### Missing ledger produces a completed close

1. Check completeness validation before synthesis or close completion.
1. Require complete evidence before allowing a completed close.
1. Verify the missing-ledger case stays incomplete and the valid case still succeeds.

For an actual package, replace these inspection descriptions with links to its exact files, commands,
sanitized logs or UI locations, expected results and known limitations.
Do not invent an executable diagnostic or mark a repair tested because this table describes it.

**Intervention and recovery**

First ask: "What evidence reaches the model, and where is permission enforced?"
If the team remains blocked, ask them to trace one authorized store from grants through evidence selection.
Remove incidental file-location or syntax friction directly; retain the learning decision about the boundary.
If recovery is required, use a manually reviewed, authorized single-store slice with source IDs.
Keep the earlier MVP and denial check. Mark automated retrieval incomplete; do not present manual scoping as
equivalent to a production authorization boundary or provide wider coach access to participants.

**Progress and room signals**

Before the challenge, verify the authorized single-store fixture and expected
denial case. During the challenge, intervene when a team has a fluent answer but
cannot identify the evidence or enforcement boundary. Redirect early finishers
to compare valid filtering approaches rather than widening access.

**Debrief**

Ask why grounded answers can still leak data, which values must be computed rather than generated,
and what evidence would persuade a business reviewer. Explain how the next challenge depends on trusted evidence.

## What remains unverified

This example has not been used by an independent coach or timed with attendees.
No recovery command, live service behavior, accessibility claim or package completion is certified.
Use it to calibrate the expected depth, then obtain independent feedback before calling the rubric validated.
