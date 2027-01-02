"""P10 Planner-executor: the plan is data. A person approves it, then code runs only the steps it allows."""

import asyncio
import sys
from dataclasses import dataclass

from agent_framework import Executor, WorkflowBuilder, WorkflowContext, handler, response_handler
from pydantic import BaseModel
from typing_extensions import Never

from common import ask_json, role

MAX_STEPS = 5
ALLOWED = {"look_up", "compare", "draft"}  # No step here can change a real system.


class Step(BaseModel):
    action: str
    detail: str


class Plan(BaseModel):
    goal: str
    steps: list[Step]


@dataclass
class PlanReview:
    plan_json: str


CHECKPOINT_TYPES = [PlanReview]


def problems(plan: Plan) -> list[str]:
    found = [f"'{step.action}' is not an allowed action" for step in plan.steps if step.action not in ALLOWED]
    if not plan.steps or len(plan.steps) > MAX_STEPS:
        found.append(f"a plan needs 1 to {MAX_STEPS} steps")
    return found


class PlanThenRun(Executor):
    def __init__(self) -> None:
        super().__init__(id="plan_then_run")

    @handler
    async def make_plan(self, request: str, ctx: WorkflowContext[Never, str]) -> None:
        planner = role("planner", f"Plan the work. Use only these actions: {', '.join(sorted(ALLOWED))}. At most "
                       f"{MAX_STEPS} steps. Return JSON with goal and steps (action, detail). Do not run anything.",
                       output=Plan)
        plan = await ask_json(planner, request, Plan)
        issues = problems(plan)
        if issues:
            await ctx.yield_output(f"Plan rejected by the rules: {'; '.join(issues)}")
            return
        await ctx.request_info(request_data=PlanReview(plan.model_dump_json()), response_type=bool)

    @response_handler
    async def after_review(self, original_request: PlanReview, response: bool,
                           ctx: WorkflowContext[Never, str]) -> None:
        if not response:
            await ctx.yield_output("Plan rejected by the reviewer. Nothing ran.")
            return
        plan, notes = Plan.model_validate_json(original_request.plan_json), []  # Runs exactly what was approved.
        worker = role("step_worker", "Complete this one step. Use the earlier notes. Do not start other steps.")
        for number, step in enumerate(plan.steps, 1):
            reply = await worker.run(f"Goal: {plan.goal}\nNotes: {notes}\nStep {number}: {step.action}: {step.detail}")
            notes.append(f"Step {number} ({step.action}): {reply.text}")
        await ctx.yield_output("\n\n".join(notes))


def build():
    worker = PlanThenRun()
    return WorkflowBuilder(start_executor=worker, output_from=[worker]).build()


async def main(request: str) -> None:
    workflow, responses = build(), None
    async for event in workflow.run(request, stream=True):
        if event.type == "request_info":
            print(event.data.plan_json)
            responses = {event.request_id: input("Approve this plan? (yes/no): ").strip().lower() == "yes"}
        elif event.type == "output":
            print(event.data)
    if responses:
        async for event in workflow.run(stream=True, responses=responses):
            if event.type == "output":
                print(event.data)


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Prepare the review of REC-1042 for tomorrow."))
