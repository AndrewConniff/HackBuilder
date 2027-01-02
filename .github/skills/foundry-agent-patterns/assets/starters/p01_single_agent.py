"""P01 Single-agent tool loop: one prompt agent, one file search tool, versioned in Foundry."""

import os
import sys

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import FileSearchTool, PromptAgentDefinition
from azure.identity import DefaultAzureCredential

INSTRUCTIONS = open(os.path.join(os.path.dirname(__file__), "..", "agent-instructions", "grounded-assistant.md"),
                    encoding="utf-8").read()


def main(question: str) -> None:
    project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential())
    tools = [FileSearchTool(vector_store_ids=[os.environ["VECTOR_STORE_ID"]])] if os.environ.get("VECTOR_STORE_ID") else []
    agent = project.agents.create_version(
        agent_name=os.environ.get("FOUNDRY_AGENT_NAME", "hack-agent"),
        definition=PromptAgentDefinition(model=os.environ["FOUNDRY_MODEL"], instructions=INSTRUCTIONS, tools=tools),
    )
    openai = project.get_openai_client()
    conversation = openai.conversations.create()
    response = openai.responses.create(
        conversation=conversation.id,
        input=question,
        # Name the version. A call without one always gets the newest version, tested or not.
        extra_body={"agent_reference": {"type": "agent_reference", "name": agent.name, "version": agent.version}},
    )
    print(response.output_text)
    print(f"agent={agent.name} version={agent.version} conversation={conversation.id} response={response.id}")


if __name__ == "__main__":
    main(" ".join(sys.argv[1:]) or "What can you help me with?")
