"""Write display-only scenario progress for the local portal."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

from scenario_catalog import valid_slug

ROOT = Path(__file__).resolve().parents[1]
STAGES = (
    "requirements", "architecture", "diagrams", "bicep", "application", "local-validation",
    "deployment", "live-validation", "review", "hack-content", "hack-starter", "hack-coach", "hack-validation",
)
STATUSES = ("running", "pending", "waiting_for_user", "blocked", "completed", "failed", "handed_off")
DECISIONS = ("readiness-authorization", "deployment-authorization", "deployment-ready-authorization")
STAGE_PREREQUISITES = {
    "architecture": ("requirements",),
    "diagrams": ("requirements", "architecture"),
    "bicep": ("requirements", "architecture", "diagrams"),
    "application": ("requirements", "architecture", "diagrams"),
    "local-validation": ("requirements", "architecture", "diagrams", "bicep", "application"),
    "deployment": ("requirements", "architecture", "diagrams", "bicep", "application", "local-validation"),
    "live-validation": (
        "requirements", "architecture", "diagrams", "bicep", "application", "local-validation", "deployment",
    ),
    "hack-validation": ("hack-content", "hack-starter", "hack-coach"),
}


def state_directory(root: Path) -> Path:
    legacy = root / ".hackbuilder-portal"
    current = root / ".fbcbuilder-portal"
    return legacy if legacy.exists() and not current.exists() else current


def scenario_state(root: Path, slug: str) -> Path:
    if not valid_slug(slug):
        raise ValueError("Use a project slug of at most 40 lowercase letters, numbers and single hyphens.")
    path = state_directory(root) / "scenarios" / slug
    if not path.resolve().is_relative_to(state_directory(root).resolve()):
        raise ValueError("Scenario status must stay in the local portal state directory.")
    return path


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def report(root: Path, slug: str, stage: str, status: str, summary: str, *, preserve_current: bool = False,
           completed_stages: dict[str, str] | None = None, decision: str | None = None,
           next_action: str | None = None, independent_work: str | None = None) -> dict:
    if stage not in STAGES or status not in STATUSES:
        raise ValueError("Use a known stage and display status.")
    if status == "handed_off" and not stage.startswith("hack-"):
        raise ValueError("Use pending for unfinished reference work; handed_off is reserved for chat launches.")
    if not isinstance(summary, str) or not summary.strip() or len(summary) > 1200:
        raise ValueError("Summary must be 1-1200 characters; include no secrets.")
    for label, text in (("Next action", next_action), ("Independent work", independent_work)):
        if text is not None and (not isinstance(text, str) or not text.strip() or len(text) > 600):
            raise ValueError(f"{label} must be 1-600 characters; include no secrets.")
    if status == "pending" and next_action is None:
        raise ValueError("Pending work requires a next action and its owner.")
    details = {key: text.strip() for key, text in (("nextAction", next_action), ("independentWork", independent_work))
               if text is not None}
    if decision is not None and (decision not in DECISIONS or status != "waiting_for_user"
                                 or stage not in {"architecture", "local-validation", "deployment"}):
        raise ValueError("An authorization decision requires a waiting deployment-preparation stage.")
    if decision:
        stage = "deployment"
    completed_stages = completed_stages or {}
    if preserve_current and completed_stages:
        raise ValueError("Use either --preserve-current or --completed-stage, not both.")
    for completed_stage, completed_summary in completed_stages.items():
        if (completed_stage not in STAGES or completed_stage == stage or not isinstance(completed_summary, str)
                or not completed_summary.strip() or len(completed_summary) > 1200):
            raise ValueError("Each completed stage must be a different known stage with a 1-1200 character summary.")
    path = scenario_state(root, slug) / "status.json"
    previous = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if not isinstance(previous, dict):
        raise ValueError("The existing status report must be a JSON object.")
    if preserve_current:
        if (previous.get("stage") not in STAGES or previous.get("status") not in STATUSES
                or not isinstance(previous.get("summary"), str) or not previous["summary"].strip()
                or not isinstance(previous.get("updatedAtUtc"), str) or not previous["updatedAtUtc"].strip()):
            raise ValueError("A current status report is required before reconciling another stage.")
        if previous["stage"] == stage:
            raise ValueError("Use a normal report to update the current stage.")
    events = previous.get("events")
    if events is None:
        events = [{"id": uuid.uuid4().hex, "stage": key, **value}
                  for key, value in previous.get("steps", {}).items()]
    updated = datetime.now(timezone.utc).isoformat()
    current = ({key: previous[key] for key in (
                   "stage", "status", "summary", "updatedAtUtc", "decision", "nextAction", "independentWork")
                if key in previous}
               if preserve_current else {
                   "stage": stage, "status": status, "summary": summary.strip(), "updatedAtUtc": updated,
                   **({"decision": decision} if decision else {}),
                   **details,
               })
    completed = {name: {"status": "completed", "summary": text.strip(), "updatedAtUtc": updated}
                 for name, text in completed_stages.items()}
    value = {
        "schemaVersion": 1, "projectSlug": slug, **current,
        "steps": {**previous.get("steps", {}), **completed, stage: {
            "status": status, "summary": summary.strip(), "updatedAtUtc": updated,
            **({"decision": decision} if decision else {}),
            **details,
        }},
        "events": [*events, *[{"id": uuid.uuid4().hex, "stage": name, **details}
                              for name, details in completed.items()], {
            "id": uuid.uuid4().hex, "stage": stage, "status": status,
            "summary": summary.strip(), "updatedAtUtc": updated,
            **({"decision": decision} if decision else {}),
            **details,
        }][-100:],
    }
    write_json(path, value)
    return value


def prerequisite_conflicts(value: dict, stage: str, status: str) -> list[dict]:
    if status not in {"running", "completed"}:
        return []
    steps = value.get("steps", {})
    return [
        {"stage": earlier, "status": steps.get(earlier, {}).get("status", "not_reported")}
        for earlier in STAGE_PREREQUISITES.get(stage, ())
        if steps.get(earlier, {}).get("status") != "completed"
    ]


def needs_continuation(value: dict) -> bool:
    stage = value.get("stage")
    status = value.get("status")
    return (stage in STAGES and not stage.startswith("hack-")
            and (status in {"running", "pending", "handed_off", "blocked", "failed"}
                 or (status == "completed" and stage != "review")))


def reconciliation_notice(value: dict) -> str:
    stage = value.get("stage")
    status = value.get("status")
    earlier = [item["stage"] for item in prerequisite_conflicts(value, stage, status)]
    steps = value.get("steps", {})
    if stage == "deployment" and status in {"running", "waiting_for_user", "blocked", "failed", "completed"}:
        if status not in {"running", "completed"}:
            earlier = [name for name in STAGE_PREREQUISITES["deployment"]
                       if steps.get(name, {}).get("status") != "completed"]
        if steps.get("review", {}).get("status") == "waiting_for_user":
            earlier.append("review")
    if not earlier:
        return ""
    return ("Earlier milestone reports need review: " + ", ".join(earlier)
            + ". Without asking the user, verify actual evidence and user responses; "
            "update genuinely resolved stages with --preserve-current. "
            "Do not infer completion or approval from later activity. Do not start dependent work "
            "until its prerequisites are verified; report any operation already in progress truthfully.")


def design_sequence_notice(value: dict) -> str:
    if value.get("stage") not in {"bicep", "application"} or value.get("status") != "running":
        return ""
    steps = value.get("steps", {})
    pending = [stage for stage in ("architecture", "diagrams")
               if steps.get(stage, {}).get("status") != "completed"]
    if not pending:
        return ""
    return ("Design stages need attention before infrastructure or application changes: " + ", ".join(pending)
            + ". Pause dependent implementation, verify and report the completed architecture and design diagrams, "
            "then resume. Do not infer completion from implementation or artifact presence.")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("--status", choices=STATUSES, required=True)
    parser.add_argument("--summary", required=True)
    parser.add_argument("--decision", choices=DECISIONS,
                        help="Identify an actual pending readiness or deployment authorization request.")
    parser.add_argument("--next-action", help="Describe the next action and who owns it; include no secrets.")
    parser.add_argument("--independent-work", help="Describe remaining independent work or why none can continue.")
    parser.add_argument("--preserve-current", action="store_true",
                        help="Update an earlier stage without replacing the current progress report.")
    parser.add_argument("--completed-stage", action="append", default=[], metavar="STAGE=SUMMARY",
                        help="Also report a verified completed stage and its evidence summary; may be repeated.")
    args = parser.parse_args()
    try:
        completed_stages = {}
        for item in args.completed_stage:
            name, separator, summary = item.partition("=")
            if not separator or name in completed_stages:
                raise ValueError("Use --completed-stage STAGE=SUMMARY once per stage.")
            completed_stages[name] = summary
        value = report(ROOT, args.project, args.stage, args.status, args.summary,
                       preserve_current=args.preserve_current, completed_stages=completed_stages,
                       decision=args.decision, next_action=args.next_action, independent_work=args.independent_work)
        print(json.dumps(value))
        if args.decision and args.stage != "deployment":
            print("Authorization decisions are reported under Azure deployment.", file=sys.stderr)
        notice = reconciliation_notice(value)
        if notice:
            print(notice, file=sys.stderr)
        notice = design_sequence_notice(value)
        if notice:
            print(notice, file=sys.stderr)
        if value.get("status") == "pending" and needs_continuation(value):
            print("Work remains pending; reporting is not a handoff. Reconcile the latest user request, "
                  "then continue dependency-ready work within existing authority. If the request is complete "
                  "or a genuine boundary prevents continuation, explain the next action and its owner.",
                  file=sys.stderr)
        return 0
    except (OSError, ValueError, TypeError) as error:
        print(f"Status report failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
