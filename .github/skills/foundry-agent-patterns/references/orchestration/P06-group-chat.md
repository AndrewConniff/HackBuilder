# P06 Moderated group chat

A moderator lets agents with different views challenge a proposal, then records the decision.

## Use it when

- The decision needs real objections, for example risk against speed.
- People want to see why a choice was made.

**Simpler option:** Use P03 when views do not need to react to each other. Use P12 when one reviewer is enough.

## Resources and roles

- **Resources:** Foundry project, one chat model, hosted agent or the scenario's Container App to run the code. Each round adds the whole discussion to the prompt, so cost grows quickly.
- **Roles:** You: Foundry User.

## Build in the portal

1. Do B2 for `proposer`, `challenger` and `compliance`.
2. Keep the moderator in code. It needs structured output that the builder sets.
3. Run the starter with `AGENT_SOURCE=portal`.

## Build in code

Starter: [`p06_group_chat.py`](../../assets/starters/p06_group_chat.py)

1. Run `python p06_group_chat.py "<question>"`.
2. Keep `MAX_REPLIES` at 6 or lower for a hack.
3. Deploy with B3 and `PATTERN=p06_group_chat`.

## Agent instructions

`moderator`:

```text
You run a case review. Start with proposer, then challenger, then compliance.
Return to proposer only for an objection that has no answer yet.
Finish with: the decision, the objections that remain open, and who owns the next step.
```

`proposer`:

```text
Propose one decision with its evidence. Change it only for a valid objection, and say what changed.
```

`challenger`:

```text
Give the single strongest objection to the current proposal, with evidence. If none is left, write NO OPEN OBJECTION. Never agree just to finish.
```

`compliance`:

```text
Say whether the proposal breaks a stated rule. Quote the rule and its title. If no rule applies, say so.
```

**Sample Foundry skills:** [evidence-review](../../assets/foundry-skills/evidence-review/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| REC-1042: should we refund both charges before the bank confirms? | A decision, its objections and an owner |
| Should we refund REC-1043, which was billed correctly? | The challenger stops a wrong proposal |

## Failure test

Ask a question with no evidence. The chat must end at the limit with open objections, not with false agreement.

## Done when

- [ ] At least one objection changed or confirmed the proposal.
- [ ] The discussion ends within the limit.
- [ ] Open objections appear in the result.

**If a team is stuck:** Endless agreement means that the challenger has no evidence of its own. Give it a different source from the proposer.

## Sources

- [Group chat orchestration](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/group-chat) (`af-group-chat`)
- [Built-in orchestrations](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/) (`af-orchestrations`)
- [Use portal-built Foundry agents from Agent Framework](https://learn.microsoft.com/en-us/agent-framework/integrations/by-component/agent-services/foundry) (`af-foundry-agents`)
- [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) (`arc-agent-patterns`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 20-22
