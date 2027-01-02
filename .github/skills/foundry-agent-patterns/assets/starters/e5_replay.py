"""E5 Release gate: replay saved chat histories against one exact agent version and check the answers in code.

    python e5_replay.py <replays.jsonl> <agent> <number> [<active-number>] [--save conversations.jsonl]

Each line holds {"id", "turns": [...], "expect": [...], "forbid": [...]}. Every user turn is sent again in a new
conversation. `expect` and `forbid` are checked in the last answer. With an active number, the candidate must pass at
least every case the active version passes. --save writes the new conversations for model-graded scoring with E1.
"""

import json
import os
import sys
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential


def check(case: dict, answer: str) -> list[str]:
    text = answer.casefold()
    found = [f"missing '{item}'" for item in case.get("expect", []) if item.casefold() not in text]
    return found + [f"contains '{item}'" for item in case.get("forbid", []) if item.casefold() in text]


def replay(openai, case: dict, agent: str, number: str) -> tuple[list[str], list[dict]]:
    conversation, messages, answer = openai.conversations.create(), [], ""
    for turn in case["turns"]:
        response = openai.responses.create(conversation=conversation.id, input=turn, extra_body={
            "agent_reference": {"type": "agent_reference", "name": agent, "version": number}})
        answer = response.output_text
        messages += [{"role": "user", "content": turn}, {"role": "assistant", "content": answer}]
    return check(case, answer), messages


def run(openai, cases: list[dict], agent: str, number: str) -> tuple[dict[str, list[str]], list[dict]]:
    results, saved = {}, []
    for case in cases:
        try:
            results[case["id"]], messages = replay(openai, case, agent, number)
            saved.append({"messages": messages})
        except Exception as error:  # noqa: BLE001 - a failed call is a failed case, and the rest must still run
            results[case["id"]] = [f"call failed: {type(error).__name__}"]
    return results, saved


def decide(candidate: dict[str, list[str]], active: dict[str, list[str]] | None) -> tuple[bool, list[str]]:
    """Without an active version every case must pass. With one, nothing that works today may break."""
    if not candidate:
        return False, ["no cases were replayed"]
    failed = [name for name, issues in candidate.items() if issues]
    if active is None:
        return not failed, [f"{name}: {'; '.join(candidate[name])}" for name in failed]
    broken = [name for name in failed if not active.get(name)]
    return not broken, [f"{name} worked before: {'; '.join(candidate[name])}" for name in broken]


def main(arguments: list[str]) -> int:
    save = None
    if "--save" in arguments:
        place = arguments.index("--save")
        save, arguments = Path(arguments[place + 1]), arguments[:place] + arguments[place + 2:]
    if len(arguments) not in (3, 4):
        raise SystemExit(__doc__)
    source, agent, number = arguments[:3]
    cases = [json.loads(line) for line in Path(source).read_text(encoding="utf-8").splitlines() if line.strip()]
    openai = AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
                             credential=DefaultAzureCredential()).get_openai_client()
    candidate, saved = run(openai, cases, agent, number)
    active = run(openai, cases, agent, arguments[3])[0] if len(arguments) == 4 else None
    passed, reasons = decide(candidate, active)
    if save:
        save.write_text("".join(json.dumps(item, ensure_ascii=False) + "\n" for item in saved), encoding="utf-8")
    print(f"{'PASS' if passed else 'FAIL'} {agent}:{number} "
          f"{sum(not issues for issues in candidate.values())}/{len(candidate)} cases")
    print("\n".join(f"  {reason}" for reason in reasons))
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
