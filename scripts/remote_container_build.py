"""Prepare or execute the reviewed ACR image build; never provision resources or roll out the app."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import agent_workflow

ROOT = Path(__file__).resolve().parents[1]


def build(root: Path, slug: str, execute: bool = False) -> dict:
    review = (
        agent_workflow.check_decision(root, slug, "deployment") if execute
        else agent_workflow.current_review(root, slug, "deployment")
    )
    details = review["details"]
    if "externalAgentVersionUpdate" in details or "retainedImage" in details:
        raise ValueError("An external agent-version review cannot plan or submit an image build or source upload.")
    if "reusedBuild" in details or "continuedBuild" in details:
        raise ValueError("A reuse-only or continuation review cannot schedule or plan another image build.")
    scope = agent_workflow.remote_build_scope(details)
    if not re.fullmatch(r"[a-zA-Z0-9]{5,50}", scope["registry"]):
        raise ValueError("Review a valid ACR registry name.")
    if not re.fullmatch(r"[a-z0-9][a-z0-9._/-]*:[A-Za-z0-9_][A-Za-z0-9_.-]{0,127}", scope["image"]):
        raise ValueError("Review a repository:tag image, not a credential, URL or untagged image.")
    scenario = agent_workflow.folder(root, slug)
    for name in ("Dockerfile", ".dockerignore", "NuGet.Config"):
        if not (scenario / name).is_file():
            raise ValueError(f"Missing reviewed remote-build input: {name}")
    command = [
        "az", "acr", "build", "--subscription", details["subscriptionId"],
        "--resource-group", details["resourceGroup"], "--registry", scope["registry"],
        "--image", scope["image"], "--file", "Dockerfile", "--target", "runtime",
        "--platform", "linux/amd64", "--timeout", "1800", ".",
    ]
    evidence = {
        "status": "planned", "registry": scope["registry"], "image": scope["image"],
        "reviewFingerprint": review["fingerprint"], "command": command, "exitCode": None,
        "sourceFingerprint": agent_workflow.digest(agent_workflow.hashes(scenario, agent_workflow.REMOTE_BUILD_INPUTS)),
    }
    if execute:
        executable = shutil.which("az")
        if not executable:
            raise ValueError("Azure CLI is unavailable on the selected deployment host.")
        command[0] = executable
        result = subprocess.run(command, cwd=scenario, timeout=1860, check=False)
        if result.returncode:
            raise ValueError(f"Remote build failed with exit code {result.returncode}; do not roll out the app.")
        if evidence["sourceFingerprint"] != agent_workflow.digest(
            agent_workflow.hashes(scenario, agent_workflow.REMOTE_BUILD_INPUTS)
        ):
            raise ValueError("Source changed during the remote build; inspect the run and rebuild before app rollout.")
        evidence.update(status="passed", exitCode=0, checkedAtUtc=agent_workflow.hack_workflow.utc_now())
    return evidence


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("--execute", action="store_true", help="Requires the existing exact deployment-scope approval.")
    parser.add_argument("--output", type=Path, help="Optional new evidence file; never overwrites existing evidence.")
    args = parser.parse_args()
    try:
        if args.output and (args.output.exists() or not args.output.parent.is_dir()):
            raise ValueError("Choose a new evidence file in an existing directory before executing a build.")
        evidence = build(ROOT, args.slug, args.execute)
        value = json.dumps(evidence, indent=2)
        if args.output:
            with args.output.open("x", encoding="utf-8") as stream:
                stream.write(value + "\n")
        else:
            print(value)
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        print(f"Remote build failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
