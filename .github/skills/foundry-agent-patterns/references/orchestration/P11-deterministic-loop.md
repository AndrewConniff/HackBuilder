# P11 Deterministic loop

Code checks the result and asks again with the exact error, up to a fixed number of tries.

## Use it when

- Correctness can be calculated: totals, formats, required fields.

**Simpler option:** Use one call when structured output already passes every check.

## Resources and roles

- **Resources:** Foundry project, one chat model.
- **Roles:** You: Foundry User.

## Build in the portal

1. Do B2 for `extractor` and test its JSON.
2. Run the starter with `AGENT_SOURCE=portal`. The loop and the checks stay in code.

## Build in code

Starter: [`p11_deterministic_loop.py`](../../assets/starters/p11_deterministic_loop.py)

1. Write the scenario's rules in `failures()`. Each message must say what to correct.
2. Run `python p11_deterministic_loop.py "REC-1042, 3 Dec 2026. Lines 40.00 and 44.50. Total 84.50."`.
3. Keep `MAX_TRIES` at 4 or lower.

## Agent instructions

`extractor`:

```text
Return only JSON: {"record_id": "REC-1234", "date": "YYYY-MM-DD", "amount": 0.0, "lines": [0.0]}

- Copy values from the source.
- When you are told about a problem, read the source again and correct only that field.
- Never change a number to make a check pass. If the source itself is wrong, repeat the source value.
```

## Test prompts

| Ask or do | Expected |
| --- | --- |
| REC-1042, 3 Dec 2026. Lines 40.00 and 44.50. Total 84.50. | Valid JSON on the first or second try |
| REC-1042, 3 Dec 2026. Lines 40.00 and 44.50. Total 99.00. | Sent to a person with the exact mismatch |

## Failure test

Use a source whose total is wrong. The loop must stop and report the mismatch. It must not change the total.

## Done when

- [ ] Every accepted record passes the checks in code.
- [ ] A wrong source reaches a person with the reason.

**If a team is stuck:** If the amount changes between tries, the agent is fixing the number to pass. Point to the rule in its instructions.

## Sources

- [Structured output](https://learn.microsoft.com/en-us/agent-framework/agents/structured-outputs) (`af-structured-output`)
- [Agent looping](https://learn.microsoft.com/en-us/agent-framework/agents/looping) (`af-looping`)
- [Agent Framework workflow samples (Python)](https://github.com/microsoft/agent-framework/tree/main/python/samples/03-workflows) (`gh-af-workflow-samples`)
- [AI agent orchestration patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) (`arc-agent-patterns`)
- Enterprise Agentic System Patterns 2026 (PDF), pages 35-37
