"""P12 Evaluator-optimizer: one agent writes, another scores against a rubric, and code limits the revisions."""

import asyncio
import sys

from pydantic import BaseModel

from common import ask_json, role

MAX_REVISIONS = 2
RUBRIC = """1. Every claim is supported by the supplied facts.
2. The next step names an owner and a date.
3. It is under 120 words and has no unexplained terms."""


class Verdict(BaseModel):
    passed: bool
    failed_rules: list[int]
    feedback: str


async def improve(facts: str, writer, reviewer) -> tuple[str, Verdict, int]:
    draft = (await writer.run(f"Facts:\n{facts}")).text
    for revision in range(MAX_REVISIONS + 1):
        verdict = await ask_json(reviewer, f"Facts:\n{facts}\n\nRubric:\n{RUBRIC}\n\nDraft:\n{draft}", Verdict)
        accepted = verdict.passed and not verdict.failed_rules  # A pass that lists failures is not a pass.
        if accepted or revision == MAX_REVISIONS:
            return draft, verdict, revision
        draft = (await writer.run(f"Facts:\n{facts}\n\nDraft:\n{draft}\n\nFix only this:\n{verdict.feedback}")).text
    raise AssertionError("unreachable")


async def solve(facts: str) -> str:
    writer = role("writer", "Write a customer update from the facts. Use only those facts.")
    reviewer = role("reviewer", "Score the draft against the rubric. Return JSON with passed, failed_rules and "
                    "feedback. Do not rewrite the draft. Fail any claim the facts do not support.", output=Verdict)
    draft, verdict, revisions = await improve(facts, writer, reviewer)
    status = "accepted" if verdict.passed and not verdict.failed_rules else f"needs a person: {verdict.feedback}"
    return f"{draft}\n\nstatus={status} revisions={revisions}"


async def main(facts: str) -> None:
    print(await solve(facts))


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "REC-1042 was charged twice. Refund approved 3 Dec. Dana Silva owns it."))
