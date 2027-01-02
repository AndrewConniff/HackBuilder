"""P06 Moderated group chat: a moderator picks who speaks; a turn limit in code always ends the talk."""

import asyncio
import sys

from agent_framework.orchestrations import GroupChatBuilder

from common import role, show

MAX_REPLIES = 6


def build():
    proposer = role("proposer", "Propose a decision for the case. Revise it when someone raises a valid objection.")
    challenger = role("challenger", "Find the strongest objection to the current proposal. If none is left, reply "
                      "'NO OPEN OBJECTION'. Never agree just to finish.")
    compliance = role("compliance", "Say whether the proposal breaks a stated rule. Quote the rule.")
    moderator = role("moderator", "You run a case review. Start with proposer, then challenger, then compliance. "
                     "Return to proposer only for an unanswered objection. Finish with the decision, the objections "
                     "that remain open and who owns the next step.", in_process=True)
    people = [proposer, challenger, compliance]
    return GroupChatBuilder(
        participants=people, orchestrator_agent=moderator, intermediate_output_from=people,
        termination_condition=lambda talk: sum(1 for item in talk if item.role == "assistant") >= MAX_REPLIES,
    ).build()


async def main(case: str) -> None:
    outputs = (await build().run(case)).get_outputs()
    print(show(outputs[-1]) if outputs else "No decision was reached within the turn limit. Give the case to a person.")


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "REC-1042: should we refund both charges before the bank confirms?"))
