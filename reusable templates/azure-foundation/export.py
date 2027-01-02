"""Compile canonical group-scoped Bicep for an explicit audience and run the existing resource policy checker."""

from __future__ import annotations

import argparse
import copy
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

PHASES = {
    "foundation": "main.bicep",
    "viewer": "viewer.bicep",
    "agents": "agents.bicep",
    "coach": "coach.bicep",
    "coach-agents": "coach-agents.bicep",
}
AUDIENCES = ("reference", "learner", "coach")


def select_audience(template: dict, audience: str, phase: str, *, include_project: bool = True,
                    learner_agent: str = "") -> dict:
    """Derive delivery tags and learner boundaries without maintaining a second infrastructure template."""
    if audience not in AUDIENCES or phase not in PHASES:
        raise ValueError("Select an explicit supported audience and phase.")
    if audience == "learner" and phase.startswith("coach"):
        raise ValueError("The coach template is the full solution and is never delivered to learners.")
    result = copy.deepcopy(template)
    if result.get("$schema") != "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#":
        raise ValueError("Only a self-contained resource-group-scoped compiled template is supported.")

    def visit(value: object, variables: dict) -> None:
        if isinstance(value, dict):
            if "$schema" in value and "resources" in value:
                variables = value.get("variables", {})
            if "tags" in value and audience != "reference":
                tags = value["tags"]
                if isinstance(tags, str):
                    match = re.fullmatch(r"\[variables\('([^']+)'\)\]", tags)
                    if not match or not isinstance(variables.get(match[1]), dict):
                        raise ValueError("Delivery tags must be literal objects or a literal tag-object variable.")
                    tags = variables[match[1]]
                if not isinstance(tags, dict):
                    raise ValueError("Delivery tag objects must be statically inspectable.")
                if "SecurityControl" in tags:
                    if tags["SecurityControl"] != "Ignore":
                        raise ValueError("Unexpected SecurityControl tag; export does not authorize policy changes.")
                    del tags["SecurityControl"]
            if "templateLink" in value:
                raise ValueError("Delivery exports must be self-contained, not externally linked templates.")
            for child in value.values():
                visit(child, variables)
        elif isinstance(value, list):
            for child in value:
                visit(child, variables)

    visit(result, result.get("variables", {}))
    if audience == "learner" and phase == "viewer":
        for name in ("foundryProjectEndpoint", "foundryAgentName"):
            result["parameters"][name]["defaultValue"] = ""
            result["parameters"][name]["allowedValues"] = [""]
    # Learners build their own agent, so a learner foundation can never receive a finished one. The one allowed
    # exception is the bare starter agent that the deploy step creates (no tools, no data, no instructions to speak of).
    if audience == "learner" and "foundryAgentName" in result.get("parameters", {}) and phase in ("foundation", "agents"):
        bare = learner_agent if phase == "foundation" and include_project else ""
        result["parameters"]["foundryAgentName"].update(defaultValue=bare, allowedValues=sorted({"", bare}))
    # Functions are learner-built resources (resource policy row 24), so a learner template never pre-deploys one.
    if audience == "learner":
        for name in ("includeEventFunction", "createEventSubscription"):
            if name in result.get("parameters", {}):
                result["parameters"][name].update(defaultValue=False, allowedValues=[False])
    if "includeProject" in result.get("parameters", {}):
        result["parameters"]["includeProject"]["defaultValue"] = include_project
    if audience != "reference":
        result.setdefault("metadata", {}).pop("_generator", None)
    result.setdefault("metadata", {})["fbcAudience"] = audience
    result["metadata"]["fbcPhase"] = phase
    return result


def export_template(
    audience: str, phase: str, output: Path, policy_checker: Path, *, include_project: bool = True
) -> None:
    """Compile and validate locally; never query Azure, capture parameter values or execute a deployment."""
    if output.exists():
        raise FileExistsError(f"Existing output is never replaced: {output}")
    if not output.parent.is_dir():
        raise NotADirectoryError(f"Create the output directory first: {output.parent}")
    if not policy_checker.is_file():
        raise FileNotFoundError(f"Canonical resource_policy.py is required: {policy_checker}")
    if phase not in PHASES or audience not in AUDIENCES or (audience == "learner" and phase.startswith("coach")):
        raise ValueError("Select a supported phase/audience; the coach template is never learner support.")
    compiler = shutil.which("bicep")
    if not compiler:
        candidate = Path.home() / ".azure" / "bin" / ("bicep.exe" if os.name == "nt" else "bicep")
        if not candidate.is_file():
            raise FileNotFoundError("An already installed Bicep compiler is required; nothing was installed.")
        compiler = str(candidate)
    source = Path(__file__).resolve().parent / "infra" / PHASES[phase]
    built = subprocess.run(
        [compiler, "build", str(source), "--stdout"],
        text=True,
        capture_output=True,
        check=True,
    )
    template = select_audience(json.loads(built.stdout), audience, phase, include_project=include_project)
    with output.open("x", encoding="utf-8") as writer:
        json.dump(template, writer, indent=2)
        writer.write("\n")
    try:
        command = [sys.executable, str(policy_checker), str(output)]
        if audience == "reference":
            command.append("--reference")
        subprocess.run(command, check=True)
    except BaseException:
        output.unlink()
        raise
    if built.stderr:
        print(built.stderr, file=sys.stderr, end="")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audience", required=True, choices=AUDIENCES)
    parser.add_argument("--phase", required=True, choices=PHASES)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--policy-checker", required=True, type=Path)
    parser.add_argument("--learners-create-project", action="store_true", help="Leave the Foundry project to learners.")
    args = parser.parse_args()
    export_template(
        args.audience,
        args.phase,
        args.output,
        args.policy_checker,
        include_project=not args.learners_create_project,
    )
    print(f"Schema-compiled and policy-prepared only: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
