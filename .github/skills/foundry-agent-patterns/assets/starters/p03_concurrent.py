"""P03 Concurrent review: independent specialists look at one case, then one merge step keeps disagreement visible."""

import asyncio
import sys

from agent_framework.orchestrations import ConcurrentBuilder

from common import role

REVIEWERS = {
    "policy": "Check the case against policy only. Quote the rule you rely on. Say 'no finding' when none applies.",
    "finance": "Check amounts, dates and duplicates only. Show each calculation. Do not judge policy.",
    "customer": "Check impact on the customer only. List what was promised and what was delivered.",
}


def merge_prompt(sections: dict[str, str]) -> str:
    missing = [name for name in REVIEWERS if not sections.get(name, "").strip()]
    body = "\n\n".join(f"## {name}\n{text}" for name, text in sections.items())
    return (f"Merge these independent reviews. List agreements, then disagreements with both views, then one "
            f"recommendation. Missing reviews: {', '.join(missing) or 'none'}. Name any missing review in the answer."
            f"\n\n{body}")


def build():
    merger = role("merge", "You merge reviews. You never hide a disagreement and never add new facts.")

    async def merge(results) -> str:
        sections = {}
        for result in results:
            messages = getattr(result.agent_response, "messages", [])
            sections[result.executor_id] = messages[-1].text if messages else ""
        return (await merger.run(merge_prompt(sections))).text

    reviewers = [role(name, text) for name, text in REVIEWERS.items()]
    return ConcurrentBuilder(participants=reviewers).with_aggregator(merge).build()


async def main(case: str) -> None:
    for output in (await build().run(case)).get_outputs():
        print(output)


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "REC-1042: billed twice, 84.50 each. Refund promised in 5 days, now day 12."))
