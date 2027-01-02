"""K2 Azure AI Search index: attach an existing index to one agent. Build the index first with the portal steps in K2.

    python k2_search_index.py "<test question>"

Needs SEARCH_CONNECTION_NAME (a project connection) and SEARCH_INDEX_NAME.
"""

import os
import sys
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AISearchIndexResource, AzureAISearchTool, AzureAISearchToolResource, PromptAgentDefinition,
)
from azure.identity import DefaultAzureCredential

INSTRUCTIONS = (Path(__file__).parents[1] / "agent-instructions" / "grounded-assistant.md").read_text(encoding="utf-8")


def main(question: str) -> None:
    project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential())
    index = AISearchIndexResource(
        project_connection_id=project.connections.get(os.environ["SEARCH_CONNECTION_NAME"]).id,
        index_name=os.environ["SEARCH_INDEX_NAME"], top_k=5)  # The default query is vector, keyword and semantic ranking.
    agent = project.agents.create_version(
        agent_name=os.environ.get("FOUNDRY_AGENT_NAME", "hack-agent"),
        definition=PromptAgentDefinition(model=os.environ["FOUNDRY_MODEL"], instructions=INSTRUCTIONS, tools=[
            AzureAISearchTool(azure_ai_search=AzureAISearchToolResource(indexes=[index]))]))
    response = project.get_openai_client().responses.create(
        input=question, tool_choice="required",
        extra_body={"agent_reference": {"type": "agent_reference", "name": agent.name, "version": agent.version}})
    print(response.output_text)
    for item in response.output:
        for content in getattr(item, "content", None) or []:
            for note in getattr(content, "annotations", None) or []:
                if note.type == "url_citation":
                    print(f"source: {note.url}")
    print(f"agent={agent.name}:{agent.version}")


if __name__ == "__main__":
    main(sys.argv[1])
