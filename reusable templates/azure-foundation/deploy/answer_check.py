"""Coach answer check: ask the agent each test question and compare with the expected result.

    python deploy\\answer_check.py --endpoint <project endpoint> --agent <name> [--challenge 2]

Coach material only: expected-results.json reveals the answers.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from foundry_setup import request, token

ROOT = Path(__file__).resolve().parents[1]


def normalize(text: str) -> str:
    text = re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)
    return " ".join(text.lower().replace("\u2019", "'").split())


def answer_text(response: dict) -> str:
    parts = [content.get("text", "") for item in response.get("output", []) if item.get("type") == "message"
             for content in item.get("content", []) if content.get("type") == "output_text"]
    return "\n".join(parts)


def contains(answer: str, value: str) -> bool:
    return re.search(rf"(?<![\w-]){re.escape(normalize(value))}(?![\w-])", answer) is not None


def grade(test: dict, answer: str) -> list[str]:
    """Return why an answer fails; an empty list means it passes."""
    text = normalize(answer)
    failures = [f"missing '{value}'" for value in test.get("expect", []) if not contains(text, value)]
    any_of = test.get("expectAny", [])
    if any_of and not any(normalize(value) in text for value in any_of):
        failures.append("should say the record was not found" if "not found" in any_of else f"needs one of {any_of}")
    failures += [f"should not mention '{value}'" for value in test.get("reject", []) if contains(text, value)]
    return failures


def check(endpoint: str, agent: str, tests: list[dict]) -> int:
    access = token()
    failed = 0
    for test in tests:
        body = {"agent_reference": {"type": "agent_reference", "name": agent}, "input": test["prompt"]}
        response = request("POST", f"{endpoint.rstrip('/')}/openai/v1/responses", access,
                           json.dumps(body).encode())
        answer = answer_text(response)
        problems = grade(test, answer)
        failed += bool(problems)
        print(f"{'FAIL' if problems else 'PASS'} {test['id']}: {test['prompt']}")
        if problems:
            print(f"     {'; '.join(problems)}\n     Answer: {answer[:300]}")
    print(f"{len(tests) - failed} of {len(tests)} passed.")
    return failed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--agent", default="hack-agent")
    parser.add_argument("--expected", type=Path, default=ROOT / "tests" / "coach" / "expected-results.json")
    parser.add_argument("--challenge", type=int, help="Only check one challenge.")
    parser.add_argument("--learner", action="store_true",
                        help="Check a learner environment, which holds only data up to each test's challenge.")
    args = parser.parse_args()
    try:
        tests = json.loads(args.expected.read_text(encoding="utf-8-sig"))
        if args.challenge is not None:
            tests = [test for test in tests if test.get("challenge") == args.challenge]
        if not tests:
            raise ValueError("No matching tests.")
        if not args.learner:
            # The coach environment holds every challenge's data, so counts include later records.
            tests = [{**test, "expect": test.get("expectAll", test.get("expect", []))} for test in tests]
        failed = check(args.endpoint, args.agent, tests)
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        print(f"Answer check stopped: {error}", file=sys.stderr)
        return 2
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
