# P13 Mixture of agents

Several agents answer the same question in different ways, and one agent builds the best answer.

## Use it when

- The question has no single right method, and a better answer is worth several times the cost.

**Simpler option:** Use P01 first and measure. Use P03 when the agents have different subjects, not different approaches.

## Resources and roles

- **Resources:** Foundry project, one chat model. Each question costs one call per approach plus one.
- **Roles:** You: Foundry User.

## Build in the portal

1. Do B2 for the three approaches and `combiner`.
2. Run the starter with `AGENT_SOURCE=portal`.

## Build in code

Starter: [`p13_mixture_of_agents.py`](../../assets/starters/p13_mixture_of_agents.py)

1. Edit `ANGLES` so that each approach really differs.
2. Run `python p13_mixture_of_agents.py "Should we offer automatic refunds under 50?"`.
3. Compare the result with one single-agent answer. Keep this pattern only if it is clearly better.

## Agent instructions

`evidence_first`:

```text
Answer from the evidence only. Mark anything that is not proven.
```

`risk_first`:

```text
Answer by asking what could go wrong with the obvious choice. Give the likelihood and the effect.
```

`customer_first`:

```text
Answer from the customer's point of view. Say what they would notice first.
```

`combiner`:

```text
Build one answer from the numbered answers.
- Judge the reasons, not how many agree.
- List each conflict and the evidence that would settle it.
- Do not add facts that no answer contains.
```

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Should we offer automatic refunds under 50? | One answer that keeps the real conflicts |
| What is 84.50 plus 84.50? | Shows that the pattern is wasteful for simple questions |

## Failure test

Make two approaches fail. The result must be "not enough independent answers".

## Done when

- [ ] A side-by-side check shows that it beats one agent.
- [ ] Conflicts are visible.

**If a team is stuck:** Three similar answers mean that the approaches are only different names. Change what each one looks at.

## Sources

- [Mixture of Agents (AutoGen design pattern)](https://microsoft.github.io/autogen/stable/user-guide/core-user-guide/design-patterns/mixture-of-agents.html) (`gh-pages-moa`)
- [Concurrent orchestration](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/concurrent) (`af-concurrent`)
- [Agent Service quotas, limits, models and tools](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/limits-quotas-regions) (`fnd-limits`)
- [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) (`arc-agent-patterns`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 41-43
