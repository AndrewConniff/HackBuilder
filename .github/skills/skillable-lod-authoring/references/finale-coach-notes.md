# Coach editions and Finale

## Purpose

Each numbered coach challenge is the primary live facilitation page. It
preserves the learner instructions and interleaves private guidance at the point
of need. `99-finale.md` remains the private event guide for preparation,
navigation, wrap-up and debrief.

Finale is not a sixth participant challenge. It does not change the 150-minute
build total.

## Coach-only overlays

Use `<!-- coach-only:start -->` and `<!-- coach-only:end -->` around every
private overlay. Removing all marked blocks must reproduce the learner page
exactly. Place guidance beside the relevant learner section instead of
collecting it at the bottom or requiring the coach to switch documents.

Coach overlays must help a coach answer:

1. What should be working now?
1. What evidence proves completion?
1. Why might the observed result differ?
1. What intervention preserves learner discovery?
1. How can a blocked team continue from a safe checkpoint?

Write for a technically competent coach who did not build the reference.
For each coach edition:

- After **Scenario** or **What you will learn**, explain the business decision,
  assumed knowledge, new concepts, misconceptions and prior dependency.
- After **Prerequisites**, give preparation, fixture checks, private references
  and the expected starting state.
- After **Goal** or **Build on what works**, give expected progress and estimated
  timing signals without inventing measured completion times.
- After **Choose your path**, explain the reference approach, trade-offs and
  simpler valid alternatives.
- After **Done when**, give demonstration inputs, expected evidence and failure
  evidence. Reject unsafe or incomplete results even when they look reassuring.
- After **Stuck?**, use symptom, diagnostic location or command, expected
  result, interpretation, safe corrective action and retest.
- After **Fallback** or **Guided recovery**, identify exact safe state,
  restoration, verification, next dependency and honestly incomplete capabilities.
- After **Summary**, connect the technical choice to business value and provide
  debrief and early-finisher prompts.

Distinguish tool or setup friction from the learning problem. Do not prescribe
keys, broader roles or disabled controls. "Check configuration", "check
permissions" or "use the previous checkpoint" alone are not actionable.
Diagnostics must refer to actual files, supported commands or known UI
locations. Label proposed or desk-reviewed recovery as unexecuted.

## Event-level guidance

Use `solution-overview.md` for the scenario, architecture, concepts, challenge
map and preparation walkthrough. Use `deployment-guide.md` for environment,
fixture and operational procedures. Retain an independent coach operating path
and record limitations rather than promising unsupported behavior.

Finale maps every challenge to its coach edition and summarizes readiness,
escalation boundaries and wrap-up prompts. It also contains:

- A three-minute demonstration sequence.
- Cross-challenge regression checks.
- Security and least-privilege review prompts.
- Participant reflection and debrief questions.
- Cleanup, artifact handoff and follow-up actions.

## Answer handling

Coach overlays and Finale must remain private. Never copy them to
`packages/hack/`, link to them from learner pages or include their content in
participant hints.

Run [the content review](../../hack-content-review/SKILL.md) after generation.
Presence of marked overlays proves structure only, not coach readiness.
