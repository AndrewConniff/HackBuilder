# P16 Swarm

Equal agents pass work among themselves, without a manager, until the goal is met.

## Use it when

- Comparing emergent teamwork with managed teamwork is the point of the exercise.

**Simpler option:** Use P08 or P05. They do the same work with clearer control. Agent Framework marks autonomous handoff as experimental.

## Resources and roles

- **Resources:** Foundry project, one chat model, code that runs in the app.
- **Roles:** You: Foundry User. Read-only tools only.

## Build in the portal

1. This pattern has no portal-only route. Write and test the instructions in the portal, then copy them into the starter.

## Build in code

Starter: [`p16_swarm.py`](../../assets/starters/p16_swarm.py)

1. Run `python p16_swarm.py "Choose a replacement supplier for item SKU-204."`.
2. Keep all three limits: turns per agent, total messages and seconds.
3. Run the same goal with P08 and compare cost and quality.

## Agent instructions

`every peer`:

```text
You are one of three equal peers: sourcing finds options, pricing compares cost, quality checks risks.
- Do your part, then hand to the peer who should act next.
- Never hand straight back without adding something new.
- Write WORK COMPLETE when the goal is met with evidence.
- You never buy, order or contact anyone.
```

**Sample Foundry skills:** [case-handoff](../../assets/foundry-skills/case-handoff/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Choose a replacement supplier for item SKU-204. | An option with cost and risk, inside the limits |
| Choose the best supplier in the world. | Stops at a limit and goes to a person |

## Failure test

Give a goal that cannot be met. The run must stop at a limit and say so.

## Done when

- [ ] A limit in code ended every run that did not finish.
- [ ] The team can say why they would or would not use it.

**If a team is stuck:** Two agents passing work back and forth is the normal failure. The rule about adding something new reduces it.

## Sources

- [Handoff orchestration](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/handoff) (`af-handoff`)
- [Agent Framework workflow samples (Python)](https://github.com/microsoft/agent-framework/tree/main/python/samples/03-workflows) (`gh-af-workflow-samples`)
- [Multi-agent patterns](https://learn.microsoft.com/en-us/agents/architecture/multi-agent-patterns) (`arc-multi-agent`)
- [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) (`arc-agent-patterns`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 50-52
