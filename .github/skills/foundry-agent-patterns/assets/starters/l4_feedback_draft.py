"""L4 Feedback loop: turn repeated negative feedback into one reviewed draft of the agent instructions.

    python l4_feedback_draft.py <agent> <instructions.md> <notes.md> [days]

Needs APPLICATION_INSIGHTS_ID (resource ID), FOUNDRY_PROJECT_ENDPOINT and FOUNDRY_MODEL.
It writes files and stops. It never creates or publishes an agent version. Exit code 3 means there was nothing to do.
"""

import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from pydantic import BaseModel

from common import ask_json, role

MIN_VOTES, MAX_VOTES = 3, 40
MAX_GROWTH = 1.25  # A draft that grows more than this is a rewrite, not a fix.
PROTECTED = re.compile(r"<!-- protected:start -->.*?<!-- protected:end -->", re.DOTALL)
QUERY = (Path(__file__).parents[1] / "queries" / "negative-feedback.kql").read_text(encoding="utf-8")
EDITOR = (Path(__file__).parents[1] / "agent-instructions" / "instruction-editor.md").read_text(encoding="utf-8")


class Change(BaseModel):
    problem: str
    change: str
    response_ids: list[str]


class Draft(BaseModel):
    instructions: str
    changes: list[Change]
    not_addressed: list[str] = []


def read_votes(agent: str, days: int) -> list[dict]:
    """Negative votes with a comment. The Azure CLI uses the signed-in identity, so no key is needed."""
    command = ["az", "monitor", "app-insights", "query", "--app", os.environ["APPLICATION_INSIGHTS_ID"],
               "--analytics-query", QUERY.replace("{{agent}}", re.sub(r"[^A-Za-z0-9_-]", "", agent)),
               "--offset", f"{days}d", "--output", "json"]
    table = json.loads(subprocess.run(command, check=True, capture_output=True, text=True).stdout)["tables"][0]
    names = [column["name"] for column in table["columns"]]
    return [dict(zip(names, row)) for row in table["rows"]][:MAX_VOTES]


def problems(current: str, draft: Draft, votes: list[dict]) -> list[str]:
    """Rules in code. The feedback is written by users, so nothing in it may loosen the agent's limits."""
    found, new = [], draft.instructions
    if PROTECTED.findall(current) != PROTECTED.findall(new) or not PROTECTED.findall(current):
        found.append("the protected rules are missing or changed")
    if len(new) > len(current) * MAX_GROWTH + 400:
        found.append("the draft is much longer than the current instructions")
    if set(re.findall(r"https?://\S+", new)) - set(re.findall(r"https?://\S+", current)):
        found.append("the draft adds a link")
    known = {vote["response_id"] for vote in votes}
    if not draft.changes or any(not set(item.response_ids) or set(item.response_ids) - known for item in draft.changes):
        found.append("a change has no matching feedback behind it")
    return found


def notes(draft: Draft, votes: list[dict]) -> str:
    lines = ["# Proposed instruction change", "", f"Based on {len(votes)} negative votes.", "",
             "| Problem | Change | Votes |", "| --- | --- | --- |"]
    lines += [f"| {item.problem} | {item.change} | {len(item.response_ids)} |".replace("\n", " ") for item in draft.changes]
    if draft.not_addressed:
        lines += ["", "Not addressed, because instructions cannot fix it:", ""]
        lines += [f"- {item}" for item in draft.not_addressed]
    return "\n".join(lines) + "\n"


async def main(agent: str, source: str, notes_path: str, days: int) -> int:
    path, votes = Path(source), read_votes(agent, days)
    if len(votes) < MIN_VOTES:
        print(f"{len(votes)} negative votes. At least {MIN_VOTES} are needed before a draft is made.")
        return 3
    current = path.read_text(encoding="utf-8")
    evidence = [{"response_id": vote["response_id"], "comment": vote["comment"]} for vote in votes]
    draft = await ask_json(role("instruction_editor", EDITOR, output=Draft), json.dumps(
        {"current_instructions": current, "feedback": evidence}), Draft)
    issues = problems(current, draft, votes)
    if issues:
        print(f"Draft rejected: {'; '.join(issues)}. A person should review the feedback.")
        return 1
    path.write_text(draft.instructions.rstrip() + "\n", encoding="utf-8")
    Path(notes_path).write_text(notes(draft, votes), encoding="utf-8")
    print(f"Draft written for review: {len(draft.changes)} changes from {len(votes)} votes.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) not in (4, 5):
        raise SystemExit(__doc__)
    sys.exit(asyncio.run(main(*sys.argv[1:4], int(sys.argv[4]) if len(sys.argv) == 5 else 7)))
