"""Put the right pictures and the short story text into a scenario's web app.

    python apply_images.py <scenario folder> "A hotel chain loses time with room repairs"
    python apply_images.py <scenario folder> --request <request.json>

Writes only to src/FbcHackApp.Web/wwwroot/images/scenario. Safe to run again.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import find  # noqa: E402

WEB = Path("src") / "FbcHackApp.Web"
FOLDER = WEB / "wwwroot" / "images" / "scenario"
SIZES = {"hero": "hero", "story": "card", "signin": "card", "agent": "card"}
LICENCE = "LICENSE-fluentui-emoji.txt"


def picture(key: str, size: str) -> tuple[Path, str]:
    """The file for a key. An approved photo comes first, and the generic set replaces anything missing."""
    index = json.loads((ROOT / "assets" / "images.json").read_text(encoding="utf-8"))
    for name in (key, index["default"]):
        item = index["images"].get(name, {})
        for path in ((item.get("photo") or {}).get(size), item.get(size)):
            if path and (ROOT / path).is_file():
                return ROOT / path, name
    raise FileNotFoundError("The generic pictures are missing from the library.")


def story_lines(sheet: dict) -> list[str]:
    """Title and text for the story section. Learners can read this, so it holds no answers."""
    business, story = sheet["business"], sheet["story"]
    place = business["businessType"] or business["team"] or business["sector"] or business["industry"]
    return [f"{place}: {story['name'].lower()}" if place else story["name"], story["question"],
            f"What good looks like: {story['measure']}.", story["decision"]]


def apply(scenario: Path, text: str = "", industry: str | None = None, pattern: str | None = None,
          sheet: dict | None = None) -> dict:
    """Fill the slots from a saved build sheet when one is given or saved; otherwise look the brief up."""
    if not (scenario / WEB).is_dir():
        raise ValueError(f"No web app in {scenario}. Agent-only hacks have no pictures.")
    saved = scenario / "build-sheet.json"
    if sheet is None and not (text or industry or pattern) and saved.is_file():
        sheet = json.loads(saved.read_text(encoding="utf-8"))
    sheet = sheet or find.build_sheet(text, industry, pattern)
    target = scenario / FOLDER
    target.mkdir(parents=True, exist_ok=True)
    used = {}
    for slot, size in SIZES.items():
        source, name = picture(sheet["pictures"][slot], size)
        shutil.copyfile(source, target / f"{slot}.webp")
        used[slot] = name
    (target / "story.txt").write_text("\n".join(story_lines(sheet)) + "\n", encoding="utf-8")
    shutil.copyfile(ROOT / "assets" / LICENCE, target / LICENCE)
    return {"pictures": used, "businessPattern": sheet["story"]["id"], "askTheUser": sheet["askTheUser"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("scenario", type=Path)
    parser.add_argument("text", nargs="?", default="")
    parser.add_argument("--request", type=Path)
    parser.add_argument("--industry")
    parser.add_argument("--pattern")
    args = parser.parse_args(argv)
    try:
        request = json.loads(args.request.read_text(encoding="utf-8-sig")) if args.request else {}
        text = " ".join(filter(None, [args.text, str(request.get("prompt") or "")]))
        result = apply(args.scenario, text, args.industry or request.get("industry") or None, args.pattern)
    except (OSError, ValueError) as error:
        print(f"Pictures were not set: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
