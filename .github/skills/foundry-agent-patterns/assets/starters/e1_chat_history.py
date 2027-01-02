"""E1 and E5: score whole conversations, and fail when the result is below the bar.

    python e1_chat_history.py <conversations.jsonl> [--minimum 0.8]
    python e1_chat_history.py --deployed <agent-name>:<version> --hours 24 [--minimum 0.8]

The first form reads saved chat history. The second reads real conversations from Application Insights.
Exit code 1 means a criterion is under the minimum, or that nothing was scored.
"""

import argparse
import os
import sys
import time

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

CRITERIA = ["task_completion", "customer_satisfaction", "coherence", "groundedness"]
USES_TOOLS = {"task_completion", "groundedness"}
SCHEMA = {"type": "custom", "include_sample_schema": False, "item_schema": {
    "type": "object", "required": ["messages"],
    "properties": {"messages": {"type": "array"}, "tool_definitions": {"type": "array"}}}}


def criteria(model: str, setting: str) -> list[dict]:
    found = []
    for name in CRITERIA:
        mapping = {"messages": "{{item.messages}}"}
        if name in USES_TOOLS:
            mapping["tool_definitions"] = "{{item.tool_definitions}}"
        found.append({"type": "azure_ai_evaluator", "name": name, "evaluator_name": f"builtin.{name}",
                      "initialization_parameters": {setting: model}, "data_mapping": mapping})
    return found


def from_file(project, path: str) -> tuple[dict, dict]:
    dataset = project.datasets.upload_file(name="chat-history", version=str(int(time.time())), file_path=path)
    return SCHEMA, {"type": "jsonl", "source": {"type": "file_id", "id": dataset.id}}


def from_traces(agent: str, hours: int) -> tuple[dict, dict]:
    name, _, version = agent.partition(":")
    now = int(time.time())
    source = {"type": "agent_filter", "agent_name": name, "max_traces": 50,
              "start_time": now - hours * 3600, "end_time": now + 600}  # 600 covers ingestion delay.
    if version:
        source["agent_version"] = version
    return ({"type": "azure_ai_source", "scenario": "traces"},
            {"type": "azure_ai_trace_data_source_preview", "trace_source": source})


def verdict(results, minimum: float) -> tuple[bool, list[str]]:
    """An empty result is a failure: a gate that scored nothing has checked nothing."""
    lines, passed = [], True
    for result in results:
        total = result.passed + result.failed
        rate = result.passed / total if total else 0.0
        ok = total > 0 and rate >= minimum
        passed = passed and ok
        name = getattr(result, "testing_criteria", None) or getattr(result, "name", None) or "criterion"
        lines.append(f"{'PASS' if ok else 'FAIL'} {name}: {result.passed}/{total}")
    return passed and bool(lines), lines or ["FAIL nothing was scored"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", nargs="?")
    parser.add_argument("--deployed", metavar="AGENT:VERSION")
    parser.add_argument("--hours", type=int, default=24)
    parser.add_argument("--minimum", type=float, default=0.8)
    args = parser.parse_args(argv)
    if bool(args.file) == bool(args.deployed):
        parser.error("Give a conversations file or --deployed, not both.")
    project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential())
    openai = project.get_openai_client()
    schema, source = from_file(project, args.file) if args.file else from_traces(args.deployed, args.hours)
    evaluation = openai.evals.create(name="Conversation quality", data_source_config=schema,
                                     testing_criteria=criteria(
        os.environ["FOUNDRY_MODEL"], "deployment_name" if args.file else "model"))
    run = openai.evals.runs.create(eval_id=evaluation.id, name="conversation-run", data_source=source,
                                   extra_body={"evaluation_level": "conversation"})
    while run.status not in ("completed", "failed", "canceled", "cancelled"):
        time.sleep(5)
        run = openai.evals.runs.retrieve(run_id=run.id, eval_id=evaluation.id)
    if run.status != "completed":
        print(f"The evaluation ended as {run.status}: {run.error}")
        return 1
    passed, lines = verdict(run.per_testing_criteria_results or [], args.minimum)
    print("\n".join(lines), f"\nreport={run.report_url}")
    return 0 if passed and not run.result_counts.errored else 1


if __name__ == "__main__":
    sys.exit(main())
