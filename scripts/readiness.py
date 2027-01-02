"""One quick scan to approve a scenario: environment, resource policy, evidence and blockers.

    python scripts\\readiness.py <slug>                 # ready to deploy?
    python scripts\\readiness.py <slug> --completion    # reference complete?
    python scripts\\readiness.py <slug> --no-scan       # skip compiling Bicep

Read-only. It never approves, deploys or calls Azure.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import agent_workflow
import scenario_contracts

ROOT = Path(__file__).resolve().parents[1]


def evaluate(root: Path, slug: str, completion: bool, run_scan: bool) -> dict:
    overview = agent_workflow.overview(root, slug)
    if not overview["initialized"]:
        raise ValueError(f"Initialize the workflow first: python scripts\\agent_workflow.py {slug} init")
    gate = overview["readiness"]["completion" if completion else "deployment"]
    preflight = scenario_contracts.preflight(root)
    scan = scenario_contracts.scan(agent_workflow.folder(root, slug)) if run_scan else None
    blockers = list(overview["readiness"]["blockers"])
    blockers += [item["blocker"] for item in [*preflight, *([scan] if scan else [])] if "blocker" in item]
    missing = list(gate["missing"])
    if scan and scan["status"] != "passed":
        missing.append("policy-scan")
    return {"ready": not missing, "gate": "completion" if completion else "deployment", "missing": missing,
            "preflight": preflight, "scan": scan, "blockers": blockers,
            "checks": overview["readiness"]["checks"]}


def summarize(report: dict) -> str:
    lines = [f"{'READY' if report['ready'] else 'NOT READY'} for {report['gate']}."]
    if report["missing"]:
        lines.append("Missing: " + ", ".join(report["missing"]))
    for item in [*report["preflight"], *([report["scan"]] if report["scan"] else [])]:
        lines.append(f"  [{item['status']}] {item['id']}: {item['detail']}")
    for blocker in report["blockers"]:
        lines.append(f"  BLOCKER {blocker['check']} | owner: {blocker['owner']} | action: {blocker['userAction']}\n"
                     f"      evidence: {blocker['evidence']}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project")
    parser.add_argument("--completion", action="store_true")
    parser.add_argument("--no-scan", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    try:
        report = evaluate(ROOT, args.project, args.completion, not args.no_scan)
    except (OSError, ValueError, TypeError) as error:
        print(f"Readiness check stopped: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2) if args.json else summarize(report))
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
