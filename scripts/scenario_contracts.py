"""Check requirement provenance, the cross-agent lifecycle, the selected environment and readiness.

These checks are local and read-only. They never call Azure, install software or record approvals.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import check_prerequisites
import resource_policy

RECORD_FILE = "requirements-record.json"
LIFECYCLE_FILE = "lifecycle.json"
SOURCES = {"user", "policy", "builder-default", "derived"}
KINDS = {"requirement", "restriction", "decision", "default", "assumption"}
# Restrictive wording is only allowed when the user or the policy actually said it.
RESTRICTIVE = re.compile(
    r"\b(no public|private (endpoint|network|link|access)|must not|never|prohibit\w*|forbid\w*|disallow\w*"
    r"|only allow\w*|air[- ]gapped)\b", re.IGNORECASE,
)
DEPLOYMENT_STAGES = ("requirements", "architecture", "bicep", "application", "local-validation")
COMPLETION_STAGES = (*DEPLOYMENT_STAGES, "diagrams", "deployment", "live-validation")


def _object(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError(f"{label} cannot be read: {error}") from error
    if not isinstance(value, dict) or value.get("schemaVersion") != 1:
        raise ValueError(f"{label} needs schemaVersion 1.")
    return value


def _normalized(text: str) -> str:
    return " ".join(text.split()).casefold()


def validate_record(scenario: Path) -> list[dict]:
    """Require every requirement, restriction and decision to trace to its real source."""
    entries = _object(scenario / RECORD_FILE, RECORD_FILE).get("entries")
    if not isinstance(entries, list) or not entries:
        raise ValueError(f"{RECORD_FILE} needs a nonempty entries array.")
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("Each requirement record entry must be an object.")
        identifier, statement = entry.get("id"), entry.get("statement")
        if not isinstance(identifier, str) or not identifier or identifier in seen:
            raise ValueError("Each entry needs a unique id.")
        seen.add(identifier)
        if not isinstance(statement, str) or not statement.strip():
            raise ValueError(f"{identifier}: add the statement.")
        source, kind = entry.get("source"), entry.get("kind")
        if source not in SOURCES or kind not in KINDS:
            raise ValueError(f"{identifier}: source must be {sorted(SOURCES)} and kind {sorted(KINDS)}.")
        grounded = source in {"user", "policy"}
        if not grounded and (kind == "restriction" or entry.get("blocking") is True):
            raise ValueError(f"{identifier}: only user or policy sources can restrict or block; mark it a default.")
        if not grounded and RESTRICTIVE.search(statement):
            raise ValueError(
                f"{identifier}: restrictive wording needs a user quote or policy reference; do not invent limits."
            )
        evidence = entry.get("evidence")
        if source == "user":
            _check_quote(scenario, identifier, evidence)
        elif source == "policy" and not (isinstance(evidence, dict) and evidence.get("reference")):
            raise ValueError(f"{identifier}: cite the policy reference.")
        if kind == "decision" and not entry.get("rationale"):
            raise ValueError(f"{identifier}: record why the decision was made.")
    return entries


def _check_quote(scenario: Path, identifier: str, evidence: object) -> None:
    if not isinstance(evidence, dict) or not isinstance(evidence.get("quote"), str) or not evidence["quote"].strip():
        raise ValueError(f"{identifier}: quote the user's words in evidence.quote.")
    name = evidence.get("file")
    if name is None:
        if not evidence.get("conversation"):
            raise ValueError(f"{identifier}: name the input file or the conversation response being quoted.")
        return
    path = scenario / str(name)
    if not path.resolve().is_relative_to((scenario / "input").resolve()) or not path.is_file():
        raise ValueError(f"{identifier}: evidence.file must be an imported file under input/.")
    if _normalized(evidence["quote"]) not in _normalized(path.read_text(encoding="utf-8-sig", errors="replace")):
        raise ValueError(f"{identifier}: the quote is not in {name}.")


def validate_lifecycle(scenario: Path) -> list[str]:
    """Order producers before consumers and reject missing producers and first-run cycles."""
    contract = _object(scenario / LIFECYCLE_FILE, LIFECYCLE_FILE)
    steps = contract.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ValueError(f"{LIFECYCLE_FILE} needs a nonempty steps array.")
    producers: dict[str, str] = {name: "" for name in contract.get("inputs", [])}
    by_id: dict[str, dict] = {}
    for step in steps:
        if (not isinstance(step, dict) or not step.get("id") or not step.get("owner")
                or not isinstance(step.get("needs", []), list) or not isinstance(step.get("produces", []), list)):
            raise ValueError("Each lifecycle step needs id, owner, needs and produces.")
        if step["id"] in by_id:
            raise ValueError(f"Duplicate lifecycle step: {step['id']}")
        by_id[step["id"]] = step
        for item in step.get("produces", []):
            if item in producers:
                raise ValueError(f"'{item}' has more than one producer; each output needs one owner.")
            producers[item] = step["id"]
    for step in steps:
        for item in step.get("needs", []):
            if item not in producers:
                raise ValueError(f"Step {step['id']} needs '{item}', but no step or input produces it.")
    for setting, item in contract.get("settings", {}).items():
        if item not in producers:
            raise ValueError(f"App setting {setting} needs '{item}', but nothing produces it.")

    ordered: list[str] = []
    visiting: list[str] = []

    def visit(identifier: str) -> None:
        if identifier in ordered:
            return
        if identifier in visiting:
            cycle = visiting[visiting.index(identifier):] + [identifier]
            raise ValueError(f"First-run dependency cycle: {' -> '.join(cycle)}.")
        visiting.append(identifier)
        for item in by_id[identifier].get("needs", []):
            if producers[item]:
                visit(producers[item])
        visiting.pop()
        ordered.append(identifier)

    for step in steps:
        visit(step["id"])
    return ordered


def _blocker(check: str, evidence: str, owner: str, action: str) -> dict:
    return {"check": check, "evidence": evidence, "owner": owner, "userAction": action}


def bicep_compiler(environment: dict | None = None) -> str | None:
    found = shutil.which("bicep", path=(environment or os.environ).get("PATH", ""))
    if found:
        return found
    candidate = Path.home() / ".azure" / "bin" / ("bicep.exe" if os.name == "nt" else "bicep")
    return str(candidate) if candidate.is_file() else None


def preflight(root: Path) -> list[dict]:
    """Detect missing selected-environment dependencies before design work depends on them."""
    environment = check_prerequisites.execution_environment(root)
    venv = check_prerequisites.virtual_environment(root)
    interpreter = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    tools = [
        ("python-environment", interpreter.is_file(), f"Selected Python environment: {interpreter}",
         f"python -m venv \"{venv}\"; & \"{interpreter}\" -m pip install -r requirements.txt"),
        ("azure-cli", bool(shutil.which("az", path=environment.get("PATH", ""))), "Azure CLI on PATH",
         "winget install Microsoft.AzureCLI, then reopen the terminal."),
        ("bicep", bool(bicep_compiler(environment)), "Bicep compiler for the resource-policy scan",
         "az bicep install"),
        ("azd", bool(shutil.which("azd", path=environment.get("PATH", ""))), "Azure Developer CLI on PATH",
         "winget install Microsoft.Azd, then reopen the terminal."),
    ]
    return [
        {"id": name, "status": "passed" if ok else "missing", "detail": detail,
         **({} if ok else {"blocker": _blocker(name, f"Not found: {detail}", "operator", action)})}
        for name, ok, detail, action in tools
    ]


def scan(scenario: Path) -> dict:
    """Compile the reference Bicep and run the resource policy, or report the exact external blocker."""
    source = scenario / "infra" / "main.bicep"
    result = {"id": "policy-scan", "detail": "Compiled reference passes the resource policy."}
    if not source.is_file():
        return {**result, "status": "missing", "blocker": _blocker(
            "policy-scan", "infra/main.bicep does not exist.", "az-05-bicep", "None; the Bicep owner creates it.")}
    compiler = bicep_compiler()
    if not compiler:
        return {**result, "status": "missing", "blocker": _blocker(
            "policy-scan", "No Bicep compiler is installed.", "operator", "az bicep install")}
    built = subprocess.run([compiler, "build", str(source), "--stdout"], capture_output=True, text=True,
                           timeout=180, check=False)
    try:
        if built.returncode:
            raise ValueError(built.stderr.strip()[:600])
        resource_policy.validate_reference_template(json.loads(built.stdout))
    except ValueError as error:
        return {**result, "status": "failed", "blocker": _blocker(
            "policy-scan", str(error), "az-05-bicep", "None; the Bicep owner repairs it and reruns the scan.")}
    return {**result, "status": "passed"}


def readiness(scenario: Path, tasks: dict[str, dict], reviews: list[dict]) -> dict:
    """One evidence view: any missing, failed or stale mandatory check invalidates readiness."""
    checks, blockers = [], []
    for name, label, validator, owner in (
        ("requirements-record", "Requirement provenance", validate_record, "az-02-requirements"),
        ("lifecycle", "Lifecycle order", validate_lifecycle, "az-01-conductor"),
    ):
        file = RECORD_FILE if name == "requirements-record" else LIFECYCLE_FILE
        try:
            if not (scenario / file).is_file():
                checks.append({"id": name, "label": label, "status": "missing"})
                continue
            validator(scenario)
            checks.append({"id": name, "label": label, "status": "passed"})
        except ValueError as error:
            checks.append({"id": name, "label": label, "status": "failed"})
            blockers.append(_blocker(name, str(error), owner, "None; the owner repairs it."))
    for stage in COMPLETION_STAGES:
        task = tasks.get(stage, {})
        status = task.get("status", "pending")
        checks.append({"id": stage, "label": stage, "status": {
            "completed": "passed", "stale": "stale", "failed": "failed", "blocked": "failed",
        }.get(status, "missing")})
        if task.get("blocker"):
            blockers.append({"check": stage, **task["blocker"]})
        elif status in {"failed", "stale"}:
            blockers.append(_blocker(stage, task.get("summary", f"{stage} is {status}."),
                                     task.get("agent", "az-01-conductor"), "None; the owner repairs it."))
    for review in reviews:
        if review.get("status") == "stale":
            checks.append({"id": f"{review.get('kind')}-approval", "label": f"{review.get('kind')} approval",
                           "status": "stale"})
    gates = {}
    for name, required in (("deployment", ("requirements-record", "lifecycle", *DEPLOYMENT_STAGES)),
                           ("completion", ("requirements-record", "lifecycle", *COMPLETION_STAGES))):
        missing = [check["label"] for check in checks
                   if (check["id"] in required or check["status"] == "stale") and check["status"] != "passed"]
        gates[name] = {"ready": not missing, "missing": missing}
    return {"checks": checks, "blockers": blockers, **gates}
