# P07 Magentic (managed open-ended work)

A manager writes a plan, assigns work, tracks progress and replans when the team is stuck.

## Use it when

- The steps cannot be known in advance, for example an investigation.
- Someone can review the plan before work starts.

**Simpler option:** Use P10 when the steps can be listed and approved. Magentic is the most expensive pattern, so choose it last.

## Resources and roles

- **Resources:** Foundry project, one chat model, hosted agent or the scenario's Container App to run the code.
- **Roles:** You: Foundry User. Give the workers read-only tools.

## Build in the portal

1. Do B2 for `researcher` and `analyst`.
2. Keep the manager in code.
3. Run the starter with `AGENT_SOURCE=portal`.

## Build in code

Starter: [`p07_magentic.py`](../../assets/starters/p07_magentic.py)

1. Run `python p07_magentic.py "<open question>"` and review the plan it prints.
2. Keep the limits: 8 rounds, 2 stalls, 1 restart.
3. For a hack, run it from the app or a terminal. Hosting needs extra saved types for the plan review (see B3).

## Agent instructions

`manager`:

```text
Coordinate the team to answer the question with evidence.
- Give each step to the person who can do it.
- Stop as soon as the question is answered.
- If two rounds bring nothing new, say what is missing and stop.
```

`researcher`:

```text
Find evidence in the supplied material. Give the source for every claim. Say "nothing found" instead of guessing.
```

`analyst`:

```text
Compare the evidence and calculate. Show your working. State what is uncertain and what would settle it.
```

**Sample Foundry skills:** [safe-tool-use](../../assets/foundry-skills/safe-tool-use/SKILL.md), [evidence-review](../../assets/foundry-skills/evidence-review/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Find out why late deliveries rose last month and what to change first. | A plan to review, then an answer with sources |
| Press Enter at the plan | Work starts only after this approval |

## Failure test

Ask about data that does not exist. The manager must stop inside the limits and say what is missing.

## Done when

- [ ] Nothing ran before the plan was approved.
- [ ] The run ended inside the limits.
- [ ] Each claim has a source.

**If a team is stuck:** A run that stops without an answer usually has a question that is too wide. Narrow the time range or the record set.

## Sources

- [Magentic orchestration](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/magentic) (`af-magentic`)
- [Built-in orchestrations](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/) (`af-orchestrations`)
- [Agent Framework workflow samples (Python)](https://github.com/microsoft/agent-framework/tree/main/python/samples/03-workflows) (`gh-af-workflow-samples`)
- [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) (`arc-agent-patterns`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 23-25
