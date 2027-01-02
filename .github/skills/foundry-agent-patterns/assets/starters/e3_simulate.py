"""E3 Simulated conversations: a second model plays the user, so new wording is tested before real people find it.

    python e3_simulate.py <scenarios.jsonl> [--minimum 0.8]

Needs SIMULATOR_MODEL as <connection name>/<deployment name>. Tools run for real: use test data and read-only tools.
"""

import argparse
import os
import sys
import time

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential

from e1_chat_history import SCHEMA, criteria, verdict


def data_source(dataset_id: str, agent: str, version: str, simulator: str) -> dict:
    return {
        "type": "azure_ai_user_conversation_simulation",
        "source": {"type": "file_id", "id": dataset_id},
        "target": {"type": "azure_ai_agent", "name": agent, "version": version},
        "model_configuration": {"model": simulator},
        "default_simulation_configuration": {"max_num_turns": 8, "desired_num_turns": 4, "conversation_repetitions": 1},
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file")
    parser.add_argument("--minimum", type=float, default=0.8)
    args = parser.parse_args(argv)
    project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential())
    openai = project.get_openai_client()
    dataset = project.datasets.upload_file(name="simulation-scenarios", version=str(int(time.time())),
                                           file_path=args.file)
    evaluation = openai.evals.create(
        name="Simulated conversations",
        data_source_config=SCHEMA,
        testing_criteria=criteria(os.environ["FOUNDRY_MODEL"], "model"))
    run = openai.evals.runs.create(
        eval_id=evaluation.id, name="simulation-run", extra_body={"evaluation_level": "conversation"},
        data_source=data_source(dataset.id, os.environ["FOUNDRY_AGENT_NAME"], os.environ["FOUNDRY_AGENT_VERSION"],
                                os.environ["SIMULATOR_MODEL"]))
    while run.status not in ("completed", "failed", "canceled", "cancelled"):
        time.sleep(10)
        run = openai.evals.runs.retrieve(run_id=run.id, eval_id=evaluation.id)
    if run.status != "completed":
        print(f"The simulation ended as {run.status}: {run.error}")
        return 1
    passed, lines = verdict(run.per_testing_criteria_results or [], args.minimum)
    print("\n".join(lines), f"\nreport={run.report_url}")
    return 0 if passed and not run.result_counts.errored else 1


if __name__ == "__main__":
    sys.exit(main())
