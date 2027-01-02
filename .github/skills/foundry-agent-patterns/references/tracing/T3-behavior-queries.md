# T3 Ask questions about agent behavior

Ready-made queries show slow steps, failures, repeated tool calls, tokens and the full path of one answer.

## Use it when

- You have more runs than a person can read.
- A coach or judge wants evidence of improvement.

**Simpler option:** Use T1 for single runs.

## Resources and roles

- **Resources:** The Application Insights resource from T1.
- **Roles:** You: Log Analytics Reader.

## Build in the portal

1. In the Azure portal, open the Application Insights resource and select **Logs**.
2. Paste `assets/queries/agent-operations.kql` and run it. It shows calls, failures and speed for each agent and tool.
3. Run `repeated-tool-calls.kql` to find loops, and `tokens-by-agent.kql` to find cost.
4. Copy a response ID from the app into `one-response.kql` to see every step behind that answer.
5. Save useful queries to a workbook.

## Build in code

1. Run any query from a terminal: `az monitor app-insights query --app <resource ID> --analytics-query "<query>" --offset 7d`.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Run agent-operations.kql after ten questions | One row for each agent and tool |
| Run one-response.kql with a known ID | The steps in order |

## Failure test

Ask a question that makes the agent search again and again. `repeated-tool-calls.kql` must list it.

## Done when

- [ ] The team can name its slowest step and its most expensive agent.

**If a team is stuck:** If a column is empty, open one row of `dependencies` and look at `customDimensions`. Field names come from an open standard that still changes.

## Good to know

- Runs are in `dependencies`. Scores and feedback are in `customEvents`.

## Sources

- [Monitor AI agents in Application Insights](https://learn.microsoft.com/en-us/azure/azure-monitor/app/agents-view) (`trc-appinsights`)
- [Agent tracing overview](https://learn.microsoft.com/en-us/azure/foundry/observability/concepts/trace-agent-concept) (`trc-concept`)
- [Agent Framework observability](https://learn.microsoft.com/en-us/agent-framework/agents/observability) (`af-observability`)
- [Log end-user feedback](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/log-end-user-feedback) (`fbk-log`)
