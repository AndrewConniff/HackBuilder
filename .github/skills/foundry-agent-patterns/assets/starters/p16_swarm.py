"""P16 Swarm: peers pass work among themselves with no manager. Every limit is explicit.

with_autonomous_mode is experimental in Agent Framework. Use P05 or P08 unless peer control is the point of the hack.
"""

import asyncio
import sys

from agent_framework.orchestrations import HandoffBuilder

from common import role, show

TURNS_EACH, MAX_MESSAGES, SECONDS = 2, 14, 180


def finished(talk) -> bool:
    return len(talk) >= MAX_MESSAGES or (len(talk) > 0 and "WORK COMPLETE" in (talk[-1].text or ""))


def build():
    rule = (" Do your part, then hand to the peer who should act next. Never hand straight back without adding "
            "something new. Write WORK COMPLETE when the goal is met.")
    peers = [role("sourcing", "You find options." + rule, description="Finds options.", handoff=True),
             role("pricing", "You compare cost." + rule, description="Compares cost.", handoff=True),
             role("quality", "You check risks." + rule, description="Checks risks.", handoff=True)]
    # No add_handoff calls: by default every peer can hand to every other peer.
    return (HandoffBuilder(name="peer_swarm", participants=peers, termination_condition=finished)
            .with_start_agent(peers[0])
            .with_autonomous_mode(agents=peers, turn_limits={peer.name: TURNS_EACH for peer in peers}).build())


async def run(goal: str) -> None:
    async for event in build().run(goal, stream=True):
        if event.type == "output":
            print(show(event.data), end="", flush=True)
        elif event.type == "request_info":
            print("The peers stopped without finishing. Give the goal to a person.")


async def main(goal: str) -> None:
    try:
        await asyncio.wait_for(run(goal), SECONDS)
    except asyncio.TimeoutError:
        print("Stopped: the time limit was reached. Give the goal to a person.")


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Choose a replacement supplier for item SKU-204."))
