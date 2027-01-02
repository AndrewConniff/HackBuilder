# L2 Find repeated problems

Foundry reads recent traces and groups them into named problems with examples and suggested fixes.

## Use it when

- There are more runs than people can read.

**Simpler option:** Run `negative-feedback.kql` and read the comments when there are fewer than about 30.

## Resources and roles

- **Resources:** The Application Insights resource from T1 and a GPT-5 or newer model as the judge.
- **Roles:** You: Foundry User (prompt agent) or Foundry Project Manager (hosted agent), and Monitoring Reader. Project identity: access to the model and Monitoring Reader.

## Build in the portal

1. Open **Build** > **Agents** > your agent > **Insights**.
2. Select **Settings** > **Insights**. Choose the judge model, add priorities, and describe what matters in **Instructions**. Save.
3. Select **Run now**. You can leave the page while it works.
4. Open one insight. Read its example traces before you believe its title.
5. Decide: real problem, wrong grouping, or not ours.

## Build in code

1. Use the code samples in `fbk-insights` only if this must run from your own system.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Ask ten questions, three with the same problem, then run it | One insight that names the problem |

## Failure test

Find one insight that is wrong and dismiss it. Say what in the traces shows that.

## Done when

- [ ] Each accepted insight has at least two example traces that a person read.

**If a team is stuck:** No insights usually means too few traces, or a missing role for the project identity.

## Good to know

- A schedule can run it every six hours. Keep it off during a hack to control cost.

## Sources

- [Find recurring issues with insights](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/agent-insights) (`fbk-insights`)
- [Annotate traces with human feedback](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-annotations) (`fbk-annotate`)
- [Set up tracing](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-agent-setup) (`trc-setup`)
