# P12 Evaluator and optimizer

One agent writes, another scores against a rubric, and the writer fixes what failed.

## Use it when

- Quality needs judgment: tone, clarity, support for each claim.
- The rubric can be written down.

**Simpler option:** Use P11 when code can check the result.

## Resources and roles

- **Resources:** Foundry project, one chat model.
- **Roles:** You: Foundry User.

## Build in the portal

1. Do B2 for `writer` and `reviewer`.
2. Give the reviewer a draft with a known error. It must find it.
3. Run the starter with `AGENT_SOURCE=portal`.

## Build in code

Starter: [`p12_evaluator_optimizer.py`](../../assets/starters/p12_evaluator_optimizer.py)

1. Replace `RUBRIC` with three to five rules that a person would agree on.
2. Run `python p12_evaluator_optimizer.py "<facts>"`.
3. Deploy with B3 and `PATTERN=p12_evaluator_optimizer`.

## Agent instructions

`writer`:

```text
Write a customer update from the facts. Use only those facts. Under 120 words.
When you receive feedback, fix only what it names and keep the rest.
```

`reviewer`:

```text
Score the draft against the rubric. Return only JSON:
{"passed": false, "failed_rules": [1], "feedback": ""}

- Fail any claim that the facts do not support.
- feedback names the sentence and the smallest fix.
- Do not rewrite the draft. Do not pass a draft because it was revised.
```

**Sample Foundry skills:** [evidence-review](../../assets/foundry-skills/evidence-review/SKILL.md).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| REC-1042 was charged twice. Refund approved 3 Dec. Dana Silva owns it. | An accepted update with owner and date |
| REC-1042 was charged twice. | Sent to a person: no owner and no date in the facts |

## Failure test

Leave the owner out of the facts. The writer must not invent one, and the result must go to a person.

## Done when

- [ ] The reviewer catches a planted error.
- [ ] At most two revisions ran.
- [ ] An unfinished draft is never shown as accepted.

**If a team is stuck:** If everything passes at once, the rubric is too soft. Add a rule that the current draft breaks.

## Sources

- [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) (`arc-agent-patterns`)
- [Structured output](https://learn.microsoft.com/en-us/agent-framework/agents/structured-outputs) (`af-structured-output`)
- [Rubric evaluators](https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-evaluators/rubric-evaluators) (`evl-rubric`)
- [Agent Framework workflow samples (Python)](https://github.com/microsoft/agent-framework/tree/main/python/samples/03-workflows) (`gh-af-workflow-samples`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 38-40
