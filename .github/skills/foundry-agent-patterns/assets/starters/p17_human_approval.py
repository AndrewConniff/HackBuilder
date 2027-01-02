"""P17 Human-in-the-loop: reading is free, changing something needs a person, and code sets the limit."""

import asyncio
import sys
from typing import Annotated

from agent_framework import Message, tool

from common import role

HOST_AS = "agent"  # host.py serves this as one agent, not as a workflow.

HARD_LIMIT, MAX_ROUNDS = 500.0, 4
DONE: dict[str, str] = {}  # Use the scenario's Storage account for this in a deployed solution.


@tool(approval_mode="never_require")
def look_up(record_id: Annotated[str, "Record ID"]) -> str:
    """Read one record. Changes nothing."""
    return f"{record_id}: charged twice, 84.50 each, not refunded."


@tool(approval_mode="always_require")
def refund(record_id: Annotated[str, "Record ID"], amount: Annotated[float, "Amount to refund"]) -> str:
    """Refund an amount. Runs only after a person approves."""
    if not 0 < amount <= HARD_LIMIT:
        return f"Refused by policy: the amount must be above 0 and at most {HARD_LIMIT:.2f}."
    if record_id in DONE:
        return f"Already done: {DONE[record_id]}"
    DONE[record_id] = f"receipt R-{len(DONE) + 1:04d} for {amount:.2f}"
    return DONE[record_id]


def build():
    return role("case_agent", "Look up the record first. Propose a refund only when the record supports it. After a "
                "rejection, explain what the person can do next and do not ask again.", tools=[look_up, refund])


def describe(call) -> str:
    return f"{call.name} {call.arguments}"


async def run(question: str, decide) -> str:
    agent = build()
    session = agent.create_session()
    result = await agent.run(question, session=session)
    for _ in range(MAX_ROUNDS):
        requests = [item for item in result.user_input_requests if item.function_call is not None]
        if not requests:
            return result.text
        answers = [item.to_function_approval_response(decide(describe(item.function_call))) for item in requests]
        result = await agent.run(Message(role="user", contents=answers), session=session)
    return "Stopped: too many approval rounds. Give the case to a person."


async def main(question: str) -> None:
    print(await run(question, lambda text: input(f"Approve {text}? (yes/no): ").strip().lower() == "yes"))
    print(f"receipts={DONE}")


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Refund the duplicate charge on REC-1042."))
