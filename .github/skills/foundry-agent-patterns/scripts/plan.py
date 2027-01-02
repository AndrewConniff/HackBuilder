"""Turn pattern IDs into one deployment plan. Reads the index only: no internet, no Azure.

    python plan.py P04 P08 K2 P17            # patterns
    python plan.py C3                        # a ready-made combination
    python plan.py C4 --base agents          # without the web app
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(root: Path = ROOT) -> dict:
    return json.loads((root / "references" / "deployment-index.json").read_text(encoding="utf-8"))


def plan(ids: list[str], base: str = "app", index: dict | None = None) -> dict:
    """Merge patterns and combinations. Unknown IDs stop the plan, because a guess would deploy the wrong thing."""
    index = index or load()
    if base not in index["bases"]:
        raise ValueError(f"Unknown base: {base}. Use {' or '.join(index['bases'])}.")
    chosen: list[str] = []
    for item in [item.upper() for item in ids]:
        if item in index["combinations"]:
            chosen += index["combinations"][item]["patterns"]
        elif item in index["patterns"]:
            chosen.append(item)
        else:
            raise ValueError(f"Unknown pattern: {item}.")
    chosen = list(dict.fromkeys(chosen + index["alwaysInclude"]))
    settings: dict[str, bool] = {}
    modules: dict[str, list[str]] = {}
    for item in chosen:
        settings.update(index["patterns"][item]["settings"])
        for name, switches in index["patterns"][item]["modules"].items():
            modules[name] = list(dict.fromkeys(modules.get(name, []) + switches))
    return {
        "patterns": chosen,
        "base": base,
        "template": index["bases"][base]["template"],
        "assemble": index["bases"][base]["assemble"],
        "settings": settings,
        "modules": [{"name": name, "file": index["modules"][name]["file"], "status": index["modules"][name]["status"],
                     "switches": switches,
                     "roles": [role for group, roles in index["modules"][name]["roles"].items()
                               if group in switches or group == "always" or group in chosen for role in roles],
                     "check": index["modules"][name]["check"]} for name, switches in modules.items()],
        "toCreate": [name for name in modules if index["modules"][name]["status"] == "to-create"],
        "pages": [index["patterns"][item]["page"] for item in chosen],
        "starters": [index["patterns"][item]["starter"] for item in chosen if index["patterns"][item]["starter"]],
        "parameterFiles": [index["combinations"][item.upper()]["parameterFile"] if item.upper() in index["combinations"]
                           else index["patterns"][item.upper()]["parameterFile"] for item in ids],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("ids", nargs="+", help="Pattern or combination IDs, for example P14 K2 or C4")
    parser.add_argument("--base", default="app", help="app (default) or agents")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(plan(args.ids, args.base), indent=1, ensure_ascii=False))
    except (ValueError, OSError) as error:
        print(f"No plan: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
