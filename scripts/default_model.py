"""Pick the newest full-capability GPT model from Azure's live catalog and pin it for a hack.

  python scripts\\default_model.py [--write <folder>\\default-model.json]

Rule: newest generally available GPT of the balanced "sol" tier (or an untiered release) that Foundry
agents can use, deploys as Global Standard, needs no access request and has at least 180 days before
retirement. Each region gets the newest such model it offers; the file is pinned with the hack.
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import regions

SKU = "GlobalStandard"
NAME = re.compile(r"gpt-(\d+(?:\.\d+)?)(?:-([a-z][a-z0-9-]*))?")
ELIGIBLE_TIERS = (None, "sol")
# Other tiers and specialised variants. A newer release with an unlisted suffix stops the run for review.
OTHER_TIERS = {"mini", "nano", "luna", "terra", "astra", "pro", "codex", "codex-mini", "codex-max", "chat"}
MIN_DAYS_BEFORE_RETIREMENT = 180
REASONING_PAGE = "https://learn.microsoft.com/en-us/azure/foundry/openai/how-to/reasoning"
RULE = "Newest generally available full GPT (sol tier or untiered) usable by Foundry agents, per region."


def restricted_models() -> set[str]:
    """Models Microsoft Learn marks as needing an access request."""
    parser = regions.Tables()
    request = urllib.request.Request(REASONING_PAGE, headers={"User-Agent": "fbc-default-model"})
    with urllib.request.urlopen(request, timeout=60) as response:
        parser.feed(response.read().decode("utf-8"))
    rows = [row for table in parser.tables if table and "Limited access" in table[0]
            for row in table[1:] if len(row) == len(table[0])]
    if not rows:
        raise ValueError(f"The access table changed; review {REASONING_PAGE}")
    return {row[0].strip("` ").lower() for row in rows
            if re.search(r"request access|registration|apply", row[-1], re.IGNORECASE)}


def rank(item: dict, today: datetime.date, restricted: set[str]) -> tuple | None:
    """Sort key for an eligible catalog entry, or None."""
    model = item.get("model") or {}
    match = NAME.fullmatch(model.get("name", ""))
    capabilities = model.get("capabilities") or {}
    if (not match or model.get("lifecycleStatus") != "GenerallyAvailable" or model["name"] in restricted
            or capabilities.get("agentsV2") != "true" or capabilities.get("chatCompletion") != "true"
            or not any(sku.get("name") == SKU for sku in model.get("skus") or [])):
        return None
    retirement = (model.get("deprecation") or {}).get("inference", "")[:10]
    if retirement and datetime.date.fromisoformat(retirement) < today + datetime.timedelta(MIN_DAYS_BEFORE_RETIREMENT):
        return None
    number = tuple(int(part) for part in match[1].split("."))
    if match[2] not in ELIGIBLE_TIERS:
        return None
    return number, match[2] == "sol", model.get("version", "")


def unknown_newer_tiers(items: list[dict], best: tuple) -> set[str]:
    found = set()
    for item in items:
        model = item.get("model") or {}
        match = NAME.fullmatch(model.get("name", ""))
        if (match and match[2] and match[2] not in OTHER_TIERS and match[2] not in ELIGIBLE_TIERS
                and model.get("lifecycleStatus") == "GenerallyAvailable"
                and tuple(int(part) for part in match[1].split(".")) > best):
            found.add(model["name"])
    return found


def choose(offers: dict[str, list[dict]], today: datetime.date, restricted: set[str]) -> dict:
    """Newest eligible model per region, from each region's catalog entries."""
    picks = {}
    for region, items in offers.items():
        ranked = [(key, item["model"]) for item in items if (key := rank(item, today, restricted))]
        if ranked:
            picks[region] = max(ranked, key=lambda pair: pair[0])
    if not picks:
        raise ValueError("No eligible GPT model was found in any region; review the selection rule.")
    top_key, top = max(picks.values(), key=lambda pair: pair[0])
    unknown = {name for items in offers.values() for name in unknown_newer_tiers(items, top_key[0])}
    if unknown:
        raise ValueError(f"New model tier names need review before choosing: {', '.join(sorted(unknown))}.")
    default = {"name": top["name"], "version": top["version"]}
    return {
        "resolved": today.isoformat(), "rule": RULE, "sku": SKU, "default": default,
        "regions": {region: {"name": model["name"], "version": model["version"]}
                    for region, (_, model) in sorted(picks.items())
                    if (model["name"], model["version"]) != (top["name"], top["version"])},
        "unavailable": sorted(set(offers) - set(picks)),
    }


def catalog(region: str) -> list[dict]:
    try:
        return regions.az("cognitiveservices", "model", "list", "-l", region)
    except ValueError as error:
        if "NoRegisteredProviderFound" in str(error):
            return []
        raise


def resolve() -> dict:
    names = regions.load_map()["regions"]
    with ThreadPoolExecutor(8) as pool:
        offers = dict(zip(names, pool.map(catalog, names)))
    return choose(offers, datetime.date.today(), restricted_models())


def write(path: Path, pinned: dict) -> None:
    path.write_text(json.dumps(pinned, indent=2) + "\n", encoding="utf-8", newline="\n")


def describe(pinned: dict) -> str:
    other = sorted({f"{model['name']}" for model in pinned["regions"].values()})
    lines = [f"Default: {pinned['default']['name']} ({pinned['default']['version']})"]
    if pinned["regions"]:
        lines.append(f"{len(pinned['regions'])} regions use an earlier model: {', '.join(other)}")
    lines.append(f"{len(pinned['unavailable'])} regions offer no eligible model.")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", type=Path)
    args = parser.parse_args()
    try:
        pinned = resolve()
        print(describe(pinned))
        if args.write:
            write(args.write, pinned)
    except (OSError, ValueError) as error:
        print(f"Model selection stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
