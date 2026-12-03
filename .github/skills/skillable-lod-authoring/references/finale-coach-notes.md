# Finale coach notes

## Purpose

`99-finale.md` is the mandatory coach-facing Skillable instructions page. It is
the single canonical location for notes covering every challenge and the event
wrap-up.

Finale is not a sixth participant challenge. It does not change the 150-minute
build total and is excluded from challenge-page parity checks.

## Required mapping

Create one H2 section for each visible challenge number and exact title:

1. Challenge 0 — Secure Foundation
1. Challenge 1 — Build the MVP
1. Challenge 2 — Ground It
1. Challenge 3 — Give It Tools
1. Challenge 4 — Harden & Demo

Under each section, include these bold labels:

- **Objective and expected outcome**
- **Completion evidence**
- **Coach talking points**
- **Common blockers and recovery**
- **Hint escalation**
- **Fallback checkpoint**
- **Demo and debrief prompts**
- **Security and governance reminders**

Use scannable bullets, diagnostic tables and links to private supporting detail beneath each label.
Do not include credentials, deployed values, customer data, or environment-specific identifiers.
Coach guidance is not limited to the participant page's six high-level steps or one-screen section budget.
Keep Finale the canonical entry point; link longer explanations from the relevant challenge
rather than duplicating them.

## Coach guidance quality

Coach notes must help a coach answer three questions quickly:

1. What should be working now?
1. What evidence proves completion?
1. How can a blocked team continue without losing the last working checkpoint?

Do not restate the entire learner page. Focus on observation, facilitation,
recovery, and debrief value.

Write for a technically competent coach who did not build the reference.
For each challenge, provide:

- Under **Objective and expected outcome**, explain the persona's business decision, intended learning,
  assumed knowledge, new concepts, likely misconceptions and dependency on the previous checkpoint.
- Under **Completion evidence**, give exact demonstration inputs, expected observable results and failure evidence.
  Link the relevant fixture and private reference files; distinguish acceptable alternative implementations.
  Reject unsafe or incomplete results even when they resemble the reference's response.
- Under **Coach talking points**, explain why the capability is needed, how the reference implements it,
  its trade-offs and a simpler valid alternative. Include private solution steps when needed for coach understanding.
- Under **Common blockers and recovery**, use symptom, diagnostic location/command, expected result,
  interpretation, safe corrective action and retest. Cover likely scenario-specific failures, not a generic error list.
  Distinguish tool/setup friction from the learning problem. Do not prescribe keys, broader roles or disabled controls.
- Under **Hint escalation**, provide questions before answers, stronger interventions and when to use them.
  Explain how to include quieter team members and redirect low-value detours without taking over their keyboard.
- Under **Fallback checkpoint**, identify exact safe files/state, preparation, restoration steps, verification,
  next-challenge dependency and honestly incomplete capabilities. Do not supply the full solution to learners.
- Under **Demo and debrief prompts**, include expected reasoning and connect the technical choice to business value.
  Give intervention/defer cues and estimated time checkpoints without inventing measured completion times.
- Under **Security and governance reminders**, specify identity/data boundaries
  and operations the coach must not perform.

"Check configuration", "check permissions" or "use the previous checkpoint" alone are not actionable recovery guidance.
Diagnostics must refer to actual files, supported commands or known UI locations from the approved solution.
Label proposed or desk-reviewed recovery as unexecuted; local authoring does not authorize cloud recovery tests.

At event level, include a coach preparation walkthrough, concept/resource reading, access boundaries,
required fixture availability and how to rehearse challenge checks without learner completion.
Retain an independent coach operating path. Record reference limitations rather than promising unsupported behavior.

Run [the content review](../../hack-content-review/SKILL.md) after generation.
Presence of the eight labels proves structure only, not coach readiness.

## Answer handling

Finale may contain coach-only expected outcomes and troubleshooting details. It
must remain in the private coach source. Never copy it to `packages/hack/`, link
to it from learner pages, or include its content in participant hints.

## Event wrap-up

After the five challenge sections, include:

- A three-minute demonstration sequence.
- Cross-challenge regression checks.
- Security and least-privilege review prompts.
- Participant reflection and debrief questions.
- Cleanup, artifact handoff, and follow-up actions.

The wrap-up may summarize judging criteria when the event uses judging, but it
must not expose confidential scoring notes in learner content.
