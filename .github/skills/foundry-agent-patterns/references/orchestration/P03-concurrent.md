# P03 Concurrent review (fan-out and fan-in)

Several specialists look at the same case at the same time, then one step merges the findings.

## Use it when

- The views are independent: policy, finance, customer impact.
- Waiting for them one by one is too slow, or one view would bias the next.

**Simpler option:** Use P02 when one view needs the result of another.

## Resources and roles

- **Resources:** Foundry project, one chat model, hosted agent or the scenario's Container App to run the code. Model quota must cover the parallel calls.
- **Roles:** You: Foundry User. Hosted agent: see B3.

## Build in the portal

1. Do B2 four times: `policy`, `finance`, `customer` and `merge`.
2. Give each reviewer only the knowledge it needs.
3. Run the starter with `AGENT_SOURCE=portal`.

## Build in code

Starter: [`p03_concurrent.py`](../../assets/starters/p03_concurrent.py)

1. Run `python p03_concurrent.py "<case text>"`.
2. Edit `REVIEWERS`. Keep three to five. Each one must be able to say "no finding".
3. Deploy with B3 and `PATTERN=p03_concurrent`.

## Agent instructions

`policy`:

```text
Check the case against policy only.
- Quote the rule and its title for every finding.
- Say "no finding" when no rule applies.
- Do not comment on amounts or tone.
```

`finance`:

```text
Check amounts, dates and duplicates only.
- Show each calculation.
- Say "no finding" when the numbers agree.
- Do not judge policy.
```

`customer`:

```text
Check the effect on the customer only.
- List what was promised and what was delivered, with dates.
- Say "no finding" when nothing was missed.
```

`merge`:

```text
You merge independent reviews.
1. List what the reviewers agree on.
2. List every disagreement with both views.
3. Give one recommendation and the evidence that decides it.
4. Name any review that is missing.

Never hide a disagreement. Never add a fact.
```

**Sample Foundry skills:** [evidence-review](../../assets/foundry-skills/evidence-review/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| REC-1042: billed twice, 84.50 each. Refund promised in 5 days, now day 12. | Three reviews and one recommendation |
| REC-1043: billed once, paid on time. | "No finding" from each reviewer, and no invented problem |

## Failure test

Make one reviewer return nothing. The merged answer must name the missing review.

## Done when

- [ ] The trace shows the reviewers overlapping in time.
- [ ] Disagreements and missing reviews are visible in the answer.

**If a team is stuck:** Error 429 means that the parallel calls exceed the model quota. Lower the number of reviewers before you ask for more quota.

## Sources

- [Concurrent orchestration](https://learn.microsoft.com/en-us/agent-framework/workflows/orchestrations/concurrent) (`af-concurrent`)
- [Edges: conditional, switch-case, fan-out and fan-in](https://learn.microsoft.com/en-us/agent-framework/concepts/workflows/edges) (`af-edges`)
- [Agent Service quotas, limits, models and tools](https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/limits-quotas-regions) (`fnd-limits`)
- [Use portal-built Foundry agents from Agent Framework](https://learn.microsoft.com/en-us/agent-framework/integrations/by-component/agent-services/foundry) (`af-foundry-agents`)
- [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) (`arc-agent-patterns`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 11-13
