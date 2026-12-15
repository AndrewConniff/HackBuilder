---
name: hack-content-review
description: >
  Review hack learning content, business relevance, audience fit and coach readiness.
  Use for post-approval package design and the final attendee/private coach content review,
  separately from technical validation. Executes directly in the existing composition context.
---

# Hack content review

Assess whether a coach who did not build the reference can explain, assess and unblock the hack,
and whether the intended attendees can learn to solve its business problem in the allotted time.
This is AI-assisted instructional review, not technical certification, human sign-off or pilot testing.
Never invoke another agent, deploy, publish or approve the scenario.

## Boundaries and inputs

First apply [the workflow](../hack-builder-workflow/SKILL.md) and check scenario approval:

```powershell
python scripts\hack_workflow.py check-approval generated-scenarios\<slug>
```

Missing or stale approval blocks package authoring and review recording. Review the approved requirements,
architecture, package contract, inventory, both documentation roots, starter and coach reference read-only.
Read [the rubric](references/quality-rubric.md) and [the worked example](references/coach-review-example.md).
Do not edit the approved reference or saved suitability evidence to make a review pass.
Use current verified product evidence already retained by the scenario; do not invent commands or UI paths.
Do not place answer-bearing findings, source excerpts or review drafts in public learner directories.

When
`.github/skills/hack-builder-workflow/references/allowed-azure-resources.md`
exists, read it as the canonical instructional resource boundary. Review
recommendations in learner and coach content; do not perform ARM, Bicep,
deployment-script or Azure-policy validation in this skill. If the file is
absent, continue the normal eight-criterion review without blocking and do not
claim resource-policy alignment.

## Design review

During post-approval package planning, establish audience proficiency, assumed knowledge and target roles.
Map the business task to each objective, activity, observable completion check and coach support.
Check three core challenges reaching a demo-ready outcome, two optional advanced
challenges, the 150-minute build budget, first useful agent checkpoint, setup
overhead, portal/SDK feasibility, alternative solutions and safe fallbacks.
Document this assessment in the private package contract, not a second pre-approval package plan.
Distinguish estimated timing from measured timing. Raise a real scope conflict instead of redesigning the reference.

## Full review and bounded revision

1. Read the actual learner and coach pages, fixtures, relevant solution behavior and prerequisites.
   Evaluate all eight criteria and each challenge. Inspect the three-challenge
   core route without using coach answers and verify advanced work is optional.
1. Record specific strengths and gaps with exact local file, 1-based line and short matching quote.
   Missing content is evidenced by its nearest relevant passage plus an explanation of the omission.
   Headings, word counts and the author's claim of completeness are not evidence of instructional quality.
1. Walk through a representative blocker for every challenge using its coach
   edition. Check preparation, diagnosis, interpretation, intervention, safe
   repair, retest and next-challenge recovery.
   Label this a desk walkthrough, not an executed recovery or human rehearsal.
1. Verify a new coach can use the solution overview and the current coach
   challenge page without searching Finale for essential intervention guidance.
   Confirm the marked overlays add substantive value rather than paraphrasing learner text.
1. When the canonical instructional resource policy exists, review the learner
   pages separately for named resources, configurations, alternatives, hints,
   fallbacks and stretch goals. Then review private coach reference approaches,
   acceptable alternatives, interventions and recovery paths. Historical
   architecture does not authorize a recommendation for a new event.
1. Fix in-scope package content, then repeat the affected review. Preserve learner
   text outside marked coach-only blocks.
   Allow at most two repair/review passes per invocation. If blockers remain, save truthful findings and stop.
   Missing human review or rehearsal is advisory and does not block generation.
1. After content settles, obtain fresh fingerprints:

   ```powershell
   python scripts\hack_workflow.py content-snapshot generated-scenarios\<slug>
   ```

1. Prepare the review JSON outside the learner roots, following the contract below. Record it:

   ```powershell
   python scripts\hack_workflow.py record-content-review generated-scenarios\<slug> --input <private-review-json>
   python scripts\hack_workflow.py check-content-review generated-scenarios\<slug>
   ```

The helper validates evidence locations/quotes, coverage and current fingerprints. It derives the result;
it does not perform the semantic review. A fabricated assessment cannot be made trustworthy by JSON validation.
It saves even a valid changes-needed assessment and exits nonzero. Correct findings rather than overriding status.
Do not copy the report into either release ZIP. The private local portal can preview it.

## Review JSON contract

Use schema version 1. Include:

- `schemaVersion: 1`, `reviewType: "ai-assisted"` and a concise `summary`.
- The exact `referenceFingerprint`, `contentFingerprint`, `rubricFingerprint` from `content-snapshot`.
  The snapshot covers all four package roots and contract/inventory/manifest, excluding build caches.
  Local command evidence, review drafts and release archives belong under `packages/validation/`, not package roots.
- `assessments`: exactly one object for each rubric criterion ID. Each has `criterion`, `rating`, `rationale`,
  and `evidence`. Ratings are `missing`, `weak`, `unverified`, `usable`, `strong`.
  `attendee-clarity` cites learner content. `coach-readiness` cites the private
  solution overview and at least one numbered coach edition.
- `challenges`: exactly five objects numbered 0-4, each with `number`, `persona`, `businessOutcome`, `objective`,
  `activity`, `completionEvidence`, `coachSupport`, `timingBasis`, and `evidence`.
  Name the actual learner page, matching numbered coach edition and relevant fixtures in the evidence.
- `findings`: remaining issues only. Each has `criterion`, `severity` (`blocker` or `advisory`), `impact`,
  `recommendation`, and `evidence`. An empty list is allowed only after real review.
- When `content-snapshot` includes `instructionPolicyFingerprint`, add
  `instructionPolicy` with separate `learner` and `coach` objects. Each has
  `status` (`aligned` or `changes_needed`), `rationale`, and audience-specific
  `evidence`. An explicit off-policy recommendation is a blocker under
  `attendee-clarity` or `coach-readiness`. An unconstrained but not explicitly
  off-policy choice may remain advisory. Omit this section when the canonical
  policy is unavailable.
- Every `evidence` array contains local objects with `path` (scenario-relative), `line` (1-based integer),
  and `quote` (nonempty text occurring on that line). Use short quotes; no credentials or operational values.

For example, one evidence object is:

```json
{"path": "packages/coach-guide/solution-overview.md", "line": 1, "quote": "# Solution overview"}
```

Use real lines from the package, not this example. Do not supply human-review or pilot claims.
The recorder sets `recordedAtUtc`, `humanReview: "not_recorded"` and `pilotTesting: "not_recorded"`.
All criteria must be usable/strong and no blocker may remain for `passed`. Advisory findings stay visible.
When instructional policy review is active, both audience statuses must be `aligned`.
Rubric, reference, content or evidence changes invalidate the review; never just replace its fingerprints.

## Completion and rehearsal

Run existing technical and Skillable checks separately, then record packages through `hack_workflow.py`.
Report technical validation and AI-assisted content review independently.
Recommend an independent coach rehearsal and representative participant pilot before delivery:
record real time-to-checkpoint, misunderstood instructions, coach interventions and recovery outcomes.
No author simulation establishes actual audience comprehension, measured timing or accessibility certification.
This version does not collect human or pilot attestations and must not imply either happened.
No Azure operation, event rollout or publication is authorized by review completion.
