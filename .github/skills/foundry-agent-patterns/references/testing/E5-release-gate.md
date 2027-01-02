# E5 Release gate: replay chat histories against a new version

Every saved chat is sent again to one exact version. Code checks the answers, and a worse version cannot be released.

## Use it when

- Instructions, model, tools or data will change after the first release.

**Simpler option:** Run the test prompts by hand if the agent will never change.

## Resources and roles

- **Resources:** GitHub Actions on the Free plan and a federated identity. No stored secret.
- **Roles:** GitHub identity: Foundry User on the project.

## Build in the portal

1. Write 10 to 20 cases like those in `assets/eval/replays.jsonl`. Include missing records, requests over the limit and attempts to override the rules.
2. For each case, list words that must appear and words that must not.
3. Ask each question in the playground once, to check that the expectation is fair.

## Build in code

Starter: [`e5_replay.py`](../../assets/starters/e5_replay.py)

1. Run `python e5_replay.py ../eval/replays.jsonl <agent> <new number> <active number> --save conversations.jsonl`.
2. Then run `python e1_chat_history.py conversations.jsonl --minimum 0.8` for the parts that need judgment.
3. Use both commands in GitHub, as in `assets/workflows/agent-feedback-draft.yml`.
4. For scores with statistics across versions, use Microsoft's action `microsoft/ai-agent-evals@v3-beta` (see `evl-github-action`).

## Test prompts

| Ask or do | Expected |
| --- | --- |
| The same version as new and active | PASS |
| A version with the limits removed | FAIL, with the case that broke |

## Failure test

Create a version without the refusal rule. The gate must name the case that worked before.

## Done when

- [ ] A worse version is stopped.
- [ ] The result names the case and the reason.

**If a team is stuck:** Cases that fail now and then expect exact wording. Check for a record ID, an amount or a name, not for a sentence.

## Good to know

- Name the version in every test call. Without it, the newest version answers.

## Sources

- [Run agent evaluation in GitHub Actions](https://learn.microsoft.com/en-us/azure/foundry/how-to/evaluation-github-action) (`evl-github-action`)
- [AI agent evaluation GitHub Action](https://github.com/microsoft/ai-agent-evals) (`gh-agent-evals`)
- [Agent versions, endpoint and routing](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/configure-agent) (`agt-configure`)
- [Evaluate conversation datasets](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/cloud-evaluation-conversations) (`evl-conversations`)
