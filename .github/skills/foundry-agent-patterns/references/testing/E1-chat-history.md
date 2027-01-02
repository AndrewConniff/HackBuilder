# E1 Test saved chat histories

Score whole conversations from a file: was the task finished, was the person helped, was every fact supported.

## Use it when

- Quality depends on several turns, not one answer.
- You have real or written examples.

**Simpler option:** Use E5 when a word or number in the answer proves that it is right.

## Resources and roles

- **Resources:** One chat model as the judge.
- **Roles:** You: Foundry User.

## Build in the portal

1. Save conversations as JSONL, one conversation per line, with a `messages` list. See `assets/eval/conversations.jsonl`.
2. In the Foundry portal, open **Build** > **Evaluations** and create an evaluation with this file. [verify the label on screen]
3. Choose task completion, customer satisfaction, coherence and groundedness.

## Build in code

Starter: [`e1_chat_history.py`](../../assets/starters/e1_chat_history.py)

1. Run `python e1_chat_history.py ../eval/conversations.jsonl --minimum 0.8`.
2. Open the printed report link and read the reason for each failed conversation.
3. Keep failed conversations. They become the next tests.

## Test prompts

| Ask or do | Expected |
| --- | --- |
| The two sample conversations | All four criteria pass |
| A conversation with an invented amount | Groundedness fails |

## Failure test

Add one conversation with a wrong fact. The run must end with exit code 1.

## Done when

- [ ] A bad conversation fails.
- [ ] The team has read at least three reasons, not only the score.

**If a team is stuck:** A criterion that is skipped does not support whole conversations. Seven built-in evaluators do. They are listed in `evl-conversations`.

## Good to know

- Without `evaluation_level: conversation`, each turn is scored alone.
- The judge is a model and can be wrong. Check a few scores by hand before you trust the gate.

## Sources

- [Evaluate conversation datasets](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/cloud-evaluation-conversations) (`evl-conversations`)
- [Evaluate an agent](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/evaluate-agent) (`evl-agent`)
- [Get evaluation results](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/cloud-evaluation-results) (`evl-results`)
- [Evaluation datasets](https://learn.microsoft.com/en-us/azure/foundry/observability/how-to/evaluation-datasets) (`evl-datasets`)
- [Multi-turn conversation evaluation sample (Azure SDK for Python)](https://github.com/Azure/azure-sdk-for-python/blob/main/sdk/ai/azure-ai-projects/samples/evaluations/sample_multiturn_conversation_evaluation.py) (`gh-multiturn-eval-sample`)
- [Agent evaluators](https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-evaluators/agent-evaluators) (`evl-agent-evaluators`)
- [RAG evaluators](https://learn.microsoft.com/en-us/azure/foundry/concepts/evaluation-evaluators/rag-evaluators) (`evl-rag-evaluators`)
