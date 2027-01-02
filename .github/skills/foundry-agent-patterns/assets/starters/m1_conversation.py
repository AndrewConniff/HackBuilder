"""M1 Conversation state: the service keeps the turns; your app keeps only the conversation ID.

    python m1_conversation.py [<conversation-id>]
"""

import os
import sys

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential


def main(conversation_id: str | None) -> None:
    project = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential())
    openai = project.get_openai_client()
    conversation_id = conversation_id or openai.conversations.create().id
    reference = {"type": "agent_reference", "name": os.environ["FOUNDRY_AGENT_NAME"],
                 "version": os.environ["FOUNDRY_AGENT_VERSION"]}
    print(f"conversation={conversation_id}  (store this ID with the signed-in user; empty line to stop)")
    while question := input("You: ").strip():
        response = openai.responses.create(conversation=conversation_id, input=question,
                                           extra_body={"agent_reference": reference})
        print(f"Agent: {response.output_text}\n[{response.id}]")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
