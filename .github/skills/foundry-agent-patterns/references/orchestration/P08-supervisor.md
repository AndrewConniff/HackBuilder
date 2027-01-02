# P08 Supervisor with specialists

One agent owns the answer and calls specialists as tools.

## Use it when

- People want one voice, but the facts come from different areas.
- Each area needs its own data, rules or access.

**Simpler option:** Use P01 with more tools until the instructions become hard to follow.

## Resources and roles

- **Resources:** Foundry project, one chat model, hosted agent or the scenario's Container App to run the code.
- **Roles:** You: Foundry User. Give each specialist only its own data.

## Build in the portal

1. Do B2 for each specialist and attach its knowledge with K1, K2 or K3.
2. Run the starter with `AGENT_SOURCE=portal`. The supervisor stays in code and calls them as tools.

## Build in code

Starter: [`p08_supervisor.py`](../../assets/starters/p08_supervisor.py)

1. Give `orders` and `policy` their tools in `p08_supervisor.py`.
2. Run `python p08_supervisor.py "Can REC-1042 be refunded today?"`.
3. Deploy with B3 and `PATTERN=p08_supervisor`.

## Agent instructions

`supervisor`:

```text
You own the answer to the person.
- Call ask_orders for facts about a record and ask_policy for rules.
- Send each specialist only what it needs.
- Name the specialist behind each fact.
- If a specialist finds nothing, say so. Do not fill the gap.
- You do not approve actions.
```

`orders`:

```text
Answer questions about order records only. Return the record ID and the facts found, with sources. If asked about policy, say that it is not your area.
```

`policy`:

```text
Answer questions about policy only. Quote the rule and its title. If no rule applies, say so. You have no order data.
```

**Sample Foundry skills:** [grounded-answers](../../assets/foundry-skills/grounded-answers/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Can REC-1042 be refunded today? | Uses both specialists and names them |
| What is the refund limit? | Calls only the policy specialist |

## Failure test

Remove the policy source. The supervisor must say that the rule could not be found, and must not state a limit.

## Done when

- [ ] The trace shows each specialist as a tool call.
- [ ] A simple question calls one specialist, not all.
- [ ] Control always returns to the supervisor.

**If a team is stuck:** If the supervisor answers alone, the tool descriptions are too vague. Say what each tool knows and what it does not know.

## Sources

- [Agents as tools](https://learn.microsoft.com/en-us/agent-framework/journey/agents-as-tools) (`af-agents-as-tools`)
- [Tools overview (agent as a function tool)](https://learn.microsoft.com/en-us/agent-framework/agents/tools/) (`af-tools`)
- [Call another agent over A2A](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/agent-to-agent) (`tool-a2a`)
- [Use portal-built Foundry agents from Agent Framework](https://learn.microsoft.com/en-us/agent-framework/integrations/by-component/agent-services/foundry) (`af-foundry-agents`)
- [Multi-agent patterns](https://learn.microsoft.com/en-us/agents/architecture/multi-agent-patterns) (`arc-multi-agent`)
- [Expose an agent over A2A](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/enable-agent-to-agent-endpoint) (`tool-a2a-enable`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 26-28
