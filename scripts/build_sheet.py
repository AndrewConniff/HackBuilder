"""Run the fast lookup once for a scenario and save it as build-sheet.json.

    python scripts\build_sheet.py <slug>                       look up (skipped when the sheet is current)
    python scripts\build_sheet.py <slug> --force [--industry X] [--pattern BP05]
    python scripts\build_sheet.py <slug> show [--short]
    python scripts\build_sheet.py <slug> answer <n> "<the user's answer>"
    python scripts\build_sheet.py <slug> link <https-url> --about "<point no library page covers>"

Every agent reads the saved sheet. Nobody repeats the lookup; the sheet is replaced only with --force or when the
brief itself changed. Reads the local industry-solution-library only: no internet and no Azure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / ".github" / "skills" / "industry-solution-library"
SHEET = "build-sheet.json"
SCHEMA = 1


def lookup():
    """The library lookup module, loaded only when a lookup is actually needed."""
    if str(LIBRARY / "scripts") not in sys.path:
        sys.path.insert(0, str(LIBRARY / "scripts"))
    import find
    return find


def scenario_folder(slug: str) -> Path:
    path = ROOT / "generated-scenarios" / slug
    if not path.is_dir():
        raise ValueError(f"No scenario folder {path}.")
    return path


def read_request(scenario: Path) -> dict:
    for candidate in (scenario / "request.json", scenario / "input" / "request.json",
                      scenario / "input" / "scenario_request.json"):
        if candidate.is_file():
            return json.loads(candidate.read_text(encoding="utf-8-sig"))
    return {}


def brief_text(scenario: Path, request: dict) -> str:
    """The prompt when there is one; otherwise the Markdown the user supplied."""
    if str(request.get("prompt") or "").strip():
        return str(request["prompt"])
    folder = scenario / "input"
    return " ".join(path.read_text(encoding="utf-8-sig", errors="replace")
                    for path in sorted(folder.rglob("*.md"))) if folder.is_dir() else ""


def digest(text: str, industry: str, pattern: str, base: str) -> str:
    return hashlib.sha256(json.dumps([text, industry, pattern, base]).encode("utf-8")).hexdigest()


def load(scenario: Path) -> dict | None:
    path = scenario / SHEET
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def ensure(scenario: Path, *, force: bool = False, industry: str | None = None, pattern: str | None = None,
           brief: str | None = None, base: str | None = None) -> dict:
    """The saved sheet, created on the first call. A changed brief, industry or pattern refreshes it."""
    request = read_request(scenario)
    text = brief if brief is not None else brief_text(scenario, request)
    chosen = industry if industry is not None else (request.get("industry") or "")
    saved = load(scenario)
    base = base or (saved or {}).get("lookup", {}).get("base") or "app"
    wanted = digest(text, chosen, pattern or "", base)
    if saved and not force and saved.get("lookup", {}).get("digest") == wanted:
        return saved
    sheet = lookup().build_sheet(text, chosen or None, pattern, base)
    if not sheet["business"]["skillableIndustry"] and not any("Skillable" in note for note in sheet["askTheUser"]):
        sheet["askTheUser"].append(
            "No Skillable industry is chosen yet. Ask the user which of the eight Skillable industries to use, then set "
            "\"industry\" in hack-spec.json. The lab package and its drafts need it; never map one silently.")
    kept = saved or {}
    sheet["lookup"] = {"schemaVersion": SCHEMA, "digest": wanted, "industry": chosen, "pattern": pattern or "", "base": base,
                       "createdUtc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    sheet["answers"] = kept.get("answers", {}) if kept.get("lookup", {}).get("digest") == wanted else {}
    sheet["learnLinks"] = kept.get("learnLinks", [])
    (scenario / SHEET).write_text(json.dumps(sheet, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return sheet


def open_questions(sheet: dict) -> list[str]:
    answers = sheet.get("answers", {})
    return [f"{index}. {note}" for index, note in enumerate(sheet["askTheUser"], 1) if str(index) not in answers]


def save(scenario: Path, sheet: dict) -> None:
    (scenario / SHEET).write_text(json.dumps(sheet, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("slug")
    parser.add_argument("action", nargs="?", default="lookup", choices=("lookup", "show", "answer", "link"))
    parser.add_argument("value", nargs="*")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--industry")
    parser.add_argument("--pattern")
    parser.add_argument("--base", choices=("app", "agents"))
    parser.add_argument("--short", action="store_true")
    parser.add_argument("--about", default="")
    args = parser.parse_args(argv)
    try:
        scenario = scenario_folder(args.slug)
        if args.action in ("lookup", "show"):
            existed = load(scenario) is not None
            sheet = ensure(scenario, force=args.force, industry=args.industry, pattern=args.pattern, base=args.base)
            if args.action == "show":
                print(lookup().short(sheet) if args.short else json.dumps(sheet, indent=1, ensure_ascii=False))
            else:
                print(f"{'Refreshed' if existed and args.force else 'Already looked up' if existed else 'Saved'} "
                      f"{SHEET}: {lookup().short(sheet).splitlines()[0]}")
            questions = open_questions(sheet)
            if questions and args.action == "lookup":
                print("Ask the user:\n  " + "\n  ".join(questions))
            return 0
        sheet = load(scenario)
        if sheet is None:
            raise ValueError(f"No {SHEET} yet; run build_sheet.py {args.slug} first.")
        if args.action == "answer":
            if len(args.value) != 2 or not args.value[0].isdigit() or not 1 <= int(args.value[0]) <= len(sheet["askTheUser"]):
                raise ValueError("Use: answer <question number> \"<the user's answer>\".")
            sheet["answers"][args.value[0]] = args.value[1]
        else:
            if len(args.value) != 1 or not re.match(r"https://", args.value[0]) or not args.about.strip():
                raise ValueError("Use: link <https url> --about \"<the point no library page covers>\".")
            sheet["learnLinks"].append({"url": args.value[0], "about": args.about.strip(),
                                        "savedUtc": datetime.now(timezone.utc).isoformat(timespec="seconds")})
        save(scenario, sheet)
        print(f"Saved to {SHEET}.")
    except (OSError, ValueError, KeyError) as error:
        print(f"build_sheet: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
