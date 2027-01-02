# E2 Test real conversations after release

Score a sample of yesterday's real conversations from Application Insights.

## Use it when

- The agent is in use, and you want to notice when quality drops.

**Simpler option:** Use E1 before release.

## Resources and roles

- **Resources:** The Application Insights resource from T1 and one chat model.
- **Roles:** You: Foundry User. Project identity: Foundry User on the resource and Reader on Application Insights.

## Build in the portal

1. Open the agent and select **Monitor**, then the gear icon.
2. Under **Recurring evaluations**, select **Create recurring evaluation**.
3. Start with a small sample each hour. Judge calls cost tokens.
4. Look at the evaluation chart on **Monitor** after the first run.

## Build in code

Starter: [`e1_chat_history.py`](../../assets/starters/e1_chat_history.py)

1. Run `python e1_chat_history.py --deployed <agent>:<number> --hours 24 --minimum 0.8`.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Run it after ten conversations | A score for each criterion |

## Failure test

Run it for an hour without conversations. It must fail with "nothing was scored", not pass.

## Done when

- [ ] A scheduled evaluation exists.
- [ ] An empty result counts as a failure.

**If a team is stuck:** If nothing is found, wait for the data to arrive, and use a window of at least 15 minutes.

## Good to know

- Conversations near the edge of the time window are left out on purpose, because they may not be finished.

## Sources

- [Evaluate deployed conversations](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/cloud-evaluation-deployed-conversations) (`evl-deployed`)
- [Continuous and scheduled evaluation](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/continuous-scheduled-evaluation) (`evl-continuous`)
- [Agent Monitoring Dashboard](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/how-to-monitor-agents-dashboard) (`trc-dashboard`)
- [Get evaluation results](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/cloud-evaluation-results) (`evl-results`)
