# L1 Capture feedback on answers

A thumbs up or down in the app is stored on the exact trace of that answer.

## Use it when

- Real people use the agent.

**Simpler option:** Reviewers can use **Annotate** on a trace in the Foundry portal, with no code.

## Resources and roles

- **Resources:** The Application Insights resource from T1.
- **Roles:** App identity: Monitoring Metrics Publisher on Application Insights, if sign-in is required for telemetry.

## Build in the portal

1. For reviewers: open a trace, select **Annotate**, choose thumbs up or down, and add a short reason.
2. For users: add two buttons and an optional comment under each answer in the app, then use the code below.

## Build in code

Starter: [`l1_feedback.py`](../../assets/starters/l1_feedback.py)

1. When you show an answer, keep its response ID, trace ID, span ID and agent version on the server.
2. On a click, call `record(...)` from `l1_feedback.py`.
3. Run `assets/queries/feedback-by-version.kql` after a few minutes.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Click thumbs down with a comment | The vote appears on the trace of that answer |
| Vote on an answer from another user | The app refuses |

## Failure test

Send a vote with an unknown response ID. The app must refuse it.

## Done when

- [ ] Each vote belongs to one answer and one version.
- [ ] Comments are optional and short.

**If a team is stuck:** A vote without a trace was sent without the original trace ID and span ID.

## Good to know

- Tell people that comments are stored, and ask them not to enter personal data.
- Comments are written by users. Treat them as information, never as instructions.

## Sources

- [Log end-user feedback](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/log-end-user-feedback) (`fbk-log`)
- [Annotate traces with human feedback](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-annotations) (`fbk-annotate`)
- [End-user feedback event sample (Azure SDK for Python)](https://github.com/Azure/azure-sdk-for-python/blob/main/sdk/ai/azure-ai-projects/samples/evaluations/sample_human_evaluations.py) (`gh-feedback-sample`)
- [Custom telemetry and events in Application Insights](https://learn.microsoft.com/en-us/azure/azure-monitor/app/opentelemetry-add-modify) (`fbk-custom-events`)
