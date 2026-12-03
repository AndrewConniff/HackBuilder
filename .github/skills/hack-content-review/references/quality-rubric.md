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

- Usable: cumulative increments, stated dependencies, estimated task budgets and safe fallbacks.
- Weak: Challenge 2 needs unfinished work that its fallback cannot supply.

### attendee-clarity

- Usable: outcomes, constraints, real resource links and sufficient starting information without answers.
- Weak: required data has no location, schema or explanation.

### coach-readiness

- Usable: concept briefing, valid approaches, diagnostic interpretation, safe repair and retest.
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

Block generation readiness for an unsafe workaround, missing indispensable fixture, impossible dependency,
material business/scope mismatch, unsupported required path, absent completion check or unusable coach recovery.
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
