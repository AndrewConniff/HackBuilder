"""P18 Adaptive hybrid: a rule in code picks the smallest pattern that fits each request, under one budget."""

import asyncio
import sys

from pydantic import BaseModel

import p12_evaluator_optimizer as review
from common import Budget, ask_json, role


class Shape(BaseModel):
    changes_something: bool
    needs_written_output: bool
    summary: str


def choose(shape: Shape) -> str:
    """Code picks the path, so the same kind of request always gets the same controls."""
    if shape.changes_something:
        return "approval"
    return "write_and_review" if shape.needs_written_output else "single_agent"


async def handle(request: str, budget: Budget) -> tuple[str, str]:
    budget.spend()
    sorter = role("sorter", "Describe the request. Return JSON with changes_something, needs_written_output and "
                  "summary. Do not answer it.", output=Shape)
    path = choose(await ask_json(sorter, request, Shape))
    if path == "approval":
        return path, "This request changes a record. Continue in the approval flow (P17)."
    if path == "write_and_review":
        budget.spend(2 * (review.MAX_REVISIONS + 1))
        draft, verdict, _ = await review.improve(request, role("writer", "Write from the facts only."), role(
            "reviewer", "Score against the rubric. Return JSON with passed, failed_rules and feedback.",
            output=review.Verdict))
        accepted = verdict.passed and not verdict.failed_rules
        return path, draft if accepted else f"Needs a person: {verdict.feedback}"
    budget.spend()
    return path, (await role("assistant", "Answer briefly. Say when you do not know.").run(request)).text


async def solve(request: str) -> str:
    path, answer = await handle(request, Budget(max_calls=8, max_seconds=180))
    return f"path={path}\n{answer}"


async def main(request: str) -> None:
    print(await solve(request))


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Write the customer update for REC-1042: refund approved 3 Dec."))
