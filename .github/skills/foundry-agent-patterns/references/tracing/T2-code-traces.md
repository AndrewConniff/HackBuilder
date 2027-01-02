# T2 Trace your own code and workflows

Agent Framework code sends its steps to the same place, and you can add your own business steps.

## Use it when

- A multi-agent pattern runs from your app or terminal.
- A rule in code decided something, and people must see why.

**Simpler option:** Use T1 when everything runs in Foundry.

## Resources and roles

- **Resources:** The Application Insights resource from T1.
- **Roles:** You: Log Analytics Reader. App identity: Monitoring Metrics Publisher, if sign-in is required for telemetry.

## Build in the portal

1. Do T1 first. The starter finds the connected resource through the project.
2. After a run, open **Build** > **Agents** > **Traces** and look for your step name.

## Build in code

Starter: [`t2_code_tracing.py`](../../assets/starters/t2_code_tracing.py)

1. Run `python t2_code_tracing.py "<question>"`.
2. Put `@trace_function("<step name>")` on the functions that make a decision, such as `choose`, `problems` or `failures` in the starters.
3. Pass only IDs to traced functions. Their inputs and results are always recorded.
4. Keep message content off. Turn it on only with test data: `OTEL_INSTRUMENTATION_GENAI_CAPTURE_MESSAGE_CONTENT=true`.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Run one pattern starter with tracing on | One trace with every agent and every decision step |

## Failure test

Make one step fail. The trace must show which step failed and how long it took.

## Done when

- [ ] Each agent in the pattern is visible in one trace.
- [ ] No personal data appears in step inputs.

**If a team is stuck:** If each agent has its own trace, tracing was configured after the first call. Configure it first.

## Good to know

- Workflow steps are named `executor.process <step>`. Agent calls are named `invoke_agent`, and tool calls `execute_tool`.

## Sources

- [Agent Framework observability](https://learn.microsoft.com/en-us/agent-framework/agents/observability) (`af-observability`)
- [Workflow observability](https://learn.microsoft.com/en-us/agent-framework/workflows/observability) (`af-workflow-observability`)
- [Client-side tracing](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-agent-client-side) (`trc-client`)
- [Trace agent frameworks](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-agent-framework) (`trc-frameworks`)
