"""Record scenario review and reject missing or stale hack-authoring approval."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlparse

import skillable_delivery
import resource_policy
from deployment_observations import pending_checks

STATE_FILE = "workflow-state.json"
REQUIRED_CHECKS = {"deployment", "modelInference", "agentInvocation", "applicationChat", "negativeCase"}
HISTORICAL_ATTESTATION = "historical-user-attestation"
ARM_REFERENCE_FILE = "reference-deployment.json"
REQUIRED_FILES = (
    "00-region-availability.json",
    "01-requirements.md",
    "02-architecture-assessment.md",
    "03-architect-diagram.png",
    "04-runtime-diagram.png",
    "azure.yaml",
    "infra/main.bicep",
    "06-deployment-summary.md",
    "scenario-validation.json",
    "demoguide/demoguide.md",
)
EXCLUDED_DIRECTORIES = {
    "packages",
    "packages-draft",
    ".git",
    ".azure",
    ".venv",
    "venv",
    "bin",
    "obj",
    "__pycache__",
    ".ruff_cache",
    ".pytest_cache",
    "node_modules",
}
EXCLUDED_ROOT_FILES = {
    "scenario-manifest.json",
    "build-sheet.json",
    STATE_FILE,
    "README.md",
    "08-hack-package-contract.md",
    "09-hack-event-manifest.json",
    "nextsteps.MD",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def read_object(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.name} must contain a JSON object.")
    return value


def arm_reference_template(root: Path) -> Path:
    descriptor_path = root / ARM_REFERENCE_FILE
    if descriptor_path.resolve() != root.resolve() / ARM_REFERENCE_FILE:
        raise ValueError("The reference deployment descriptor must not be a link.")
    descriptor = read_object(descriptor_path)
    if (set(descriptor) != {"schemaVersion", "kind", "template"}
            or type(descriptor["schemaVersion"]) is not int
            or descriptor["schemaVersion"] != 1 or descriptor["kind"] != "arm-template"):
        raise ValueError("The ARM reference deployment descriptor has an unsupported format.")
    name = descriptor["template"]
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError("The ARM reference template must use a relative, forward-slash path.")
    relative = PurePosixPath(name)
    if (relative.is_absolute() or relative.as_posix() != name
            or any(part in {".", ".."} or part.startswith(".")
                   or part.casefold() in {item.casefold() for item in EXCLUDED_DIRECTORIES}
                   for part in relative.parts)
            or relative.suffix.lower() != ".json"
            or (len(relative.parts) == 1
                and relative.name.casefold() in {item.casefold() for item in EXCLUDED_ROOT_FILES})):
        raise ValueError("The ARM reference template must be an included, non-hidden JSON file inside the reference.")
    path = root.joinpath(*relative.parts)
    if path.resolve() != root.resolve().joinpath(*relative.parts):
        raise ValueError("The ARM reference template must not traverse links.")
    if not path.is_file() or path.stat().st_size == 0:
        raise ValueError(f"Missing or empty ARM reference template: {name}")
    return path


def validate_reference(root: Path) -> None:
    arm_descriptor = root / ARM_REFERENCE_FILE
    arm_mode = arm_descriptor.exists() or arm_descriptor.is_symlink()
    for name in REQUIRED_FILES:
        if arm_mode and name in {"azure.yaml", "infra/main.bicep"}:
            continue
        path = root / name
        if not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"Missing or empty reference artifact: {name}")
    if arm_mode:
        template = read_object(arm_reference_template(root))
        if not template.get("resources"):
            raise ValueError("The ARM reference template must declare at least one resource.")
        skillable_delivery.validate_template(template)
    agents_only = (root / "hack-spec.json").is_file() and not (root / "Dockerfile").is_file()
    if not agents_only and (not (root / "src").is_dir() or not any((root / "src").rglob("*.csproj"))):
        raise ValueError("The reference must include the real application under src.")
    evidence = read_object(root / "scenario-validation.json")
    evidence_type = evidence.get("evidenceType", "runtime-validation")
    if evidence_type == HISTORICAL_ATTESTATION:
        attestation = evidence.get("attestation")
        if (
            evidence.get("status") != "user-attested"
            or not isinstance(attestation, dict)
            or attestation.get("successfulDeployment") is not True
            or attestation.get("fullScenarioWorked") is not True
            or attestation.get("resourceState") != "deleted"
            or attestation.get("source") != "explicit-user-statement"
            or not isinstance(attestation.get("statement"), str)
            or not attestation["statement"].strip()
            or not isinstance(attestation.get("unavailableReason"), str)
            or not attestation["unavailableReason"].strip()
            or evidence.get("applicationUrl") is not None
            or evidence.get("checkedAtUtc") is not None
            or evidence.get("checks") != {}
        ):
            raise ValueError("Historical evidence requires an explicit, complete user attestation, not passed checks.")
        recorded_at = attestation.get("recordedAtUtc")
        if not isinstance(recorded_at, str):
            raise ValueError("Historical attestation must record when the user statement was captured.")
        if datetime.fromisoformat(recorded_at.replace("Z", "+00:00")).utcoffset() is None:
            raise ValueError("Historical attestation timestamp must include a timezone.")
        return
    if evidence_type != "runtime-validation":
        raise ValueError("Unsupported scenario evidence type.")
    if evidence.get("status") != "passed":
        raise ValueError("Live scenario validation has not passed.")
    deferred = pending_checks(evidence.get("deferredChecks", []), functional_acceptance=True)
    checks = evidence.get("checks")
    required = REQUIRED_CHECKS - {"applicationChat"} if agents_only else REQUIRED_CHECKS
    if not isinstance(checks, dict) or not required.issubset(checks):
        raise ValueError("Live validation is missing required checks.")
    if any(item["name"] in checks for item in deferred):
        raise ValueError("Pending observations must not also be reported as boolean acceptance checks.")
    if any(value is not True for value in checks.values()):
        raise ValueError("Every supplied live acceptance check must be true.")
    if not agents_only:
        url = urlparse(evidence.get("applicationUrl") or "")
        if url.scheme != "https" or not url.hostname:
            raise ValueError("Live validation must name a deployed HTTPS application URL.")
    checked_at = evidence.get("checkedAtUtc")
    if not isinstance(checked_at, str):
        raise ValueError("Live validation must include checkedAtUtc.")
    timestamp = datetime.fromisoformat(checked_at.replace("Z", "+00:00"))
    if timestamp.utcoffset() is None:
        raise ValueError("checkedAtUtc must include a timezone.")


def reference_fingerprint(root: Path) -> str:
    digest = hashlib.sha256()
    files = []
    for directory, children, names in os.walk(root):
        children[:] = sorted(name for name in children if name not in EXCLUDED_DIRECTORIES)
        for name in sorted(names):
            path = Path(directory) / name
            if path.parent == root and name in EXCLUDED_ROOT_FILES:
                continue
            if name == ".env" or name.startswith(".env."):
                continue
            files.append(path)
    for path in sorted(files):
        relative = path.relative_to(root).as_posix().encode("utf-8")
        digest.update(relative + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def save_state(root: Path, state: dict) -> None:
    (root / STATE_FILE).write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")


def snapshot(root: Path) -> dict:
    validate_reference(root)
    state = {
        "schemaVersion": 1,
        "phase": "scenario-review",
        "scenarioStatus": "ready-for-review",
        "referenceFingerprint": reference_fingerprint(root),
        "reviewRequestedAtUtc": utc_now(),
        "approval": None,
        "evidenceType": read_object(root / "scenario-validation.json").get("evidenceType", "runtime-validation"),
    }
    save_state(root, state)
    return state


def attest_history(root: Path, message: str, unavailable_reason: str) -> None:
    if not message.strip() or not unavailable_reason.strip():
        raise ValueError("An explicit user statement and reason historical evidence is unavailable are required.")
    path = root / "scenario-validation.json"
    if path.exists():
        raise ValueError("Scenario evidence already exists. Do not overwrite runtime evidence with an attestation.")
    evidence = {
        "schemaVersion": 1,
        "evidenceType": HISTORICAL_ATTESTATION,
        "status": "user-attested",
        "checkedAtUtc": None,
        "applicationUrl": None,
        "checks": {},
        "attestation": {
            "source": "explicit-user-statement",
            "statement": message.strip(),
            "recordedAtUtc": utc_now(),
            "successfulDeployment": True,
            "fullScenarioWorked": True,
            "resourceState": "deleted",
            "unavailableReason": unavailable_reason.strip(),
        },
        "limitations": [
            "Historical deployment is reported by the user, not independently verified by this assistant.",
            "Deployment time, endpoint, subscription details and granular test results are unavailable.",
            "No per-check success, live endpoint, subscription capacity or current deployability is inferred.",
            "Future deployment requires fresh target verification, consent and recorded runtime acceptance.",
        ],
    }
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(evidence, indent=2) + "\n")


def current_review(root: Path) -> dict:
    validate_reference(root)
    state = read_object(root / STATE_FILE)
    if state.get("schemaVersion") != 1 or state.get("scenarioStatus") != "ready-for-review":
        raise ValueError("A validated scenario review snapshot is required.")
    if state.get("referenceFingerprint") != reference_fingerprint(root):
        raise ValueError("Reference changed: revalidate, snapshot, review and obtain new user approval.")
    return state


def record_decision(root: Path, message: str, decision: str) -> dict:
    if decision not in {"approved", "rejected"}:
        raise ValueError("Review decision must be approved or rejected.")
    if not message.strip():
        raise ValueError("The explicit user response is required.")
    state = current_review(root)
    state["approval"] = {
        "decision": decision,
        "message": message.strip(),
        "recordedAtUtc": utc_now(),
        "referenceFingerprint": state["referenceFingerprint"],
    }
    state["phase"] = "hack-authoring" if decision == "approved" else "scenario-revision"
    save_state(root, state)
    return state


def check_approval(root: Path) -> dict:
    state = current_review(root)
    approval = state.get("approval")
    if not isinstance(approval, dict) or approval.get("decision") != "approved":
        raise ValueError("Explicit user approval of this scenario review is required before hack authoring.")
    if (
        state.get("phase") != "hack-authoring"
        or approval.get("referenceFingerprint") != state["referenceFingerprint"]
        or not isinstance(approval.get("message"), str)
        or not approval["message"].strip()
        or not approval.get("recordedAtUtc")
    ):
        raise ValueError("Approval is incomplete or does not match the current reviewed reference.")
    return state


PACKAGE_CHECKS = {
    "coach-bicep-build", "participant-bicep-build", "package-boundaries",
    "skillable", "release-archives", "skillable-arm-learner", "skillable-arm-reference", "skillable-delivery",
}


def package_fingerprint(root: Path) -> str:
    digest = hashlib.sha256()
    paths = [root / name for name in ("08-hack-package-contract.md", "nextsteps.MD", "09-hack-event-manifest.json")]
    packages = root / "packages"
    for directory, children, names in os.walk(packages):
        children[:] = sorted(name for name in children if name not in EXCLUDED_DIRECTORIES)
        for name in sorted(names):
            path = Path(directory) / name
            if path == packages / "validation" / "composition-status.json":
                continue
            paths.append(path)
    for path in sorted(paths):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def record_packages(root: Path) -> dict:
    approval = check_approval(root)
    evidence = read_object(root / "packages" / "validation" / "local-checks.json")
    checks = evidence.get("checks")
    if (
        evidence.get("allCommandsPassed") is not True
        or not isinstance(checks, list)
        or any(not isinstance(item, dict) or type(item.get("exitCode")) is not int
               or item["exitCode"] != 0 for item in checks)
        or not PACKAGE_CHECKS.issubset({item.get("name") for item in checks})
    ):
        raise ValueError("Package validation must include successful required commands.")
    for name in ("coach", "participant", "hack", "coach-guide"):
        if not (root / "packages" / name).is_dir():
            raise ValueError(f"Missing package: {name}")
    delivery_repository = root / "packages" / skillable_delivery.DELIVERY_FOLDER
    repository_fingerprint = skillable_delivery.repository_fingerprint(delivery_repository)
    policy_fingerprint = resource_policy.policy_fingerprint()
    skillable_delivery.validate_delivery(root / "packages")
    if (repository_fingerprint != skillable_delivery.repository_fingerprint(delivery_repository)
            or policy_fingerprint != resource_policy.policy_fingerprint()):
        raise ValueError("Skillable repository or resource policy changed during validation; retry validation.")
    record_path = delivery_repository / skillable_delivery.VALIDATION_RECORD
    if record_path.exists():
        previous = read_object(record_path)
        if previous.get("schemaVersion") != 1 or previous.get("kind") != "fbc-skillable-local-validation":
            raise ValueError(f"Cannot replace an unrecognized validation record: {record_path}")
    checked_at = utc_now()
    validation_record = {
        "schemaVersion": 1,
        "kind": "fbc-skillable-local-validation",
        "recordedAtUtc": checked_at,
        "repositoryFingerprint": repository_fingerprint,
        "resourcePolicyFingerprint": policy_fingerprint,
        "verifiedAtRecording": ["skillable-delivery"],
        "reportedPassedChecks": sorted(PACKAGE_CHECKS),
        "limitations": [
            "Check results are recorded from local package evidence; this file is not authenticated.",
            "Other reported checks are not independently verified or bound to the repository fingerprint.",
            "Automated checks do not prove complete security or public-content review.",
            "This record does not establish Azure deployment, runtime behavior, or Skillable import.",
        ],
    }
    temporary_record = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=delivery_repository, prefix="fbc-validation-", suffix=".tmp", delete=False
        ) as stream:
            temporary_record = Path(stream.name)
            stream.write(json.dumps(validation_record, indent=2) + "\n")
        temporary_record.replace(record_path)
    finally:
        if temporary_record is not None:
            temporary_record.unlink(missing_ok=True)
    result = {
        "schemaVersion": 2,
        "status": "packages_validated",
        "checkedAtUtc": checked_at,
        "referenceFingerprint": approval["referenceFingerprint"],
        "packageFingerprint": package_fingerprint(root),
        "resourcePolicyFingerprint": policy_fingerprint,
        "eventDeployed": False,
        "skillableRepository": delivery_repository.relative_to(root).as_posix(),
    }
    path = root / "packages" / "validation" / "composition-status.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
    return result


def current_packages(root: Path) -> dict:
    approval = check_approval(root)
    result = read_object(root / "packages" / "validation" / "composition-status.json")
    if (
        result.get("schemaVersion") != 2
        or result.get("status") != "packages_validated"
        or result.get("referenceFingerprint") != approval["referenceFingerprint"]
        or result.get("packageFingerprint") != package_fingerprint(root)
        or result.get("resourcePolicyFingerprint") != resource_policy.policy_fingerprint()
        or result.get("eventDeployed") is not False
    ):
        raise ValueError("Package validation is stale or incomplete. Revalidate and record packages again.")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command", choices=("snapshot", "approve", "reject", "check-approval", "attest-history", "record-packages"),
    )
    parser.add_argument("scenario", type=Path)
    parser.add_argument("--message", default="")
    parser.add_argument("--unavailable-reason", default="")
    args = parser.parse_args()
    root = args.scenario.resolve()
    try:
        if args.command == "record-packages":
            record_packages(root)
        elif args.command == "attest-history":
            attest_history(root, args.message, args.unavailable_reason)
        elif args.command == "snapshot":
            snapshot(root)
        elif args.command in {"approve", "reject"}:
            record_decision(root, args.message, "approved" if args.command == "approve" else "rejected")
        else:
            check_approval(root)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(1, f"Workflow blocked: {error}\n")
    print(f"{args.command}: passed for {root.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
