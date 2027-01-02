"""Turn a brief into one build sheet: industry, story, design patterns, deployment plan and pictures.

    python find.py "A hotel chain loses time with room repairs"
    python find.py "Help technicians find the fault" --industry "Energy & Resources"
    python find.py --request <request.json>
    python find.py "bakery" --short

Reads data/library.json only. No internet, no Azure. Without an industry it uses the generic business set.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
import unicodedata
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import photos  # noqa: E402

STOP = set("a an and or the of for to in on at by with from is are it its this that we our they their them he she his her "
           "who what when where which how can could should would want wants need needs help helps build make makes agent agents "
           "ai answer answers question questions find finding use uses using one two three before after every new more people person someone team teams company business "
           "customer customers employee employees staff time day days data".split())


@lru_cache(maxsize=4)
def load(root: Path = ROOT) -> dict:
    return json.loads((root / "data" / "library.json").read_text(encoding="utf-8"))


def words(text: str) -> list[str]:
    plain = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.findall(r"[a-z0-9&]+", plain)


def stem(word: str) -> str:
    for ending, keep in (("ies", "y"), ("sses", "ss"), ("ing", ""), ("ed", ""), ("s", "")):
        if word.endswith(ending) and len(word) - len(ending) >= 3 and not word.endswith("ss"):
            return word[: -len(ending)] + keep
    return word


def singular(word: str) -> str:
    """Names match in singular and plural only, so that "staff" never finds "staffing agency"."""
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    return word[:-1] if word.endswith("s") and not word.endswith("ss") and len(word) > 3 else word


@lru_cache(maxsize=1)
def term_table() -> dict:
    """Every known name by its words, for lookups in one step."""
    table: dict[tuple[str, ...], list] = {}
    for text, hits in load()["terms"].items():
        table.setdefault(tuple(singular(word) for word in text.split()), []).extend(hits)
    return table


def names_in(text: str) -> list[dict]:
    """Industries, sectors and business types named in the text, longest name first."""
    found, tokens, used = [], [singular(word) for word in words(text)], set()
    for size in range(min(7, len(tokens)), 0, -1):
        for start in range(len(tokens) - size + 1):
            span = range(start, start + size)
            hits = term_table().get(tuple(tokens[start:start + size]), [])
            hits = [hit for hit in hits if hit[0] != "pattern"]
            if hits and not used & set(span):
                used |= set(span)
                found += [{"kind": kind, "name": name, "size": size, "start": start} for kind, name in hits]
    return found


def choose_business(text: str, industry: str | None) -> tuple[dict, list[str]]:
    """The most specific business named. An industry that was given always wins over a word in the text."""
    lib, notes = load(), []
    given = next((name for name in lib["industries"] if industry and words(name) == words(industry)), None)
    given_hits = [] if given or not industry else names_in(industry)
    if industry and not given and not given_hits:
        notes.append(f"The industry \"{industry}\" is not in the library.")

    def place(hit: dict) -> tuple[str | None, str | None]:
        if hit["kind"] == "industry":
            return hit["name"], None
        sector = hit["name"] if hit["kind"] == "vertical" else lib["businessTypes"][hit["name"]]["vertical"]
        return (lib["verticals"][sector]["industry"], sector) if sector else (None, None)

    hits = given_hits + names_in(text)
    limit = given or next((place(hit)[0] for hit in given_hits), None)
    inside = [hit for hit in hits if not limit or place(hit)[0] in (limit, None)]
    if len(inside) < len(hits):
        other = sorted({hit["name"] for hit in hits if hit not in inside})
        notes.append(f"The text also names {', '.join(other)}, which is outside {limit}. Check this with the user.")
    rank = {"type": 0, "vertical": 1, "industry": 2}
    specific = [hit for hit in inside if place(hit)[0]]
    teams = [hit for hit in inside if not place(hit)[0] and hit["name"] != lib["default"]]
    best = min(specific, key=lambda hit: (rank[hit["kind"]], -hit["size"], hit["start"]), default=None)
    result = {"industry": limit, "sector": None, "businessType": None, "team": teams[0]["name"] if teams else None,
              "nearest": False, "isDefault": False}
    if best:
        result["industry"], result["sector"] = place(best)
        if best["kind"] == "type":
            result["businessType"] = best["name"]
            result["nearest"] = lib["businessTypes"][best["name"]]["nearest"]
        also = sorted({hit["name"] for hit in specific if hit["kind"] == best["kind"]} - {best["name"]})
        if also:
            notes.append(f"Also possible: {', '.join(also[:4])}.")
    if not result["industry"]:
        result["isDefault"] = True
        notes.append("No industry was named, so the generic business set is used.")
    if result["nearest"]:
        notes.append(f"{result['businessType']} has no exact entry in the industry list. {result['sector']} is only the "
                     "nearest match. Ask the user to confirm it.")
    return result, notes


def candidates(business: dict) -> list[str]:
    lib = load()
    named = business["businessType"] or business["team"]
    if named:
        return lib["businessTypes"][named]["patterns"]
    if business["sector"]:
        return lib["verticals"][business["sector"]]["patterns"]
    if business["industry"]:
        return list(dict.fromkeys(item for sector in lib["industries"][business["industry"]]["verticals"]
                                  for item in lib["verticals"][sector]["patterns"]))
    return lib["businessTypes"][lib["default"]]["patterns"]


def rank_patterns(text: str, likely: list[str]) -> list[str]:
    """Business patterns in order: words that match the brief first, then what fits this kind of business."""
    wanted = {stem(word) for word in words(text) if word not in STOP and len(word) > 2}
    # The kind of business says where the problem is, not what it is.
    wanted -= {stem(word) for hit in names_in(text) for word in words(hit["name"])}
    scores = {}
    for key, item in load()["patterns"].items():
        strong = {stem(word) for word in [*words(item["name"]), *item["keywords"]]} & wanted
        weak = {stem(word) for word in words(" ".join([item["question"], item["idea"], item["decision"],
                                                       *item["data"]]))} & wanted
        bonus = (4 - min(likely.index(key), 3)) * 0.5 if key in likely else 0
        scores[key] = 4 * len(strong) + len(weak - strong) + bonus
    return sorted(scores, key=lambda key: -scores[key])


def deployment(patterns: list[str], base: str) -> dict:
    """The plan from the foundry-agent-patterns skill next to this one."""
    script = ROOT.parent / "foundry-agent-patterns" / "scripts" / "plan.py"
    if not script.is_file():
        return {"missing": "Install the foundry-agent-patterns skill next to this one to get the deployment plan."}
    spec = importlib.util.spec_from_file_location("fbc_pattern_plan", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.plan(patterns, base)


def pictures(business: dict, pattern: str) -> dict:
    """One picture key for each slot of the web app."""
    lib = load()
    generic = lib["businessTypes"][lib["default"]]["image"]
    industry = lib["industries"][business["industry"]]["image"] if business["industry"] else generic
    sector = lib["verticals"][business["sector"]]["image"] if business["sector"] else industry
    named = business["businessType"] or business["team"]
    if business["nearest"]:
        industry = sector = lib["businessTypes"][named]["image"]
    return {"hero": lib["businessTypes"][named]["image"] if named else sector,
            "story": lib["patterns"][pattern]["image"] if not business["isDefault"] or business["team"] else generic,
            "signin": industry, "agent": sector}


def build_sheet(text: str, industry: str | None = None, pattern: str | None = None, base: str = "app") -> dict:
    lib = load()
    business, notes = choose_business(text, industry)
    order = rank_patterns(text, candidates(business))
    if pattern and pattern.upper() not in lib["patterns"]:
        raise ValueError(f"Unknown business pattern: {pattern}.")
    chosen = lib["patterns"][pattern.upper() if pattern else order[0]]
    slug = lib["industries"][business["industry"]]["skillableSlug"] if business["industry"] else None
    if business["industry"] and not slug:
        notes.append(f"Skillable has no industry for {business['industry']}. Ask the user before the lab package is built.")
    sector = business["sector"]
    stories = [item for item in lib["stories"] if chosen["id"] in item["patterns"]]
    stories.sort(key=lambda item: (item["vertical"] != sector, not item["foundry"]))
    flows = lib["verticals"][sector]["workloads"] if sector else []
    flows = sorted(lib["workloads"].values(), key=lambda item: (item["combination"] != chosen["combination"],
                                                                item["id"] not in flows, item["id"]))
    return {
        "business": {**business, "skillableIndustry": slug},
        "askTheUser": notes,
        "story": {key: chosen[key] for key in ("id", "name", "question", "idea", "decision", "measure", "data", "caution")},
        "challenges": chosen["challenges"],
        "architecture": {"patterns": chosen["patterns"], "combination": chosen["combination"],
                         "services": chosen["services"], "workload": flows[0]},
        "deployment": deployment(chosen["patterns"], base),
        **photos.for_sheet(business, chosen["id"]),
        "customerStories": [{key: item[key] for key in ("customer", "sector", "did", "result", "foundry", "url")}
                            for item in stories[:3]],
        "otherPatterns": [{"id": key, "name": lib["patterns"][key]["name"]} for key in order if key != chosen["id"]][:3],
    }


def short(sheet: dict) -> str:
    business, story = sheet["business"], sheet["story"]
    place = business["businessType"] or business["team"] or business["sector"] or business["industry"] or "Generic business"
    lines = [f"{place} | {business['industry'] or 'no industry named'} | {story['id']} {story['name']}",
             f"Idea: {story['idea']}", f"Build with: {', '.join(sheet['architecture']['patterns'])}",
             f"Pictures: {', '.join(f'{slot}={key}' for slot, key in sheet['pictures'].items())}"]
    return "\n".join(lines + [f"Ask: {note}" for note in sheet["askTheUser"]])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("text", nargs="?", default="")
    parser.add_argument("--request", type=Path, help="request.json from the intake; uses its prompt and industry")
    parser.add_argument("--industry")
    parser.add_argument("--pattern", help="Use this business pattern, for example BP05")
    parser.add_argument("--base", default="app", choices=("app", "agents"))
    parser.add_argument("--short", action="store_true")
    args = parser.parse_args(argv)
    try:
        request = json.loads(args.request.read_text(encoding="utf-8-sig")) if args.request else {}
        text = " ".join(filter(None, [args.text, str(request.get("prompt") or "")]))
        sheet = build_sheet(text, args.industry or request.get("industry") or None, args.pattern, args.base)
    except (OSError, ValueError) as error:
        print(f"No build sheet: {error}", file=sys.stderr)
        return 1
    print(short(sheet) if args.short else json.dumps(sheet, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
