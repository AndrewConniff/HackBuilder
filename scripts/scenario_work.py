"""Maintain agent-reported scenario work without granting authority or proving completion."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path

from portal_status import ROOT, STAGES, scenario_state, write_json
from scenario_catalog import valid_slug

FILE = "work-items.json"
STATES = ("pending", "in_progress", "blocked", "completed", "cancelled")
SCOPES = ("local", "azure-read", "azure-write", "user-decision")


def text(value: object, label: str, limit: int, *, required: bool = True) -> str:
    if value is None and not required:
        return ""
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise ValueError(f"{label} must be 1-{limit} characters; include no secrets.")
    return value.strip()


def validate(value: dict, slug: str) -> dict:
    if value.get("schemaVersion") != 1 or value.get("projectSlug") != slug:
        raise ValueError("Work tracking version or scenario does not match.")
    items = value.get("items")
    if not isinstance(items, dict) or len(items) > 50:
        raise ValueError("Work tracking must contain at most 50 items.")
    for item_id, item in items.items():
        if not valid_slug(item_id) or not isinstance(item, dict):
            raise ValueError("Each work item needs a valid ID and object.")
        if set(item) - {"stage", "state", "scope", "summary", "dependsOn", "updatedAtUtc", "evidence", "nextAction"}:
            raise ValueError(f"Work item {item_id} contains unsupported fields.")
        if item.get("stage") not in STAGES or item["stage"].startswith("hack-"):
            raise ValueError(f"Work item {item_id} needs a reference scenario stage.")
        if item.get("state") not in STATES or item.get("scope") not in SCOPES:
            raise ValueError(f"Work item {item_id} has an invalid state or scope.")
        text(item.get("summary"), "Summary", 300)
        text(item.get("updatedAtUtc"), "Update timestamp", 80)
        text(item.get("evidence"), "Evidence", 600, required=item["state"] == "completed")
        text(item.get("nextAction"), "Next action", 600, required=item["state"] == "blocked")
        dependencies = item.get("dependsOn")
        if (not isinstance(dependencies, list) or len(dependencies) > 12
                or any(not isinstance(dep, str) or dep not in items for dep in dependencies)
                or len(set(dependencies)) != len(dependencies)):
            raise ValueError(f"Work item {item_id} has invalid or missing dependencies.")

    visited: set[str] = set()
    visiting: set[str] = set()

    def visit(item_id: str) -> None:
        if item_id in visiting:
            raise ValueError("Work item dependencies cannot contain cycles.")
        if item_id not in visited:
            visiting.add(item_id)
            for dependency in items[item_id]["dependsOn"]:
                visit(dependency)
            visiting.remove(item_id)
            visited.add(item_id)

    for item_id in items:
        visit(item_id)
    return value


def read(folder: Path, slug: str) -> dict:
    path = folder / FILE
    if not path.is_file():
        return {"schemaVersion": 1, "projectSlug": slug, "items": {}}
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Work tracking must be a JSON object.")
    return validate(value, slug)


def completed_items(value: dict) -> set[str]:
    items = value["items"]

    @lru_cache(maxsize=None)
    def completed_chain(item_id: str) -> bool:
        item = items[item_id]
        return item["state"] == "completed" and all(completed_chain(dep) for dep in item["dependsOn"])

    return {item_id for item_id in items if completed_chain(item_id)}


def ready_items(value: dict) -> list[dict]:
    items = value["items"]
    completed = completed_items(value)
    return [
        {"id": item_id, **item}
        for item_id, item in items.items()
        if item["state"] in {"pending", "in_progress"} and item["scope"] != "user-decision"
        and all(dep in completed for dep in item["dependsOn"])
    ]


def describe(value: dict) -> dict:
    completed = completed_items(value)
    ready = {item["id"] for item in ready_items(value)}
    items = [
        {"id": item_id, **item, "reportedReady": item_id in ready, "reportedCompleted": item_id in completed,
         "blockedBy": [dep for dep in item["dependsOn"] if dep not in completed]}
        for item_id, item in value["items"].items()
    ]
    remaining = [item for item in items if item["state"] != "cancelled" and not item["reportedCompleted"]]
    return {
        "items": items,
        "summary": {
            "completed": len(completed), "remaining": len(remaining),
            "readyLocal": sum(item["reportedReady"] and item["scope"] == "local" for item in remaining),
            "blocked": sum(item["state"] == "blocked" or bool(item["blockedBy"]) for item in remaining),
        },
    }


def put(root: Path, slug: str, item_id: str, *, stage: str, state: str, scope: str, summary: str,
        dependencies: list[str], evidence: str | None = None, next_action: str | None = None) -> dict:
    folder = scenario_state(root, slug)
    value = read(folder, slug)
    value["items"][item_id] = {
        "stage": stage, "state": state, "scope": scope, "summary": summary,
        "dependsOn": dependencies, "updatedAtUtc": datetime.now(timezone.utc).isoformat(),
        **({"evidence": evidence} if evidence is not None else {}),
        **({"nextAction": next_action} if next_action is not None else {}),
    }
    validate(value, slug)
    if state == "completed" and item_id not in completed_items(value):
        raise ValueError("Complete the reported dependencies before completing this item.")
    write_json(folder / FILE, value)
    return value["items"][item_id]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="Show reported work; reports are not independent evidence.")
    update = commands.add_parser("put", help="Add or replace one work item; include no secrets.")
    update.add_argument("id")
    update.add_argument("--stage", required=True, choices=STAGES)
    update.add_argument("--state", required=True, choices=STATES)
    update.add_argument("--scope", required=True, choices=SCOPES)
    update.add_argument("--summary", required=True)
    update.add_argument("--depends-on", action="append", default=[], metavar="ID")
    update.add_argument("--evidence", help="Required for completion; identify actual verification.")
    update.add_argument("--next-action", help="Required when blocked; identify the action and owner.")
    args = parser.parse_args()
    try:
        if args.command == "list":
            value = read(scenario_state(ROOT, args.project), args.project)
            result = {"items": value["items"], "reportedReady": [item["id"] for item in ready_items(value)]}
        else:
            result = put(ROOT, args.project, args.id, stage=args.stage, state=args.state, scope=args.scope,
                         summary=args.summary, dependencies=args.depends_on,
                         evidence=args.evidence, next_action=args.next_action)
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, TypeError) as error:
        print(f"Scenario work tracking failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
