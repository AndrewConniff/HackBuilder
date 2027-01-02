"""P02 Sequential pipeline: extract -> check in code -> write. A bad record stops before the writer runs."""

import asyncio
import sys

from agent_framework import (
    AgentExecutor, AgentExecutorRequest, AgentExecutorResponse, Message, WorkflowBuilder, WorkflowContext, executor,
)
from pydantic import BaseModel
from typing_extensions import Never

from common import parse, role


class CaseFacts(BaseModel):
    record_id: str
    issue: str
    amount: float | None = None
    evidence: list[str] = []


def problems(facts: CaseFacts) -> list[str]:
    """Rules that must never depend on a model."""
    found = []
    if not facts.record_id.strip():
        found.append("record_id is missing")
    if not facts.evidence:
        found.append("no evidence was quoted")
    if facts.amount is not None and facts.amount < 0:
        found.append("amount is negative")
    return found


@executor(id="check_facts")
async def check_facts(response: AgentExecutorResponse, ctx: WorkflowContext[AgentExecutorRequest, str]) -> None:
    facts = parse(response.agent_response.text, CaseFacts)
    issues = problems(facts)
    if issues:
        await ctx.yield_output(f"Stopped at the check stage: {'; '.join(issues)}. Send to a person.")
        return
    await ctx.send_message(AgentExecutorRequest(
        messages=[Message(role="user", contents=[facts.model_dump_json()])], should_respond=True))


@executor(id="finish")
async def finish(response: AgentExecutorResponse, ctx: WorkflowContext[Never, str]) -> None:
    await ctx.yield_output(response.agent_response.text)


def build():
    extract = AgentExecutor(role(
        "extract", "Read the case. Return JSON with record_id, issue, amount and evidence. evidence holds exact "
        "quotes from the case. Use an empty string or null when a value is absent. Never guess.",
        output=CaseFacts), id="extract")
    write = AgentExecutor(role(
        "write", "You receive checked facts as JSON. Write a four-line summary for the case owner: what happened, "
        "the evidence, the amount and the next step. Use only the facts given."), id="write")
    return (WorkflowBuilder(start_executor=extract, output_from=[check_facts, finish])
            .add_edge(extract, check_facts).add_edge(check_facts, write).add_edge(write, finish).build())


def start(case: str) -> AgentExecutorRequest:
    return AgentExecutorRequest(messages=[Message(role="user", contents=[case])], should_respond=True)


async def main(case: str) -> None:
    for output in (await build().run(start(case))).get_outputs():
        print(output)


if __name__ == "__main__":
    asyncio.run(main(" ".join(sys.argv[1:]) or "REC-1042: the customer was billed twice, 84.50 each time."))
