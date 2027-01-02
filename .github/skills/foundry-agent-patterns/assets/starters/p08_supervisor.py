"""P08 Supervisor: one agent answers the person and calls specialists as tools. Control always returns to it."""

import asyncio
import sys

from common import role

HOST_AS = "agent"  # host.py serves this as one agent, not as a workflow.


def build():
    orders = role("orders", "Answer questions about order records only. Return the record ID and the facts found.")
    policy = role("policy", "Answer questions about policy only. Quote the rule and its title.")
    tools = [
        orders.as_tool(name="ask_orders", description="Facts about one order record. Needs a record ID.",
                       arg_name="question", arg_description="One question with the record ID"),
        policy.as_tool(name="ask_policy", description="Rules on refunds, returns and limits. Knows no order data.",
                       arg_name="question", arg_description="One policy question"),
    ]
    return role("supervisor", "You own the answer. Call ask_orders for facts and ask_policy for rules. Send each one "
                "only what it needs. If a specialist finds nothing, say so. Name the specialist behind each fact.",
                tools=tools)


async def main(question: str) -> None:
    print((await build().run(question)).text)


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Can REC-1042 be refunded today?"))
