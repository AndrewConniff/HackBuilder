"""Start each coach fast-track page from its learner challenge page; learner pages are never changed.

  python scripts\\coach_fast_track.py <project>

Replaces only missing pages and pages still copied from the learner page. Fill every <PLACEHOLDER>,
then run scripts\\skillable_delivery.py build.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import skillable_delivery as delivery

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / ".github" / "skills" / "skillable-lod-authoring" / "assets" / "coach-page.template.md"


def first(pattern: str, text: str, default: str) -> str:
    match = re.search(pattern, text, re.MULTILINE)
    return match[1].strip() if match else default


def items(section: str, pattern: str) -> list[str]:
    return [match[1].strip() for match in re.finditer(pattern, section, re.MULTILINE)]


def draft(name: str, learner: str) -> str:
    """The coach template, pre-filled with everything the learner page already states."""
    bodies = delivery.section_bodies(learner)
    page = TEMPLATE.read_text(encoding="utf-8")
    title = first(r"^# .*?— *(.+?)[ \t]*$", learner, "<CHALLENGE_TITLE>")
    for token, value in {
        "<CHALLENGE_TITLE>": title,
        "<ZERO_BASED_NUMBER>": str(int(name[:2])),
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project")
    args = parser.parse_args()
    packages = ROOT / "generated-scenarios" / args.project / "packages"
    created = kept = 0
    for name in delivery.EXPECTED_CHALLENGE_FILES:
        learner_pages = list((packages / "hack" / "Instructions").glob(f"*/{name}"))
        if len(learner_pages) != 1:
            print(f"Stopped: expected one learner page {name} under {packages / 'hack'}.", file=sys.stderr)
            return 1
        learner = learner_pages[0].read_text(encoding="utf-8-sig")
        target = packages / "coach-guide" / "Instructions" / learner_pages[0].parent.name / name
        if target.is_file() and target.read_text(encoding="utf-8-sig") != learner:
            kept += 1
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(draft(name, learner), encoding="utf-8")
        created += 1
        print(f"  drafted {target.relative_to(packages)}")
    print(f"Coach fast track: {created} drafted, {kept} authored pages kept.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
