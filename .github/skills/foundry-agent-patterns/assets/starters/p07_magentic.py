"""P07 Magentic: a manager plans open-ended work. A person approves the plan before anything runs."""

import asyncio
import sys

from agent_framework.orchestrations import MagenticBuilder, MagenticPlanReviewRequest

from common import role, show

MAX_REVIEWS = 3


def build():
    researcher = role("researcher", "Find evidence in the supplied material. Give the source for every claim.",
                      description="Finds and quotes evidence.")
    analyst = role("analyst", "Compare evidence and calculate. Show your working. State what is uncertain.",
                   description="Compares evidence and calculates.")
    manager = role("manager", "Coordinate the team. Stop as soon as the question is answered with evidence.",
                   description="Plans and tracks the work.", in_process=True)
    people = [researcher, analyst]
    return MagenticBuilder(participants=people, manager_agent=manager, enable_plan_review=True,
                           intermediate_output_from=people, max_round_count=8, max_stall_count=2,
                           max_reset_count=1).build()


async def main(task: str) -> None:
    workflow, answers = build(), None
    for _ in range(MAX_REVIEWS + 1):
        stream = workflow.run(stream=True, responses=answers) if answers else workflow.run(task, stream=True)
        request = None
        async for event in stream:
            if event.type == "request_info" and event.request_type is MagenticPlanReviewRequest:
                request = event
        outputs = (await stream.get_final_response()).get_outputs()
        if outputs:
            print(show(outputs[-1]))
            return
        if request is None:
            break
        print(f"Plan to review:\n{request.data.plan.text}")
        reply = input("Press Enter to approve, or type a change: ").strip()
        answers = {request.request_id: request.data.revise(reply) if reply else request.data.approve()}
    print("Stopped without an answer inside the limits. Give the task to a person.")


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Find out why late deliveries rose last month and what to change first."))
