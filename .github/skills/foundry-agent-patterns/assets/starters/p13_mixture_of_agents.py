"""P13 Mixture of Agents: several different answers, then one answer built from them with the differences kept."""

import asyncio
import sys

from common import Budget, role

ANGLES = {
    "evidence_first": "Answer from the evidence only. Mark anything unproven.",
    "risk_first": "Answer by asking what could go wrong with the obvious choice.",
    "customer_first": "Answer from the customer's point of view.",
}
MIN_ANSWERS = 2


async def mix(question: str, proposers: dict, combiner, budget: Budget) -> str:
    budget.spend(len(proposers) + 1)
    replies = await asyncio.gather(*(agent.run(question) for agent in proposers.values()), return_exceptions=True)
    answers = {name: reply.text for name, reply in zip(proposers, replies) if not isinstance(reply, BaseException)}
    if len(answers) < MIN_ANSWERS:
        return "Not enough independent answers to combine. Give the question to a person."
    body = "\n\n".join(f"### Answer {name}\n{text}" for name, text in answers.items())
    return (await combiner.run(f"Question: {question}\n\n{body}")).text


async def solve(question: str) -> str:
    proposers = {name: role(name, text) for name, text in ANGLES.items()}
    combiner = role("combiner", "Build one answer from the numbered answers. Judge the reasons, not how many agree. "
                    "List any point where they conflict and say which evidence would settle it.")
    return await mix(question, proposers, combiner, Budget(max_calls=6, max_seconds=180))


async def main(question: str) -> None:
    print(await solve(question))


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Should we offer automatic refunds under 50?"))
