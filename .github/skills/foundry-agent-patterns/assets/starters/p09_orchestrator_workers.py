"""P09 Orchestrator-workers: the input decides how many work items exist; code caps and reconciles them."""

import asyncio
import sys

from pydantic import BaseModel

from common import ask_json, role

MAX_ITEMS, PARALLEL, SECONDS = 8, 3, 60


class WorkItem(BaseModel):
    id: str
    task: str


class WorkList(BaseModel):
    items: list[WorkItem]


async def run_workers(items: list[WorkItem], worker) -> tuple[dict[str, str], dict[str, str]]:
    """Every item ends as done or failed. Nothing disappears."""
    gate, done, failed = asyncio.Semaphore(PARALLEL), {}, {}

    async def one(item: WorkItem) -> None:
        async with gate:
            try:
                reply = await asyncio.wait_for(worker.run(f"Work item {item.id}: {item.task}"), SECONDS)
                done[item.id] = reply.text
            except Exception as error:  # noqa: BLE001 - one failed item must not stop the others
                failed[item.id] = type(error).__name__

    await asyncio.gather(*(one(item) for item in items))
    return done, failed


async def solve(request: str) -> str:
    planner = role("split", "Split the request into independent work items. One item per record or document. Return "
                   "JSON: {\"items\": [{\"id\": \"W1\", \"task\": \"...\"}]}. Do not solve the items.", output=WorkList)
    worker = role("worker", "Complete one work item. Return findings with evidence, or 'NOT FOUND'.")
    writer = role("combine", "Combine the findings into one answer. List failed or skipped items separately.")
    plan = list({item.id: item for item in (await ask_json(planner, request, WorkList)).items}.values())
    items, skipped = plan[:MAX_ITEMS], [item.id for item in plan[MAX_ITEMS:]]
    done, failed = await run_workers(items, worker)
    answer = (await writer.run(f"Findings: {done}\nFailed: {failed}\nSkipped over the limit: {skipped}")).text
    return f"{answer}\n\nitems={len(items)} done={len(done)} failed={len(failed)} skipped={len(skipped)}"


async def main(request: str) -> None:
    print(await solve(request))


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "Check REC-1042, REC-1043 and REC-1044 for duplicate charges."))
