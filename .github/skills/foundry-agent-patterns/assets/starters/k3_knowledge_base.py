"""K3 Knowledge base: connect an Azure AI Search knowledge base to one agent over MCP.

    python k3_knowledge_base.py "<test question>"

Needs PROJECT_RESOURCE_ID, SEARCH_ENDPOINT and KNOWLEDGE_BASE_NAME. Create the knowledge source and knowledge base
first with the portal steps in K3. The connection uses the project's managed identity, so no key is stored.
"""

import json
import os
import sys
import urllib.request
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import MCPTool, PromptAgentDefinition
from azure.identity import DefaultAzureCredential

SEARCH_API, CONNECTION_API = "2026-11-01-preview", "2026-11-01"
CONNECTION = "knowledge-base-connection"
INSTRUCTIONS = (Path(__file__).parents[1] / "agent-instructions" / "grounded-assistant.md").read_text(encoding="utf-8")


def connection_body(target: str) -> dict:
    return {"name": CONNECTION, "type": "Microsoft.MachineLearningServices/workspaces/connections", "properties": {
        "authType": "ProjectManagedIdentity", "category": "RemoteTool", "target": target, "isSharedToAll": True,
        "audience": "https://search.azure.com/", "metadata": {"ApiType": "Azure"}}}


def create_connection(credential, target: str) -> None:
    url = (f"https://management.azure.com{os.environ['PROJECT_RESOURCE_ID']}/connections/{CONNECTION}"
           f"?api-version={CONNECTION_API}")
    token = credential.get_token("https://management.azure.com/.default").token
    request = urllib.request.Request(url, method="PUT", data=json.dumps(connection_body(target)).encode(), headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60):  # Raises on any 4xx or 5xx answer.
        pass


def main(question: str) -> None:
    credential = DefaultAzureCredential()
    target = (f"{os.environ['SEARCH_ENDPOINT'].rstrip('/')}/knowledgebases/{os.environ['KNOWLEDGE_BASE_NAME']}"
              f"/mcp?api-version={SEARCH_API}")
    create_connection(credential, target)
    project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=credential)
    agent = project.agents.create_version(
        agent_name=os.environ.get("FOUNDRY_AGENT_NAME", "hack-agent"),
        definition=PromptAgentDefinition(model=os.environ["FOUNDRY_MODEL"], instructions=INSTRUCTIONS, tools=[MCPTool(
            server_label="knowledge-base", server_url=target, require_approval="never",
            allowed_tools=["knowledge_base_retrieve"], project_connection_id=CONNECTION)]))
    response = project.get_openai_client().responses.create(input=question, extra_body={"agent_reference": {
        "type": "agent_reference", "name": agent.name, "version": agent.version}})
    print(response.output_text)
    print(f"agent={agent.name}:{agent.version}")


if __name__ == "__main__":
    main(sys.argv[1])
