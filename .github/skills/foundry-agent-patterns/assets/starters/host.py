"""Serve one pattern starter as a Foundry hosted agent (Responses protocol).

Set PATTERN to the starter file name, for example p02_sequential. Follow references/foundation/B3-hosted-agent.md.
"""

import importlib
import os

from agent_framework import WorkflowBuilder, WorkflowContext, executor
from agent_framework.foundry import (
    CheckpointStoreProvider, ResponsesHostServer, ResponsesRequest, ResponsesWorkflowHostServer, WorkflowTurn,
)
from typing_extensions import Never


def workflow_from(solve):
    """Wrap a plain async function in a one-step workflow, so every pattern is hosted the same way."""

    @executor(id="solve")
    async def run(text: str, ctx: WorkflowContext[Never, str]) -> None:
        await ctx.yield_output(await solve(text))

    return WorkflowBuilder(start_executor=run, output_from=[run]).build()


def parse_input_for(module):
    start = getattr(module, "start", str)

    def parse_input(request: ResponsesRequest) -> WorkflowTurn:
        replies = ("function_call_output", "mcp_approval_response")
        if any(item.get("type") in replies for item in request.get_input_items()):
            return WorkflowTurn(responses=request.get_workflow_responses())  # A person answered a pause.
        return WorkflowTurn(input=start(request.get_input_text()))

    return parse_input


def server(name: str):
    module = importlib.import_module(name)
    if getattr(module, "HOST_AS", "workflow") == "agent":
        return ResponsesHostServer(agent=lambda request: module.build())

    def fresh(request: ResponsesRequest):  # The host needs a new workflow for every request.
        return workflow_from(module.solve) if hasattr(module, "solve") else module.build()

    types = [f"{item.__module__}:{item.__qualname__}" for item in getattr(module, "CHECKPOINT_TYPES", [])]
    return ResponsesWorkflowHostServer(
        workflow=fresh, parse_input=parse_input_for(module),
        checkpoint_store_provider=CheckpointStoreProvider(allowed_checkpoint_types=types))


if __name__ == "__main__":
    server(os.environ["PATTERN"]).run()
