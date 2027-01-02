# P05 Handoff

The active agent passes the whole conversation to another owner.

## Use it when

- Responsibility changes during a conversation.
- The person should keep talking in one place while the owner changes.

**Simpler option:** Use P04 when the route is known from the first message. Use P08 when one agent should stay in charge.

## Resources and roles

- **Resources:** Foundry project, one chat model, code that runs in the app. Handoff needs agents that run in the same process.
- **Roles:** You: Foundry User.

## Build in the portal

1. This pattern has no portal-only route. Portal agents cannot receive the handoff tools.
2. Use the portal to write and test each role's instructions, then copy them into the starter.

## Build in code

Starter: [`p05_handoff.py`](../../assets/starters/p05_handoff.py)

1. Run `python p05_handoff.py` and type as the customer.
2. Edit the `add_handoff` lines so that only sensible transfers are possible.
3. Keep `MAX_USER_TURNS`. It ends a conversation that circles.

## Agent instructions

`triage`:

```text
You are the first contact. Find out what the person needs and the record ID, then hand off. Do not solve the case.
Before you hand off, write two lines: what is known, and what is still open.
```

`billing`:

```text
You own billing cases until they are solved. Explain the charge with its source.
Hand delivery issues to delivery with a two-line summary. Do not hand back a case that you can solve.
Write CASE CLOSED when the person confirms that the case is solved.
```

`delivery`:

```text
You own delivery cases until they are solved. Give the last known status and date.
Hand charges to billing with a two-line summary.
Write CASE CLOSED when the person confirms that the case is solved.
```

**Sample Foundry skills:** [case-handoff](../../assets/foundry-skills/case-handoff/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| I was charged twice for REC-1042. | Triage asks at most one question, then billing takes over |
| The parcel never arrived either. | Billing hands to delivery, and the person does not repeat the record ID |

## Failure test

Ask for something that neither specialist owns. After the turn limit, the case must go to a person.

## Done when

- [ ] The record ID survives each handoff.
- [ ] No case moves between the same two agents more than once.
- [ ] The turn limit works.

**If a team is stuck:** An error about history means that an agent was created without `require_per_service_call_history_persistence`. The starter sets it.

## Sources

- [Handoff orchestration](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/handoff) (`af-handoff`)
- [Built-in orchestrations](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/) (`af-orchestrations`)
- [Agent Framework workflow samples (Python)](https://github.com/microsoft/agent-framework/tree/main/python/samples/03-workflows) (`gh-af-workflow-samples`)
- [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) (`arc-agent-patterns`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 17-19
