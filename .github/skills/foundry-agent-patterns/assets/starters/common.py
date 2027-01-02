"""Shared setup for the pattern starters.

Set FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL (the deployment name), then run `az login`.

Roles come from code by default. Set AGENT_SOURCE=portal to use prompt agents that were built in the
Foundry portal under the same names: the portal then owns their model, instructions and tools.
"""

import json
import os
import re
import time

from agent_framework import Agent
from agent_framework.foundry import FoundryAgent, FoundryChatClient
from azure.identity import DefaultAzureCredential
from pydantic import ValidationError


def client() -> FoundryChatClient:
    # Foundry reserves the FOUNDRY_ prefix in hosted agents, so azure.yaml passes the second name.
    return FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=os.environ.get("FOUNDRY_MODEL") or os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
        credential=DefaultAzureCredential(),
    )


def role(name: str, instructions: str, *, description: str = "", tools=None, output=None, in_process: bool = False,
         handoff: bool = False):
    """One agent role. `output` is a Pydantic model when the next step needs JSON, not prose."""
    if os.environ.get("AGENT_SOURCE") == "portal" and not (in_process or handoff or tools):
        versions = json.loads(os.environ.get("AGENT_VERSIONS", "{}"))  # {"intake": "3"} pins tested versions
        settings = {"agent_version": versions[name]} if name in versions else {}
        return FoundryAgent(project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], agent_name=name,
                            credential=DefaultAzureCredential(), **settings)
    settings = {"default_options": {"response_format": output}} if output else {}
    if handoff:
        settings["require_per_service_call_history_persistence"] = True  # HandoffBuilder participants need this.
    return Agent(client=client(), name=name, description=description or name, instructions=instructions,
                 tools=tools or [], **settings)


def show(data) -> str:
    """Plain text from any workflow output: a string, an agent response, or a list of messages."""
    if isinstance(data, list):
        return "\n".join(f"{getattr(item, 'author_name', None) or 'agent'}: {item.text}" for item in data
                         if getattr(item, "text", ""))
    return getattr(data, "text", None) or str(data)


def parse(text: str, model):
    """Validate JSON from an agent, with or without a code fence around it."""
    match = re.search(r"\{.*\}", text, re.DOTALL)
    return model.model_validate_json(match.group(0) if match else text)


async def ask_json(agent, prompt: str, model):
    """Ask for JSON and validate it. One repair attempt, then fail where everyone can see it."""
    reply = await agent.run(prompt)
    try:
        return parse(reply.text, model)
    except ValidationError as error:
        reply = await agent.run(f"{prompt}\n\nYour last reply was rejected: {error}\nReturn only the JSON object.")
        return parse(reply.text, model)


class Budget:
    """A hard stop that code enforces. Instructions alone cannot guarantee that a loop ends."""

    def __init__(self, max_calls: int, max_seconds: float):
        self.max_calls, self.max_seconds = max_calls, max_seconds
        self.calls, self.started = 0, time.monotonic()

    def spend(self, calls: int = 1) -> None:
        self.calls += calls
        if self.calls > self.max_calls:
            raise RuntimeError(f"Stopped: the limit of {self.max_calls} agent calls was reached.")
        if time.monotonic() - self.started > self.max_seconds:
            raise RuntimeError(f"Stopped: the limit of {self.max_seconds} seconds was reached.")
