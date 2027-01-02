"""M2 User memory: one memory store, one memory tool, one scope per signed-in user (preview).

    python m2_user_memory.py setup                          create the store and an agent version that uses it
    python m2_user_memory.py ask <user-id> "<message>"      talk as that user, in a new conversation
    python m2_user_memory.py forget <user-id>               delete everything stored for that user
"""

import os
import sys
from datetime import timedelta
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    MemorySearchPreviewTool, MemoryStoreDefaultDefinition, MemoryStoreDefaultOptions, PromptAgentDefinition,
)
from azure.identity import DefaultAzureCredential

STORE = os.environ.get("MEMORY_STORE_NAME", "hack-memory")
AGENT = os.environ.get("FOUNDRY_AGENT_NAME", "hack-memory-agent")
INSTRUCTIONS = (Path(__file__).parents[1] / "agent-instructions" / "memory-assistant.md").read_text(encoding="utf-8")


def setup(project) -> None:
    if STORE not in [store.name for store in project.beta.memory_stores.list()]:
        project.beta.memory_stores.create(name=STORE, description="Preferences for the hack agent",
                                          definition=MemoryStoreDefaultDefinition(
            chat_model=os.environ["FOUNDRY_MODEL"], embedding_model=os.environ["EMBEDDING_MODEL"],
            options=MemoryStoreDefaultOptions(
                user_profile_enabled=True, chat_summary_enabled=True, procedural_memory_enabled=False,
                default_ttl_seconds=timedelta(days=30),
                user_profile_details="Keep role, preferred format and open work items. Never keep credentials, "
                                     "payment data, health data, age or exact location.")))
    agent = project.agents.create_version(agent_name=AGENT, definition=PromptAgentDefinition(
        model=os.environ["FOUNDRY_MODEL"], instructions=INSTRUCTIONS,
        tools=[MemorySearchPreviewTool(memory_store_name=STORE, scope="{{$userId}}",
                                       update_delay=int(os.environ.get("MEMORY_DELAY_SECONDS", "5")))]))
    print(f"store={STORE} agent={agent.name}:{agent.version}")


def ask(project, user_id: str, message: str) -> None:
    response = project.get_openai_client().responses.create(
        input=message, extra_headers={"x-memory-user-id": user_id},  # Set by your server after sign-in, never by the browser.
        extra_body={"agent_reference": {"type": "agent_reference", "name": AGENT,
                                        "version": os.environ["FOUNDRY_AGENT_VERSION"]}})
    print(response.output_text)


def main(arguments: list[str]) -> None:
    project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential())
    if arguments[:1] == ["setup"]:
        setup(project)
    elif arguments[:1] == ["ask"] and len(arguments) == 3:
        ask(project, arguments[1], arguments[2])
    elif arguments[:1] == ["forget"] and len(arguments) == 2:
        project.beta.memory_stores.delete_scope(name=STORE, scope=arguments[1])
        print(f"deleted memories for {arguments[1]}")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
