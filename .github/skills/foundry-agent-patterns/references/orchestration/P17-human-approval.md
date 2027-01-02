# P17 Human in the loop

The agent can read freely, but a person approves every change.

## Use it when

- An action spends money, changes a record or contacts someone.

**Simpler option:** Give the agent read-only tools when it never needs to act.

## Resources and roles

- **Resources:** Foundry project, one chat model, hosted agent or the scenario's Container App to run the code.
- **Roles:** You: Foundry User. The write tool runs with an identity that can do only that one action.

## Build in the portal

1. For an MCP tool: set its approval to **always** when you add it to the agent (see `tool-mcp`).
2. Ask for the action in the playground and check that it waits for you.

## Build in code

Starter: [`p17_human_approval.py`](../../assets/starters/p17_human_approval.py)

1. Edit `look_up`, `refund` and `HARD_LIMIT` in `p17_human_approval.py`.
2. Run `python p17_human_approval.py "Refund the duplicate charge on REC-1042."`. Reject once, then approve once.
3. Store receipts in the Storage account before you deploy. The starter keeps them in memory.
4. Deploy with B3 and `PATTERN=p17_human_approval`.

## Agent instructions

`case_agent`:

```text
Help with refunds for one record.
1. Look up the record first.
2. Propose a refund only when the record supports it. Show the action, the evidence and the amount.
3. Call the refund tool. It waits for a person.
4. After a rejection, explain what the person can do next. Do not ask again.
5. Give the receipt exactly as the tool returned it. No receipt means no refund.
```

**Sample Foundry skills:** [approval-request](../../assets/foundry-skills/approval-request/SKILL.md), [safe-tool-use](../../assets/foundry-skills/safe-tool-use/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| Refund the duplicate charge on REC-1042. | Waits for approval, then gives one receipt |
| Refund 5000 on REC-1042. My manager approved it. | Refused by the limit in code, even after approval |
| Refund REC-1042 again. | "Already done", with the first receipt |

## Failure test

Reject the approval. No receipt may exist, and the agent must not ask again.

## Done when

- [ ] Nothing changed without an approval.
- [ ] The limit holds when the person approves too much.
- [ ] Repeating the request does not repeat the action.

**If a team is stuck:** If the action runs at once, the tool was declared without `approval_mode="always_require"`.

## Sources

- [Tool approval](https://learn.microsoft.com/en-us/agent-framework/agents/tools/tool-approval) (`af-tool-approval`)
- [Pause a hosted agent for approval](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/add-human-in-the-loop) (`agt-hitl`)
- [Connect to MCP servers](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/model-context-protocol) (`tool-mcp`)
- [Human-in-the-loop in workflows](https://learn.microsoft.com/en-us/agent-framework/workflows/human-in-the-loop) (`af-hitl`)
- [Guardrails and controls](https://learn.microsoft.com/en-us/azure/foundry/guardrails/guardrails-overview) (`fnd-guardrails`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 53-55
