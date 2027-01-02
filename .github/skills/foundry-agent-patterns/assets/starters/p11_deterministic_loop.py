"""P11 Deterministic loop: code checks the result and decides whether to try again."""

import asyncio
import re
import sys

from pydantic import BaseModel, ValidationError

from common import parse, role

MAX_TRIES = 4


class Record(BaseModel):
    record_id: str
    date: str
    amount: float
    lines: list[float]


def failures(record: Record) -> list[str]:
    """Each check returns the exact correction the agent needs."""
    found = []
    if not re.fullmatch(r"REC-\d{4}", record.record_id):
        found.append("record_id must look like REC-1234")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", record.date):
        found.append("date must be YYYY-MM-DD")
    if abs(sum(record.lines) - record.amount) > 0.005:
        found.append(f"lines add up to {sum(record.lines):.2f} but amount is {record.amount:.2f}")
    return found


async def extract(source: str, agent) -> tuple[Record | None, list[str], int]:
    feedback: list[str] = []
    for attempt in range(1, MAX_TRIES + 1):
        correction = f"\n\nFix these problems: {'; '.join(feedback)}" if feedback else ""
        try:
            record = parse((await agent.run(f"{source}{correction}")).text, Record)
            feedback = failures(record)
        except ValidationError as error:
            feedback = [str(error)]
            continue
        if not feedback:
            return record, [], attempt
    return None, feedback, MAX_TRIES


async def solve(source: str) -> str:
    agent = role("extractor", "Return JSON with record_id, date, amount and lines. Copy values from the source. "
                 "Never change a number to make a check pass.", output=Record)
    record, problems, attempts = await extract(source, agent)
    return record.model_dump_json() if record else f"Needs a person after {attempts} tries: {'; '.join(problems)}"


async def main(source: str) -> None:
    print(await solve(source))


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "REC-1042, 3 Dec 2026. Lines 40.00 and 44.50. Total 84.50."))
