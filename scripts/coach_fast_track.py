"""Start each coach fast-track page from its learner challenge page; learner pages are never changed.

  python scripts\\coach_fast_track.py <project>

Replaces only missing pages and pages still copied from the learner page. Fill every <PLACEHOLDER>,
then run scripts\\skillable_delivery.py build.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import hack_spec
import seed_data
import skillable_delivery as delivery

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / ".github" / "skills" / "skillable-lod-authoring" / "assets" / "coach-page.template.md"


def first(pattern: str, text: str, default: str) -> str:
    match = re.search(pattern, text, re.MULTILINE)
    return match[1].strip() if match else default


def items(section: str, pattern: str) -> list[str]:
    return [match[1].strip() for match in re.finditer(pattern, section, re.MULTILINE)]


def sample_prompts(results: list[dict], number: int) -> str:
    """Coach-only prompts with the answers computed from the seed data."""
    lines = []
    for result in results:
        if result.get("challenge") != number:
            continue
        expected = ", ".join(result.get("expect", [])) or (
            "says the record was not found" if result.get("expectAny") else "see the Done when checklist")
        if result.get("expectAll"):
            expected += f" ({', '.join(result['expectAll'])} in the coach environment, which has all data)"
        lines += [result["prompt"], f"  -> Expected: {expected}"]
    return "\n".join(lines)


def load_step(number: int) -> str:
    return (f"1. Load the challenge {number} data: `.\\data\\challenge-{number:02d}\\Upload-Data.ps1 "
            "-ResourceGroup <your resource group>` (the coach environment already has it).")


def draft(name: str, learner: str, spec: dict | None = None, results: list[dict] | None = None,
          later: set[int] = frozenset()) -> str:
    """The coach template, pre-filled with everything the learner page already states."""
    bodies = delivery.section_bodies(learner)
    page = TEMPLATE.read_text(encoding="utf-8")
    number = int(name[:2])
    if number in later:
        page = page.replace("## Fast track\n\n", f"## Fast track\n\n{load_step(number)}\n")
    prompts = sample_prompts(results or [], number)
    if prompts:
        page = page.replace("<PROMPT_THAT_SHOWS_THE_CHALLENGE_WORKS>\n<PROMPT_THAT_SHOULD_BE_REFUSED_OR_ESCALATED>",
                            prompts)
        page = page.replace("## Agent instructions",
                            "Check every prompt at once: `python deploy\\answer_check.py --endpoint <endpoint> "
                            f"--challenge {number}`.\n\n## Agent instructions")
    instructions = (spec or {}).get("agent", {}).get("instructions")
    if instructions and number > 0:
        page = page.replace("<COMPLETE_AGENT_INSTRUCTIONS_FOR_THIS_STAGE>", instructions)
    title = first(r"^# .*?— *(.+?)[ \t]*$", learner, "<CHALLENGE_TITLE>")
    for token, value in {
        "<CHALLENGE_TITLE>": title,
        "<ZERO_BASED_NUMBER>": str(number),
        "<MODULE_TITLE>": first(r'^ +module: *"?(.*?)"?[ \t]*$', learner, "<MODULE_TITLE>"),
        "<MINUTES>": first(r'^ +duration: *"?(\d+) minutes', learner, "<MINUTES>"),
    }.items():
        page = page.replace(token, value)
    build = items(bodies.get("High-level lab steps", ""), r"^\d+\. +(.+)$")
    if build:
        page = page.replace("1. <THING_TO_BUILD_OR_DO>", "\n".join(f"1. {item}" for item in build))
    checks = items(bodies.get("Done when", ""), r"^- \[[ xX]\] +(.+)$")
    if checks:
        page = page.replace("- [ ] <WHAT_MUST_BE_COMPLETE_AND_HOW_TO_CHECK_IT>",
                            "\n".join(f"- [ ] {item}" for item in checks))
    steps = items(bodies.get("Choose your path", ""), r"^### +Step \d+ +— +(.+)$")
    if steps:
        page = page.replace("1. <EXACT_CLICKS_AND_VALUES_FOR_THE_FIRST_STEP>", "\n".join(
            f"1. {step}: <EXACT_CLICKS_AND_VALUES_{number}>" for number, step in enumerate(steps, 1)))
    answer = first(r"<summary>Hint 3[^<]*</summary>\s*((?:.|\n)*?)</details>", learner, "")
    if answer:
        page += f"\nIf still blocked: {answer}\n"
    return page


def draft_pages(scenario: Path) -> tuple[int, int]:
    """Draft missing coach pages for a scenario; authored pages are kept. Returns (drafted, kept)."""
    packages = scenario / "packages"
    spec = hack_spec.load(scenario) if (scenario / hack_spec.SPEC_FILE).is_file() else None
    expected = scenario / seed_data.EXPECTED_FILE
    results = json.loads(expected.read_text(encoding="utf-8")) if expected.is_file() else []
    later = {number for number, _ in hack_spec.challenge_folders(scenario)}
    created = kept = 0
    for name in delivery.EXPECTED_CHALLENGE_FILES:
        learner_pages = list((packages / "hack" / "Instructions").glob(f"*/{name}"))
        if len(learner_pages) != 1:
            raise ValueError(f"Expected one learner page {name} under {packages / 'hack'}.")
        learner = learner_pages[0].read_text(encoding="utf-8-sig")
        target = packages / "coach-guide" / "Instructions" / learner_pages[0].parent.name / name
        if target.is_file() and target.read_text(encoding="utf-8-sig") != learner:
            kept += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(draft(name, learner, spec, results, later), encoding="utf-8")
        created += 1
        print(f"  drafted {target.relative_to(packages)}")
    return created, kept


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project")
    args = parser.parse_args()
    try:
        created, kept = draft_pages(ROOT / "generated-scenarios" / args.project)
    except ValueError as error:
        print(f"Stopped: {error}", file=sys.stderr)
        return 1
    print(f"Coach fast track: {created} drafted, {kept} authored pages kept.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
