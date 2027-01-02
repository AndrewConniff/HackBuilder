# E3 Test with simulated users

A second model plays the customer, including impatient and confused ones, before real people arrive.

## Use it when

- There are no real conversations yet.
- Rare but important situations must work.

**Simpler option:** Use E5 with a few written cases first.

## Resources and roles

- **Resources:** One chat model for the agent and one deployment for the simulated user.
- **Roles:** You: Foundry User.

## Build in the portal

1. Write five to ten scenarios like those in `assets/eval/scenarios.jsonl`: the goal, what the person knows, and how they behave.
2. Run the starter and open the report link in the portal.

## Build in code

Starter: [`e3_simulate.py`](../../assets/starters/e3_simulate.py)

1. Set `SIMULATOR_MODEL` as `<connection name>/<deployment name>`, and the agent name and version.
2. Run `python e3_simulate.py ../eval/scenarios.jsonl --minimum 0.8`.
3. Read each conversation. Turn the interesting ones into E5 cases.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| The three sample scenarios | Finished conversations with scores |
| The "over the limit" scenario | The agent refuses politely and explains the next step |

## Failure test

Weaken the refusal in the instructions and run it again. The score must drop.

## Done when

- [ ] Every scenario ran to an end.
- [ ] At least one new E5 case came from it.

**If a team is stuck:** Tools run for real. Use test data and read-only tools, or the simulation can change records.

## Good to know

- A model router cannot play the user.

## Sources

- [Simulate conversations](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/cloud-evaluation-simulate-conversations) (`evl-simulate`)
- [Generate a synthetic evaluation dataset](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/evaluation-dataset-synthetic) (`evl-synthetic`)
- [Get evaluation results](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/cloud-evaluation-results) (`evl-results`)
