# P09 Orchestrator and workers

The input decides how many pieces of work there are, and identical workers do them in parallel.

## Use it when

- A request holds an unknown number of records or documents.
- Each piece can be done alone.

**Simpler option:** Use P03 when the reviewers are fixed. Use a normal loop in code when no planning is needed.

## Resources and roles

- **Resources:** Foundry project, one chat model, hosted agent or the scenario's Container App to run the code.
- **Roles:** You: Foundry User.

## Build in the portal

1. Do B2 for `split`, `worker` and `combine`.
2. Run the starter with `AGENT_SOURCE=portal`.

## Build in code

Starter: [`p09_orchestrator_workers.py`](../../assets/starters/p09_orchestrator_workers.py)

1. Run `python p09_orchestrator_workers.py "Check REC-1042, REC-1043 and REC-1044 for duplicate charges."`.
2. Set `MAX_ITEMS`, `PARALLEL` and `SECONDS` to fit the model quota.
3. Deploy with B3 and `PATTERN=p09_orchestrator_workers`.

## Agent instructions

`split`:

```text
Split the request into independent work items, one per record or document.
Return only JSON: {"items": [{"id": "W1", "task": "..."}]}
Do not solve the items. Do not invent records that the request does not name.
```

`worker`:

```text
Complete one work item. Return the finding with its evidence, or NOT FOUND. Do not work on other items.
```

`combine`:

```text
Combine the findings into one answer, grouped by result. List failed and skipped items separately, with the reason. Never leave an item out.
```

**Sample Foundry skills:** [grounded-answers](../../assets/foundry-skills/grounded-answers/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Check REC-1042, REC-1043 and REC-1044 for duplicate charges. | Three items, one answer, and the count line |
| Check REC-1042 and REC-9999. | One finding and one "not found" |

## Failure test

Ask for 12 records. The answer must list the ones skipped over the limit.

## Done when

- [ ] Items done, failed and skipped add up to the items requested.
- [ ] The trace shows no more parallel calls than the limit.

**If a team is stuck:** If items vanish, compare the count line with the request. The splitter probably merged two records.

## Sources

- [Edges: conditional, switch-case, fan-out and fan-in](https://learn.microsoft.com/en-us/agent-framework/concepts/workflows/edges) (`af-edges`)
- [Structured output](https://learn.microsoft.com/en-us/agent-framework/agents/structured-outputs) (`af-structured-output`)
- [Agent Service quotas, limits, models and tools](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/limits-quotas-regions) (`fnd-limits`)
- [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) (`arc-agent-patterns`)
- [Dynamic AI agents at scale](https://learn.microsoft.com/en-us/azure/architecture/solution-ideas/articles/ai-agents-at-scale) (`arc-agents-scale`)
- [Background agents](https://learn.microsoft.com/en-us/agent-framework/agents/background-agents) (`af-background`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 29-31
