"""Where a hack cannot be deployed, from live Azure metadata (read-only).

  scan [--write]                          refresh region-map.json; shows the changes first
  blocked --template a.json b.json        regions the compiled templates cannot use
          [--write infra/blocked-regions.json]
  check --region eastus --template a.json

Map: .github/skills/hack-builder-workflow/assets/region-map.json
"""

from __future__ import annotations

import argparse
import datetime
import json
import re
import shutil
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGION_MAP = ROOT / ".github" / "skills" / "hack-builder-workflow" / "assets" / "region-map.json"
# Models that hacks name literally (embeddings, and earlier hacks); chat defaults come from default_model.py.
MODELS = {"gpt-5-mini": "2025-08-07", "gpt-4.1-mini": "2025-04-14", "text-embedding-3-small": "1"}
MODEL_SKUS = ("GlobalStandard", "DataZoneStandard", "Standard")
AGENTS_PAGE = "https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/limits-quotas-regions"
APIM_PAGE = "https://learn.microsoft.com/en-us/azure/api-management/api-management-region-availability"
ACCOUNT = "microsoft.cognitiveservices/accounts"
PARAMETER = re.compile(r"\[(parameters|variables)\('([^']+)'\)\]")


def normalize(region: str) -> str:
    return re.sub(r"\s", "", region).lower()


def load_map() -> dict:
    return json.loads(REGION_MAP.read_text(encoding="utf-8"))


def resources_of(template: dict, parent: str = ""):
    """Yield (lowercase type, resource, owning template) for every declared resource."""
    resources = template.get("resources", [])
    for item in resources.values() if isinstance(resources, dict) else resources:
        if not isinstance(item, dict) or item.get("existing") or not isinstance(item.get("type"), str):
            continue
        kind = item["type"].lower()
        if parent and "." not in kind.split("/")[0]:
            kind = f"{parent}/{kind}"
        properties = item.get("properties")
        if kind == "microsoft.resources/deployments":
            if isinstance(properties, dict) and isinstance(properties.get("template"), dict):
                yield from resources_of(properties["template"])
            continue
        yield kind, item, template
        yield from resources_of({**template, "resources": item.get("resources", [])}, kind)


def literals(value: object, template: dict) -> list:
    """Every literal a simple template expression can take; unresolvable expressions give none."""
    if not isinstance(value, str) or not value.startswith("["):
        return [] if value is None else [value]
    match = PARAMETER.fullmatch(value)
    if not match:
        return []
    if match[1] == "variables":
        return literals(template.get("variables", {}).get(match[2]), template)
    parameter = template.get("parameters", {}).get(match[2], {})
    options = [parameter.get("defaultValue"), *parameter.get("allowedValues", [])]
    return [item for option in options for item in literals(option, template)]


def pinned_model(expression: object, template: dict) -> dict | None:
    """The pinned default-model file behind a per-region `choice.name` selection, or None."""
    variables = template.get("variables", {})
    match = re.fullmatch(r"\[variables\('([^']+)'\)\.(?:name|version)\]", str(expression))
    selection = re.fullmatch(
        r"\[coalesce\(tryGet\(variables\('([^']+)'\)\.regions, .+\), variables\('\1'\)\.default\)\]",
        str(variables.get(match[1])),
    ) if match else None
    pinned = variables.get(selection[1]) if selection else None
    while isinstance(pinned, str) and (reference := PARAMETER.fullmatch(pinned)) and reference[1] == "variables":
        pinned = variables.get(reference[2])
    return pinned if isinstance(pinned, dict) and isinstance(pinned.get("default"), dict) else None


def blocked(template: dict, region_map: dict | None = None) -> list[str]:
    """Regions where at least one declared resource, model or feature is unavailable."""
    region_map = region_map or load_map()
    found: set[str] = set()
    for kind, resource, owner in resources_of(template):
        found.update(region_map["types"].get("/".join(kind.split("/")[:2]), []))
        sku = resource.get("sku") if isinstance(resource.get("sku"), dict) else {}
        names = literals(sku.get("name"), owner)
        if kind == "microsoft.web/serverfarms" and "FC1" in names:
            found.update(region_map["features"]["flex-consumption"])
        if kind == "microsoft.apimanagement/service" and "BasicV2" in names:
            found.update(region_map["features"]["apim-basicv2"])
        if kind == f"{ACCOUNT}/projects":
            found.update(region_map["features"]["foundry-agents"])
        if kind == f"{ACCOUNT}/deployments":
            model = (resource.get("properties") or {}).get("model") or {}
            pinned = pinned_model(model.get("name"), owner)
            if pinned:
                found.update(pinned.get("unavailable", []))
            for name in [] if pinned else literals(model.get("name"), owner):
                for option in names:
                    found.update(region_map["models"].get(f"{name}/{option}", []))
    return sorted(found)


class Tables(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self.cell: str | None = None

    def handle_starttag(self, tag: str, attributes: list) -> None:
        if tag == "table":
            self.tables.append([])
        elif tag == "tr" and self.tables:
            self.tables[-1].append([])
        elif tag in ("td", "th"):
            self.cell = ""

    def handle_data(self, data: str) -> None:
        if self.cell is not None:
            self.cell += data

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self.cell is not None and self.tables and self.tables[-1]:
            self.tables[-1][-1].append(self.cell.strip())
            self.cell = None


def learn_rows(url: str, *columns: str) -> dict[str, dict[str, bool]]:
    """Rows of the first Learn table headed Region that has all requested columns."""
    request = urllib.request.Request(url, headers={"User-Agent": "fbc-region-scan"})
    parser = Tables()
    with urllib.request.urlopen(request, timeout=60) as response:
        parser.feed(response.read().decode("utf-8"))
    for table in parser.tables:
        if table and table[0][:1] == ["Region"] and set(columns) <= set(table[0]):
            return {
                normalize(row[0]): {
                    name: row[table[0].index(name)].lower().startswith(("yes", "\u2705")) for name in columns
                }
                for row in table[1:] if row
            }
    raise ValueError(f"The region table changed; review {url}")


def az(*arguments: str):
    command = shutil.which("az")
    if not command:
        raise ValueError("Azure CLI is required for the region scan.")
    result = subprocess.run([command, *arguments, "-o", "json"], capture_output=True, text=True, timeout=600)
    if result.returncode:
        raise ValueError(f"az {' '.join(arguments[:3])} failed: {result.stderr.strip()[:400]}")
    return json.loads(result.stdout)


def model_offers(region: str) -> set[str]:
    try:
        items = az("cognitiveservices", "model", "list", "-l", region)
    except ValueError as error:
        if "NoRegisteredProviderFound" in str(error):
            return set()
        raise
    return {
        f"{item['model']['name']}/{sku['name']}"
        for item in items
        if MODELS.get(item["model"]["name"]) == item["model"]["version"]
        for sku in item["model"].get("skus") or []
    }


def scan() -> dict:
    import resource_policy

    locations = [item for item in az("account", "list-locations")
                 if item.get("metadata", {}).get("regionType") == "Physical"
                 and not re.search(r"euap|stage|stg", item["name"])]
    regions = sorted(item["name"] for item in locations)
    everywhere = set(regions)

    def missing(available) -> list[str]:
        return sorted(everywhere - {normalize(name) for name in available})

    wanted = sorted({"/".join(name.split("/")[:2]) for name in resource_policy.load_policy()["resourceTypes"]},
                    key=str.lower)
    skipped = resource_policy.GLOBAL_TYPES | resource_policy.UNLOCATED_TYPES
    wanted = [name for name in wanted if name.lower() not in skipped]
    with ThreadPoolExecutor(8) as pool:
        namespaces = sorted({name.split("/")[0] for name in wanted})
        providers = dict(zip(namespaces, pool.map(lambda name: az("provider", "show", "-n", name), namespaces)))
        offers = dict(zip(regions, pool.map(model_offers, regions)))
    types = {}
    for name in wanted:
        namespace, kind = name.split("/")
        entry = next((item for item in providers[namespace]["resourceTypes"]
                      if item["resourceType"].lower() == kind.lower()), None)
        available = [value for value in (entry or {}).get("locations", []) if normalize(value) != "global"]
        if available and missing(available):
            types[name.lower()] = missing(available)
    agents = learn_rows(AGENTS_PAGE, "Agents")
    tools = learn_rows(AGENTS_PAGE, "Code Interpreter", "File Search")
    apim = learn_rows(APIM_PAGE, "Basic v2")
    flex = az("functionapp", "list-flexconsumption-locations")
    models = {f"{model}/{sku}": sorted(region for region in regions if f"{model}/{sku}" not in offers[region])
              for model in MODELS for sku in MODEL_SKUS}
    return {
        "scanned": datetime.date.today().isoformat(),
        "regions": regions,
        "types": types,
        "features": {
            "foundry-agents": missing(name for name, row in agents.items()
                                      if row["Agents"] and all(tools.get(name, {}).values()) and name in tools),
            "flex-consumption": missing(item["name"] for item in flex),
            "apim-basicv2": missing(name for name, row in apim.items() if row["Basic v2"]),
        },
        "models": models,
    }


def changes(old: dict, new: dict) -> list[str]:
    lines = []
    for section in ("types", "features", "models"):
        before, after = old.get(section, {}), new[section]
        for key in sorted(set(before) | set(after)):
            added = sorted(set(after.get(key, [])) - set(before.get(key, [])))
            removed = sorted(set(before.get(key, [])) - set(after.get(key, [])))
            if added or removed:
                lines.append(f"  {key}: {len(after.get(key, []))} blocked"
                             f" (+{len(added)} / -{len(removed)})")
    return lines


def write_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("scan").add_argument("--write", action="store_true")
    for name in ("blocked", "check"):
        sub = commands.add_parser(name)
        sub.add_argument("--template", type=Path, nargs="+", required=True, help="Compiled ARM JSON.")
        if name == "check":
            sub.add_argument("--region", required=True)
        else:
            sub.add_argument("--write", type=Path, help="blocked-regions.json used by the templates.")
    args = parser.parse_args()
    try:
        if args.command == "scan":
            new = scan()
            old = load_map() if REGION_MAP.is_file() else {}
            report = changes(old, new)
            print(f"{len(new['regions'])} regions scanned; {len(report)} entries changed.")
            print("\n".join(report))
            if args.write:
                write_json(REGION_MAP, new)
            return 0
        region_map = load_map()
        found: set[str] = set()
        for path in args.template:
            found.update(blocked(json.loads(path.read_text(encoding="utf-8-sig")), region_map))
        if args.command == "check":
            region = normalize(args.region)
            if region not in region_map["regions"]:
                print(f"'{region}' is not a known Azure region.", file=sys.stderr)
                return 1
            if region in found:
                print(f"Cannot deploy to {region}. Blocked regions: {', '.join(sorted(found))}", file=sys.stderr)
                return 1
            print(f"{region} is allowed for this template.")
            return 0
        if args.write:
            write_json(args.write, sorted(found))
        allowed = [region for region in region_map["regions"] if region not in found]
        print(f"Blocked ({len(found)}): {', '.join(sorted(found))}")
        print(f"Available ({len(allowed)}): {', '.join(allowed)}")
    except (OSError, ValueError) as error:
        print(f"Region check stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
