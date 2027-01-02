# T1 See what the agent did, in the portal

Connect Application Insights once. Foundry then records each agent run, tool call and token count without code.

## Use it when

- Always. Do this before the first agent is tested.

**Simpler option:** There is no simpler option. Without traces, a wrong answer cannot be explained.

## Resources and roles

- **Resources:** The scenario's workspace-based Application Insights and Log Analytics workspace.
- **Roles:** You: Log Analytics Reader on the workspace.

## Build in the portal

1. In the Foundry portal, open the project and select **Build** > **Agents**.
2. Select **Traces** at the top, then **Connect**, and choose the scenario's Application Insights resource.
3. If there is no **Connect** button: **Manage** > **Project details** > **Connected resources** > **Add connection** > **Application Insights**.
4. Ask the agent one question. Wait 2 to 5 minutes, then refresh **Traces**.
5. Open the trace and read it from top to bottom: the question, the searches, the tool results, the answer.
6. Open **Monitor** on the agent to see tokens, speed and success rate over time.

## Build in code

1. No code is needed for prompt agents and hosted agents. For code that runs elsewhere, use T2.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Ask a question that needs one search | The trace shows one search before the answer |
| Ask for something that is not in the data | The trace shows a search without a match, then "not found" |

## Failure test

Find one trace where the answer was wrong. Say which step caused it: the search, the instructions or the data.

## Done when

- [ ] A trace opens for every test question.
- [ ] The team can point to the source behind one answer.

**If a team is stuck:** An empty list usually means a missing Log Analytics Reader role, or that less than 5 minutes have passed.

## Good to know

- The portal shows the last 90 days.
- Traces can hold personal data. Treat them like production data.

## Sources

- [Set up tracing](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/trace-agent-setup) (`trc-setup`)
- [Agent tracing overview](https://learn.microsoft.com/en-us/azure/foundry/observability/concepts/trace-agent-concept) (`trc-concept`)
- [Agent Monitoring Dashboard](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/how-to-monitor-agents-dashboard) (`trc-dashboard`)
- [Monitor AI agents in Application Insights](https://learn.microsoft.com/en-us/azure/azure-monitor/app/agents-view) (`trc-appinsights`)
