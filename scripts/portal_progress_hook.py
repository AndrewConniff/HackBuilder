"""Prompt a linked scenario agent to reconcile an actionable portal report after a reply."""

from __future__ import annotations

import json
import sys
import uuid
from pathlib import Path

from portal_status import ROOT, STAGES, scenario_state, state_directory, write_json
from scenario_catalog import valid_slug


def linked_scenario(root: Path, session_id: str) -> Path | None:
    try:
        session_id = str(uuid.UUID(session_id))
    except (ValueError, TypeError, AttributeError):
        return None
    scenarios = state_directory(root) / "scenarios"
    if not scenarios.is_dir():
        return None
    matches = []
    for path in scenarios.glob("*/chat-sessions.json"):
        if not valid_slug(path.parent.name):
            continue
        if scenario_state(root, path.parent.name).resolve() != path.parent.resolve():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        session = data.get("sessions", {}).get("scenario", {})
        if session.get("sdkSessionId") == session_id:
            matches.append(path.parent)
    if len(matches) > 1:
        raise ValueError("The editor session is linked to more than one scenario.")
    return matches[0] if matches else None


def actionable_report(status: dict) -> dict | None:
    priority = {"failed": 0, "blocked": 1, "waiting_for_user": 2}
    steps = status.get("steps", {})
    if not isinstance(steps, dict):
        raise ValueError("The portal status steps must be an object.")
    candidates = [
        {"stage": stage, **step}
        for stage, step in steps.items()
        if stage in STAGES and not stage.startswith("hack-") and isinstance(step, dict)
        and step.get("status") in priority
    ]
    if candidates:
        return min(candidates, key=lambda report: priority[report["status"]])
    if (status.get("status") in priority and status.get("stage") in STAGES
            and not status["stage"].startswith("hack-")):
        return status
    return None


def handle(root: Path, event: dict, kind: str) -> dict:
    cwd = event.get("cwd")
    if not isinstance(cwd, str) or not Path(cwd).is_absolute() or Path(cwd).resolve() != root.resolve():
        return {}
    session_id = event.get("sessionId")
    folder = linked_scenario(root, session_id)
    if folder is None:
        return {}
    marker = folder / f"progress-followup-{uuid.UUID(session_id)}.json"
    status_path = folder / "status.json"
    if kind == "prompt" or (kind == "tool" and not marker.exists()):
        if not status_path.is_file():
            return {}
        status = json.loads(status_path.read_text(encoding="utf-8"))
        report = actionable_report(status)
        if report is None:
            if kind == "prompt":
                marker.unlink(missing_ok=True)
            return {}
        if not isinstance(report.get("updatedAtUtc"), str):
            raise ValueError("The current portal status report is invalid.")
        write_json(marker, {
            "stage": report["stage"], "status": report["status"],
            "updatedAtUtc": report["updatedAtUtc"], "reminded": False,
        })
        if kind == "prompt":
            return {}
    if not marker.is_file() or not status_path.is_file():
        return {}
    pending = json.loads(marker.read_text(encoding="utf-8"))
    status = json.loads(status_path.read_text(encoding="utf-8"))
    step = status.get("steps", {}).get(pending.get("stage"))
    report = {"stage": pending["stage"], **step} if isinstance(step, dict) else status
    if any(pending.get(key) != report.get(key) for key in ("stage", "status", "updatedAtUtc")):
        return {}
    reminder = (
        f"The portal still shows the previous {pending['stage']} report as {pending['status']}. "
        "Reconcile it promptly using portal_status.py based on the actual user response and verified work. "
        "If the issue remains unresolved, report that truthfully; do not infer approval or success. "
        "Preserve any newer active stage and respect the user's instructions."
    )
    if kind == "tool" and not pending.get("reminded"):
        write_json(marker, {**pending, "reminded": True})
        return {"additionalContext": reminder}
    if kind == "stop" and not event.get("stop_hook_active", False):
        return {"decision": "block", "reason": reminder}
    return {}


def main() -> int:
    if len(sys.argv) != 2 or sys.argv[1] not in {"prompt", "tool", "stop"}:
        print("Expected prompt, tool or stop.", file=sys.stderr)
        return 1
    try:
        event = json.load(sys.stdin)
        if not isinstance(event, dict):
            raise ValueError("Hook input must be a JSON object.")
        print(json.dumps(handle(ROOT, event, sys.argv[1])))
        return 0
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"Portal progress hook failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
