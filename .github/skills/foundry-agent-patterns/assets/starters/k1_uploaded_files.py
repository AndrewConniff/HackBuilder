"""K1 Uploaded files: put a folder in a vector store and give it to one agent as file search.

    python k1_uploaded_files.py <folder> "<test question>"

CSV and Excel are not supported by file search. Convert them to JSON or Markdown first.
"""

import os
import sys
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import FileSearchTool, PromptAgentDefinition
from azure.identity import DefaultAzureCredential

ALLOWED = {".md", ".txt", ".pdf", ".docx", ".pptx", ".json", ".html"}
INSTRUCTIONS = (Path(__file__).parents[1] / "agent-instructions" / "grounded-assistant.md").read_text(encoding="utf-8")


def choose(folder: Path) -> tuple[list[Path], list[str]]:
    files = sorted(path for path in folder.rglob("*") if path.is_file())
    return [path for path in files if path.suffix.lower() in ALLOWED], [
        path.name for path in files if path.suffix.lower() not in ALLOWED]


def main(folder: str, question: str) -> None:
    files, skipped = choose(Path(folder))
    if not files:
        raise SystemExit(f"No supported files in {folder}. Supported: {', '.join(sorted(ALLOWED))}")
    project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential())
    openai = project.get_openai_client()
    store = openai.vector_stores.create(name=os.environ.get("VECTOR_STORE_NAME", "hack-knowledge"))
    for path in files:
        with path.open("rb") as handle:
            result = openai.vector_stores.files.upload_and_poll(vector_store_id=store.id, file=handle)
        if result.status != "completed":
            raise SystemExit(f"{path.name} was not indexed: {result.status}. Fix it before you test the agent.")
    agent = project.agents.create_version(
        agent_name=os.environ.get("FOUNDRY_AGENT_NAME", "hack-agent"),
        definition=PromptAgentDefinition(model=os.environ["FOUNDRY_MODEL"], instructions=INSTRUCTIONS,
                                         tools=[FileSearchTool(vector_store_ids=[store.id])]))
    response = openai.responses.create(input=question, extra_body={"agent_reference": {
        "type": "agent_reference", "name": agent.name, "version": agent.version}})
    print(response.output_text)
    print(f"vector_store={store.id} files={len(files)} skipped={skipped} agent={agent.name}:{agent.version}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
