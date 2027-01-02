"""Look up hack types and block builds for types that are not configured yet."""

from __future__ import annotations

import json
from pathlib import Path

CATALOG_PATH = (
    Path(__file__).resolve().parents[1] / ".github" / "skills" / "hack-builder-workflow" / "assets"
    / "hack-types.json"
)


def catalog() -> dict:
    value = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    if value.get("schemaVersion") != 1 or not value.get("types"):
        raise ValueError("Missing or unsupported hack type catalog.")
    return value


def find(identifier: object) -> dict:
    for item in catalog()["types"]:
        if item["id"] == identifier:
            return item
    raise ValueError(f"Unknown hack type: {identifier}")


def buildable(identifier: object) -> dict:
    item = find(identifier)
    if not item["enabled"]:
        raise ValueError(
            f"{item['name']} is not configured yet. Nothing was built; add its instructions before enabling it."
        )
    return item


def from_platform(platform: object) -> str | None:
    """Map an intake tool's declared platform to a hack type; 'open' or unknown values do not constrain it."""
    if not isinstance(platform, str):
        return None
    value = platform.strip().casefold()
    return next((item["id"] for item in catalog()["types"] if value in item["platforms"]
                 or any(value in option["platforms"] for option in item.get("options", []))), None)


def options(hack: dict, selected: object, declared: object) -> list[str]:
    """Return only the features asked for: ticked in the portal or named as the pack's platform."""
    available = hack.get("options", [])
    if selected is None:
        selected = []
    if not isinstance(selected, list) or any(item not in [option["id"] for option in available] for item in selected):
        raise ValueError(f"Choose valid options for {hack['name']}.")
    value = declared.strip().casefold() if isinstance(declared, str) else ""
    return [option["id"] for option in available if option["id"] in selected or value in option["platforms"]]


def choose(selected: object, declared: object) -> dict:
    """Resolve the form selection and intake declaration, refusing conflicts and unconfigured types."""
    detected = from_platform(declared)
    if selected in (None, ""):
        selected = detected or catalog()["default"]
    elif detected and detected != selected:
        raise ValueError(
            f"The input pack asks for {find(detected)['name']}; choose that hack type or update the pack."
        )
    return buildable(selected)


def summary(identifier: object, selected: object = None) -> dict:
    """Describe a saved scenario's type; older scenarios without one are FBC."""
    item = find(identifier or catalog()["default"])
    names = [option["name"].removeprefix("Use ") for option in item.get("options", [])
             if isinstance(selected, list) and option["id"] in selected]
    name = f"{item['name']} (with {' and '.join(names)})" if names else item["name"]
    return {"id": item["id"], "name": name, "enabled": item["enabled"]}
