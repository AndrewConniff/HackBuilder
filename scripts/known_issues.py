"""Show the known Azure issues for the resources a design or template uses.

Register: .github/skills/hack-builder-workflow/assets/known-issues.json

  --services foundry,storage   architecture: issues to design around
  --template compiled.json     Bicep: issues for the declared types, plus template checks
  --check                      register is well formed and covers every allowed type
  --write-doc                  regenerate the review document
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import regions
import resource_policy

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".github" / "skills" / "hack-builder-workflow"
REGISTER = SKILL / "assets" / "known-issues.json"
DOCUMENT = SKILL / "references" / "known-resource-issues.md"
FIELDS = ("id", "service", "resourceTypes", "stage", "severity", "issue", "action", "source")
STAGES = ("architecture", "bicep", "deployment")
SEVERITIES = ("blocker", "rework", "note")
FOUNDRY_ACCOUNT = "microsoft.cognitiveservices/accounts"
SERIAL_CHILDREN = tuple(f"{FOUNDRY_ACCOUNT}/{name}" for name in ("deployments", "projects"))


def load_register() -> list[dict]:
    return json.loads(REGISTER.read_text(encoding="utf-8"))["issues"]


def select(issues: list[dict], services: set[str] = frozenset(), types: set[str] = frozenset()) -> list[dict]:
    wanted = {name.lower() for name in types}
    found = [item for item in issues
             if item["service"] in services or item["service"] == "general"
             or wanted & {name.lower() for name in item["resourceTypes"]}]
    return sorted(found, key=lambda item: (SEVERITIES.index(item["severity"]), item["service"], item["id"]))


def check_register(issues: list[dict], policy: dict) -> list[str]:
    allowed = {name.lower(): name for name in policy["resourceTypes"]}
    problems, seen, covered = [], set(), set()
    for item in issues:
        name = item.get("id", "<no id>")
        missing = [field for field in FIELDS if not item.get(field)]
        if missing:
            problems.append(f"{name}: missing {', '.join(missing)}")
            continue
        if name in seen:
            problems.append(f"{name}: duplicate id")
        seen.add(name)
        if item["stage"] not in STAGES or item["severity"] not in SEVERITIES:
            problems.append(f"{name}: unknown stage or severity")
        source = item["source"]
        observed = source.startswith("observed: ")
        if observed and not (ROOT / source.removeprefix("observed: ")).is_file():
            problems.append(f"{name}: observed evidence file not found")
        if not observed and not source.startswith(("https://learn.microsoft.com/", "https://github.com/")):
            problems.append(f"{name}: source must be Microsoft Learn, GitHub or observed evidence")
        unknown = [kind for kind in item["resourceTypes"] if kind.lower() not in allowed]
        if unknown:
            problems.append(f"{name}: not in the allowed list: {', '.join(unknown)}")
        covered.update(kind.lower() for kind in item["resourceTypes"])
    for kind, original in allowed.items():
        parts = kind.split("/")
        if not any("/".join(parts[:size]) in covered for size in range(2, len(parts) + 1)):
            problems.append(f"uncovered type: {original}")
    return problems


def scopes(template: dict):
    """Yield the resources of each template scope, without 'existing' references."""
    resources = template.get("resources", [])
    named = resources if isinstance(resources, dict) else dict(enumerate(resources))
    declared = {key: item for key, item in named.items()
                if isinstance(item, dict) and isinstance(item.get("type"), str) and not item.get("existing")}
    yield declared
    for item in declared.values():
        nested = item.get("properties", {}).get("template") if isinstance(item.get("properties"), dict) else None
        if isinstance(nested, dict):
            yield from scopes(nested)


def used_types(template: dict) -> set[str]:
    return {item["type"] for scope in scopes(template) for item in scope.values()}


def check_template(template: dict) -> list[str]:
    problems = []
    has_project = any(kind.lower() == f"{FOUNDRY_ACCOUNT}/projects" for kind in used_types(template))
    for scope in scopes(template):
        for item in scope.values():
            if (has_project and item["type"].lower() == FOUNDRY_ACCOUNT and item.get("kind") == "AIServices"
                    and item.get("properties", {}).get("allowProjectManagement") is not True):
                problems.append("Foundry account needs allowProjectManagement: true before a project is created.")
        children = {key: item for key, item in scope.items() if item["type"].lower() in SERIAL_CHILDREN}
        chained = 0
        for key, item in children.items():
            depends = [str(value).lower() for value in item.get("dependsOn", [])]
            if any(str(other).lower() in depends for other in children if other != key) or any(
                    kind in value for value in depends for kind in SERIAL_CHILDREN):
                chained += 1
        if chained < len(children) - 1:
            problems.append("Foundry projects and model deployments must be chained with dependsOn; "
                            "parallel writes to one account fail with a conflict.")
    return problems


def format_issue(item: dict) -> str:
    return (f"[{item['severity']}] {item['service']} / {item['id']}\n"
            f"  {item['issue']}\n  Do: {item['action']}\n  {item['source']}")


def render_regions() -> list[str]:
    """Where each resource, feature or model cannot be deployed, from the scanned region map."""
    region_map = regions.load_map()
    lines = [
        "## Regions where a resource cannot be deployed", "",
        f"Scanned {region_map['scanned']} by `python scripts\\regions.py scan`. Each hack blocks the union for the",
        "resources it uses. Anything not listed is available in every region scanned.", "",
        "| Resource, feature or model | Blocked regions |", "| --- | --- |",
    ]
    for section in ("types", "features", "models"):
        for name, blocked in sorted(region_map[section].items()):
            if blocked:
                lines.append(f"| {name} | {', '.join(blocked)} |")
    return lines + [""]


def render(issues: list[dict]) -> str:
    lines = [
        "# Known Azure resource issues", "",
        "Generated from `../assets/known-issues.json` by `python scripts\\known_issues.py --write-doc`.",
        "Edit the register, not this file.", "",
    ]
    for service in sorted({item["service"] for item in issues}):
        lines += [f"## {service}", "", "| Severity | Stage | Issue | Do this | Source |",
                  "| --- | --- | --- | --- | --- |"]
        for item in select(issues, {service}):
            source = item["source"]
            link = source if source.startswith("observed: ") else f"[link]({source})"
            cells = (item["severity"], item["stage"], item["issue"], item["action"], link)
            lines.append("| " + " | ".join(cell.replace("|", "\\|") for cell in cells) + " |")
        lines.append("")
    return "\n".join(lines + render_regions())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--services", default="", help="Comma-separated service ids.")
    parser.add_argument("--template", type=Path, help="Compiled ARM JSON.")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--write-doc", action="store_true")
    args = parser.parse_args()
    issues = load_register()
    if args.check or args.write_doc:
        problems = check_register(issues, resource_policy.load_policy())
        for problem in problems:
            print(problem, file=sys.stderr)
        if problems:
            return 1
        if args.write_doc:
            DOCUMENT.write_text(render(issues), encoding="utf-8", newline="\n")
        print(f"Register OK: {len(issues)} issues cover every allowed resource type.")
        return 0
    services = {name.strip() for name in args.services.split(",") if name.strip()}
    unknown = services - {item["service"] for item in issues}
    if unknown:
        parser.error(f"Unknown services: {', '.join(sorted(unknown))}")
    if not services and not args.template:
        parser.error("Give --services, --template, --check or --write-doc.")
    template = json.loads(args.template.read_text(encoding="utf-8-sig")) if args.template else {}
    for item in select(issues, services, used_types(template)):
        print(format_issue(item))
    problems = check_template(template)
    for problem in problems:
        print(f"TEMPLATE: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
