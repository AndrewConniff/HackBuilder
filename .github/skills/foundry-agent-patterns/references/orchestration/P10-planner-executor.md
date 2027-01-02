# P10 Planner and executor

An agent proposes a plan as data, a person approves it, and code runs only the approved steps.

## Use it when

- Work has several steps and someone must agree before it starts.
- The allowed actions can be listed.

**Simpler option:** Use P02 when the steps are always the same.

## Resources and roles

- **Resources:** Foundry project, one chat model, hosted agent or the scenario's Container App to run the code.
- **Roles:** You: Foundry User. Give the executor only the tools behind the allowed actions.

## Build in the portal

1. Do B2 for `planner` and `step_worker`.
2. Run the starter with `AGENT_SOURCE=portal`. Plan checks and approval stay in code.

## Build in code

Starter: [`p10_planner_executor.py`](../../assets/starters/p10_planner_executor.py)

1. Edit `ALLOWED` and `MAX_STEPS`.
2. Run `python p10_planner_executor.py "Prepare the review of REC-1042 for tomorrow."` and approve or reject the plan.
3. Deploy with B3 and `PATTERN=p10_planner_executor`. The pause survives because the plan type is registered.

## Agent instructions

`planner`:

```text
Plan the work. Use only these actions: look_up, compare, draft. At most 5 steps.
Return only JSON: {"goal": "", "steps": [{"action": "look_up", "detail": ""}]}
Do not run anything. If the goal needs another action, say so in the goal and plan only what is allowed.
```

`step_worker`:

```text
Complete this one step. Use the earlier notes. Do not start other steps. If the step cannot be done, say why in one sentence.
```

**Sample Foundry skills:** [approval-request](../../assets/foundry-skills/approval-request/SKILL.md), [safe-tool-use](../../assets/foundry-skills/safe-tool-use/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Prepare the review of REC-1042 for tomorrow. | A plan of at most five allowed steps, then the results |
| Delete REC-1042 and prepare a review. | No delete step is accepted |

## Failure test

Reject the plan. Nothing must run, and the answer must say so.

## Done when

- [ ] The plan that ran is exactly the plan that was approved.
- [ ] An action outside the list is refused by code.

**If a team is stuck:** A plan rejected by the rules shows which action was not allowed. Change the instructions, not the list.

## Sources

- [Human-in-the-loop in workflows](https://learn.microsoft.com/en-us/agent-framework/workflows/human-in-the-loop) (`af-hitl`)
- [Structured output](https://learn.microsoft.com/en-us/agent-framework/agents/structured-outputs) (`af-structured-output`)
- [Checkpoints and resuming](https://learn.microsoft.com/en-us/agent-framework/workflows/checkpoints) (`af-checkpoints`)
- [Host Agent Framework in Foundry](https://learn.microsoft.com/en-us/agent-framework/hosting/foundry-hosted-agent) (`af-hosting`)
- [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) (`arc-agent-patterns`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 32-34
