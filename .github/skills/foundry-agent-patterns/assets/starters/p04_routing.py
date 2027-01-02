"""P04 Routing: classify once, then code picks the route. Low confidence always goes to a person."""

import asyncio
import sys
from dataclasses import dataclass

from agent_framework import Case, Default, WorkflowBuilder, WorkflowContext, executor
from pydantic import BaseModel
from typing_extensions import Never

from common import ask_json, role

MIN_CONFIDENCE = 0.7
ROUTES = {
    "billing": "You handle billing questions. Explain the charge and the next step.",
    "delivery": "You handle delivery questions. Give the status and the next step.",
}


class Decision(BaseModel):
    route: str
    confidence: float
    reason: str


@dataclass
class Routed:
    request: str
    route: str
    reason: str


CHECKPOINT_TYPES = [Routed]


def choose(decision: Decision) -> str:
    """Code owns the decision: unknown routes and weak matches never reach a specialist."""
    return decision.route if decision.route in ROUTES and decision.confidence >= MIN_CONFIDENCE else "person"


@executor(id="classify")
async def classify(request: str, ctx: WorkflowContext[Routed]) -> None:
    agent = role("router", f"Choose one route: {', '.join(ROUTES)} or other. Return JSON with route, confidence "
                 "(0 to 1) and reason. Do not answer the request.", output=Decision)
    decision = await ask_json(agent, request, Decision)
    await ctx.send_message(Routed(request, choose(decision), decision.reason))


def specialist(name: str):
    agent = role(name, ROUTES[name])

    @executor(id=name)
    async def run(item: Routed, ctx: WorkflowContext[Never, str]) -> None:
        await ctx.yield_output(f"[{name}] {(await agent.run(item.request)).text}")

    return run


@executor(id="person")
async def person(item: Routed, ctx: WorkflowContext[Never, str]) -> None:
    await ctx.yield_output(f"[person] Sent to the service desk. Reason: {item.reason}")


def build():
    targets = {name: specialist(name) for name in ROUTES}
    cases = [Case(condition=lambda item, name=name: item.route == name, target=target)
             for name, target in targets.items()]
    return (WorkflowBuilder(start_executor=classify, output_from=[*targets.values(), person])
            .add_switch_case_edge_group(classify, [*cases, Default(target=person)]).build())


async def main(request: str) -> None:
    for output in (await build().run(request)).get_outputs():
        print(output)


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Why was I charged twice for REC-1042?"))
