# L3 Let Foundry draft and test a fix

The optimizer writes new instruction candidates, tests them on a dataset and compares them with the current version.

## Use it when

- The problem is in the wording of instructions or tool descriptions.

**Simpler option:** Edit the instructions yourself when the fix is obvious, then run E5.

## Resources and roles

- **Resources:** An evaluation model, and an optimization model from the supported list in `fbk-optimizer`.
- **Roles:** You: Foundry User.

## Build in the portal

1. Pin the current version first (B4). Otherwise a promoted candidate is served at once.
2. From an insight: **Insights** > **Select insights** > **Fix insights** > **Create**.
3. From a dataset: **Optimize** > **Create optimization run**. Choose the version, the dataset from E4 and the evaluators, then **Submit**.
4. Compare each candidate with the baseline. Read the changed wording, not only the score.
5. Select **Promote candidate**. This creates a new version. It is not served, because the old one is pinned.
6. Run E5 on the new version, then publish it with L4.

## Build in code

1. Hosted agents use the steps in `fbk-optimize-hosted`. Prompt agents start in the portal.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Optimize for one confirmed insight | A candidate that improves it without lowering the rest |

## Failure test

If every candidate is worse, keep the current version and say so. That is a valid result.

## Done when

- [ ] The candidate improved the chosen problem.
- [ ] E5 passed on the new version.
- [ ] The served version did not change by itself.

**If a team is stuck:** Tools run for real while candidates are tested. Use read-only tools or test data.

## Good to know

- Agents that use the Copilot harness are not supported by the portal optimizer.
- The model that the scenario uses may not be on the list of optimization models. Deploy one that is, if the policy allows it.

## Sources

- [Agent optimizer overview](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/agent-optimizer-overview) (`fbk-optimizer`)
- [Optimize a prompt agent](https://learn.microsoft.com/en-us/azure/foundry/agents/quickstarts/quickstart-optimize-prompt-agent) (`fbk-optimize-prompt`)
- [Fix insights with the optimizer](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/optimize-agents-from-insights) (`fbk-optimize-insights`)
- [Optimize a hosted agent](https://learn.microsoft.com/en-us/azure/foundry/agents/quickstarts/quickstart-optimize-hosted-agent) (`fbk-optimize-hosted`)
- [Optimize skills from past conversations](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/optimize-skills-from-traces) (`fbk-optimize-skills`)
