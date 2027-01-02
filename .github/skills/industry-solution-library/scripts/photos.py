"""Find a photo for the web app by words, or put one in place. Reads the index only, never the pictures.

    python photos.py find "dentist"                          # the three best photos, with what they show
    python photos.py use dental-chair hero <scenario folder>  # put it in a slot: hero, story, signin or agent
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOTS = {"hero": "hero", "story": "card", "signin": "card", "agent": "card"}
WEB = Path("src/FbcHackApp.Web")
SKIP = set("a an and at by for from in is it of on or our show shows the their to we with need needs want wants photo image "
           "picture".split())


@lru_cache(maxsize=1)
def load() -> dict:
    return json.loads((ROOT / "data" / "photos.json").read_text(encoding="utf-8"))


def choose(business: dict, pattern: str) -> dict[str, str]:
    """Four different photos for one scenario: business first, then sector, industry and the generic set."""
    index, used = load(), []

    def first(options: list[str | None]) -> str:
        key = next(item for item in [*options, *index["defaultOthers"], index["default"]] if item and item not in used)
        used.append(key)
        return key

    named = business.get("businessType") or business.get("team")
    of_type = index["forBusinessType"].get(named) if named else None
    # A nearest match (a farm, a restaurant) keeps its own photo and skips the industry it only resembles.
    of_sector = None if business.get("nearest") else index["forSector"].get(business.get("sector"))
    of_industry = None if business.get("nearest") else index["forIndustry"].get(business.get("industry"))
    hero = first([of_type, of_sector, of_industry, index["default"]])
    signin = first([of_industry, index["default"]])
    agent = first([of_sector])
    return {"hero": hero, "story": first(index["forBusinessPattern"].get(pattern, [])), "signin": signin, "agent": agent}


def for_sheet(business: dict, pattern: str) -> dict:
    """The picture part of a build sheet: a key for each slot, and what each picture shows."""
    chosen = choose(business, pattern)
    return {"pictures": {slot: f"photo-{key}" for slot, key in chosen.items()},
            "picturesShow": {slot: load()["photos"][key]["shows"] for slot, key in chosen.items()}}


def search(text: str, limit: int = 3) -> list[dict]:
    """Known business names count most, then the photo's own words."""
    import find

    index = load()
    wanted = {find.stem(word) for word in find.words(text) if len(word) > 1 and word not in SKIP}
    named = {hit["name"] for hit in find.names_in(text)}
    scores = {}
    for key, item in index["photos"].items():
        uses = {*item["businessTypes"], *item["sectors"]}
        known = {find.stem(word) for word in [*item["keywords"], *find.words(" ".join(uses)), *key.split("-")]}
        seen = {find.stem(word) for word in find.words(item["shows"])}
        complete = bool(wanted) and wanted <= known
        scores[key] = (3 * bool(named & uses) + bool(named & set(item["industries"])) + 4 * len(wanted & known)
                       + len(wanted & seen) + 5 * complete)
    best = sorted((key for key in scores if scores[key]), key=lambda key: -scores[key])[:limit] or [index["default"]]
    return [{"id": key, **{name: index["photos"][key][name] for name in ("shows", "people", "businessTypes", "hero", "card")}} for key in best]


def use(key: str, slot: str, scenario: Path) -> Path:
    if key not in load()["photos"]:
        key = key.removeprefix("photo-")
    if key not in load()["photos"]:
        raise ValueError(f"Unknown photo: {key}. Look in references/photo-index.md.")
    if not (scenario / WEB).is_dir():
        raise ValueError(f"No web app in {scenario}.")
    target = scenario / WEB / "wwwroot/images/scenario" / f"{slot}.webp"
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "assets/images" / load()["photos"][key][SLOTS[slot]], target)
    shutil.copyfile(ROOT / "assets/AI-GENERATED.txt", target.parent / "AI-GENERATED.txt")
    return target


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    finder = commands.add_parser("find")
    finder.add_argument("text")
    finder.add_argument("--limit", type=int, default=3)
    user = commands.add_parser("use")
    user.add_argument("photo")
    user.add_argument("slot", choices=SLOTS)
    user.add_argument("scenario", type=Path)
    args = parser.parse_args(argv)
    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        if args.command == "find":
            print(json.dumps(search(args.text, args.limit), indent=1, ensure_ascii=False))
        else:
            print(f"Written: {use(args.photo, args.slot, args.scenario)}")
    except (OSError, ValueError) as error:
        print(f"Nothing changed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
