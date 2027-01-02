"""P05 Handoff: the active agent passes ownership of the conversation to another agent.

Handoff needs in-process agents that run local tools, so AGENT_SOURCE=portal does not apply here.
"""

import asyncio

from agent_framework.orchestrations import HandoffAgentUserRequest, HandoffBuilder

from common import role

MAX_USER_TURNS = 8
SUMMARY = " Before you hand off, state the record ID, what is known and what is still open in two lines."


def build():
    triage = role("triage", "You are the first contact. Find out what the person needs, then hand off. Do not solve "
                  "the case yourself." + SUMMARY, description="Starts every case.", handoff=True)
    billing = role("billing", "You own billing cases until they are solved. Hand delivery issues to delivery." + SUMMARY,
                   description="Owns charges and refunds.", handoff=True)
    delivery = role("delivery", "You own delivery cases until they are solved. Hand charges to billing." + SUMMARY,
                    description="Owns shipping and returns.", handoff=True)
    return (HandoffBuilder(
                name="case_handoff", participants=[triage, billing, delivery],
                termination_condition=lambda talk: len(talk) > 0 and "CASE CLOSED" in (talk[-1].text or ""))
            .with_start_agent(triage)
            .add_handoff(triage, [billing, delivery])
            .add_handoff(billing, [delivery, triage])
            .add_handoff(delivery, [billing, triage])
            .build())


async def main() -> None:
    workflow = build()
    events = [event async for event in workflow.run(input("You: "), stream=True)]
    for _ in range(MAX_USER_TURNS):
        waiting = [event for event in events
                   if event.type == "request_info" and isinstance(event.data, HandoffAgentUserRequest)]
        if not waiting:
            return
        for event in waiting:
            for message in event.data.agent_response.messages[-1:]:
                print(f"{message.author_name}: {message.text}")
        answer = input("You: ")
        responses = {event.request_id: HandoffAgentUserRequest.create_response(answer) for event in waiting}
        events = [event async for event in workflow.run(responses=responses, stream=True)]
    print("Stopped: the turn limit was reached. Give the case to a person.")


if __name__ == "__main__":
    asyncio.run(main())
