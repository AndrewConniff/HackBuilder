# Hack content quality rubric

Version 1, established 2026-12-03. These are FBC Builder review criteria, not a claim of Microsoft certification.
Calibrate them with independent coaches and observed delivery before calling them human-validated benchmarks.

## Rating anchors

| Rating | Evidence-based meaning |
| --- | --- |
| missing | Required instructional support or objective-to-activity mapping is absent. |
| weak | Material exists but leaves a consequential ambiguity, unsupported dependency or unusable recovery path. |
| unverified | Evidence is insufficient to judge a required instructional claim; name the exact missing evidence. |
| usable | The intended reader can act, assess the outcome and recover using the supplied material. |
| strong | Usable, with clear rationale, valid alternatives and scenario-specific guidance through edge cases. |

Assess each dimension independently. Do not average away weak dimensions or convert ratings to a quality percentage.
An estimated timing rationale can be usable without a pilot; never represent it as measured completion time.
Human review, pilot testing and manual accessibility testing remain explicitly unrecorded unless actually performed.

## Instructional resource policy

When the canonical `allowed-azure-resources.md` exists, apply it as a
cross-cutting instructional review rather than a ninth quality dimension.

- Learner steps, alternatives, hints, fallbacks and stretch goals recommend only
  permitted resources and configurations.
- Coach reference approaches, acceptable alternatives, interventions and
  recovery paths stay inside the same boundary.
- An older reference architecture can be described as historical context but
  cannot authorize a recommendation for a new event.
- An explicit off-policy recommendation is a blocker under `attendee-clarity`
  or `coach-readiness`.
- A generic resource choice that is not explicitly off-policy may be advisory
  when it needs a clearer boundary.

Review learner and coach instructions separately and cite their actual passages.
This is not ARM, Bicep, deployment-script or Azure-policy validation. When the
canonical policy file is absent, omit this cross-cutting assessment, continue
the default rubric and do not claim policy alignment.

## Dimensions

### business-relevance

- Usable: a concrete persona, decision, business outcome and reason for the agent choices.
- Weak: a service tour with industry names pasted onto it.

### audience-fit

- Usable: declared proficiency, assumed knowledge, prerequisites and explained unfamiliar concepts.
- Weak: a novice must already understand identity scopes to follow the task.

### learning-alignment

- Usable: each objective maps to an activity, observable evidence and coach assessment.
- Weak: an objective says evaluation but the task only creates a resource.

### progression-and-timing

- Usable: Challenges 0-2 reach a demo-ready core outcome; Challenges 3-4 are
  optional, with stated dependencies, estimated budgets and safe fallbacks.
- Weak: core completion depends on an advanced challenge or a fallback cannot
  supply the next required checkpoint.

### attendee-clarity

- Usable: orientation explains personas, architecture, prerequisites, terms,
  outcomes, constraints, resources, progressive hints and honest guided recovery.
- Weak: required data has no location, schema or explanation.

### coach-readiness

- Usable: the solution overview prepares a new coach and each coach edition
  interleaves concepts, expected states, valid approaches, progress signals,
  diagnostic interpretation, intervention, safe repair, retest and debrief.
- Weak: "Check permissions" with no identity, scope or diagnostic guidance.

### assessment-fairness

- Usable: observable checks, acceptable alternatives and clear incomplete/unsafe results.
- Weak: only matching the reference topology counts as success.

### editorial-accessibility

- Usable: consistent terminology, navigable concise text and meaningful accessible alternatives.
- Weak: screenshots carry essential instructions with no text equivalent.

At `strong`, explain business trade-offs and provide precise examples, accessible alternatives and handling of
likely misconceptions without over-prescribing the learner's solution.
For timing, account for reading, configuration, service waits, debugging and evidence collection on each route.
Do not force a portal-only path for operations the portal cannot perform.

## Blocking and advisory findings

Block generation readiness for an unsafe workaround, missing indispensable
fixture, impossible dependency, advanced work required for core completion,
material business/scope mismatch, unsupported required path, absent completion
check, missing event-level coach preparation or unusable coach recovery.
Such findings require the affected criterion to be reassessed, not hidden under a strong overall summary.

Editorial polish, additional stretch questions and an unperformed human rehearsal can be advisory.
An open advisory does not block generation, but its impact and recommended action remain visible.
Do not call a generic warning actionable: cite the actual passage and the missing or incorrect instruction.

## Benchmark and calibration method

Public foundations include Microsoft's [What The Hack author's guide][authoring] and
[hosting guide][hosting]: cumulative learning, verifiable success, coach preparation and challenge-based discovery.
Use these for instructional principles, not old product commands, mandatory duration or copied answer content.
Internal research can inform the reviewer only within its permitted audience; do not copy restricted artifacts,
internal links, customer examples or proprietary checklists into public skills or learner packages.
This rubric is independently phrased and does not reproduce an internal process or claim internal endorsement.

Maintain a small, deliberately selected evaluation set: one human-endorsed strong package, one known weak package
and one current generated package. Record provenance and version in private review evidence.
Have independent coaches/content reviewers rate the same samples; resolve disagreements against concrete passages.
Repeat after real delivery using time-to-checkpoint, misunderstood tasks, intervention types and successful recovery.
Until that work occurs, call this a provisional rubric and distinguish desk review from independent validation.

[authoring]: https://microsoft.github.io/WhatTheHack/000-HowToHack/WTH-HowToAuthorAHack.html
[hosting]: https://microsoft.github.io/WhatTheHack/000-HowToHack/WTH-HowToHostAHack.html
