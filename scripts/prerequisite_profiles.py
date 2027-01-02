"""Resolve shared and conditional prerequisites without running tools or accessing Azure."""

from __future__ import annotations

import json
from pathlib import Path

VERSION = 6
PURPOSES = ("builder", "deployment", "authoring", "validation", "diagrams", "m365", "publication", "full")
# Historical diagnostics still need profiles for services no longer allowed in new hacks.
SERVICE_REQUIREMENTS = {
    "foundry": "Foundry agents use the repository .NET application baseline.",
    "cosmos-db": "Application SDK via NuGet restore; no local database emulator is required.",
    "ai-search": "Application SDK via NuGet restore; no machine-wide search SDK is required.",
    "storage": "JSON/CSV Blob files via managed identity; no local emulator or scenario test requirement.",
    "sql": "Application client via NuGet restore; local SQL Server is not a baseline requirement.",
    "app-service": "Default .NET publish/zip path; Docker only for an explicitly containerized build.",
    "container-apps": "Reuse the shared viewer image or build remotely; local packaging is an explicit choice.",
    "functions": "Application packages via restore; Functions Core Tools only for an explicit local Functions host.",
    "key-vault": "Application SDK via NuGet restore and managed identity at runtime.",
    "managed-identity": "Runtime identity/RBAC validation is separate from local tooling.",
    "virtual-network": "Infrastructure through Azure CLI/Bicep; live network reachability is a separate check.",
    "api-management": "Infrastructure through Azure CLI/Bicep; live gateway tests are separate.",
    "service-bus": "Application SDK via NuGet restore; no local broker is required.",
    "monitor": "Application instrumentation through restore; live telemetry checks are separate.",
    "event-grid": "Application SDK via restore; real publishing/delivery checks are separate.",
    "automation": "Infrastructure through Azure CLI/Bicep; runbook dependencies need scenario-specific checks.",
    "container-registry": "Image builds use the selected build profile and explicit authorization.",
    "communication-email": "Application SDK via restore; sending mail needs explicit authorization.",
    "logic-apps": "Infrastructure through Azure CLI/Bicep; workflow connectors and permissions need validation.",
    "static-web-apps": "Infrastructure through Azure CLI/Bicep; offered in only a few regions.",
    "bot-service": "Infrastructure through Azure CLI/Bicep; channel tests are separate.",
    "signalr": "Application SDK via restore; live connection checks are separate.",
    "web-pubsub": "Application SDK via restore; live connection checks are separate.",
    "bing-grounding": "Foundry connection; live grounding checks are separate.",
    "playwright": "Workspace through Bicep; browser-automation checks are separate.",
}
STAGE_REQUIREMENTS = {
    "requirements": [],
    "architecture": [],
    "diagrams": [
        "python", "venv", "python-package:diagrams", "python-package:matplotlib",
        "python-package:pillow", "pip-health", "graphviz", "diagram-render",
    ],
    "bicep": ["python", "azure-cli", "bicep"],
    "application": [],
    "local-validation": ["python", "azure-cli", "bicep"],
    "deployment": ["azure-cli", "azd", "powershell"],
}


def system_plan() -> dict:
    """Return the minimum shared builder/deployment tools, not optional authoring tools."""
    return plan(["foundry"], purpose="builder")


def plan(
    services: object, build_mode: str = "auto", local_functions: bool = False, load_tests: bool = False,
    *, purpose: str = "authoring",
) -> dict:
    if (
        not isinstance(services, list) or not services
        or any(not isinstance(value, str) or value not in SERVICE_REQUIREMENTS for value in services)
        or len(services) != len(set(services))
    ):
        raise ValueError("Prerequisite services must be unique known catalog IDs.")
    if (build_mode not in {"auto", "local", "remote", "sdk"}
            or type(local_functions) is not bool or type(load_tests) is not bool):
        raise ValueError("Select auto, local, remote or sdk build mode and a boolean local Functions option.")
    if purpose not in PURPOSES:
        raise ValueError("Select a supported prerequisite purpose.")
    if purpose == "full":
        services = sorted(SERVICE_REQUIREMENTS)
        build_mode, local_functions, load_tests = "local", True, True
    selected = sorted(set(services) | {"foundry"})
    mode = "remote" if build_mode == "auto" else build_mode
    stages = {key: list(values) for key, values in STAGE_REQUIREMENTS.items()}
    if mode == "local":
        stages["deployment"].append("docker")
    elif mode == "sdk":
        stages["deployment"].append("dotnet")
    if local_functions:
        if "functions" not in selected:
            raise ValueError("A local Functions host requires the Functions service selection.")
        stages["local-validation"].append("functions-core-tools")
    if load_tests:
        stages["local-validation"].append("k6")
    deployment = ["python", "azure-cli", "bicep", "azd", "powershell"]
    if purpose == "builder":
        stages = {"requirements": ["python", "git"], "deployment": deployment}
    elif purpose == "deployment":
        stages = {"deployment": deployment + (["docker"] if mode == "local" else ["dotnet"] if mode == "sdk" else [])}
    elif purpose == "validation":
        stages = {key: stages["bicep"][:] for key in ("bicep", "local-validation")}
    elif purpose == "diagrams":
        stages = {"diagrams": stages["diagrams"]}
    elif purpose == "m365":
        stages = {"application": ["python", "venv", "python-package:openpyxl", "python-package:cryptography", "node"]}
    elif purpose == "publication":
        stages = {"deployment": ["python", "git", "gh"]}
    elif purpose == "full":
        stages["local-validation"] += [
            "nuget-https", "node", "gh", "dotnet", "venv", "python-package:checkov", "checkov-cli", "pip-health",
        ]
    return {
        "version": VERSION, "purpose": purpose, "services": selected, "buildMode": mode,
        "localFunctions": local_functions,
        "loadTests": load_tests,
        "stages": stages,
        "checkLocations": {
            "source": "Selected authoring/validation environment; reuse unchanged source-bound evidence.",
            "application": (
                "Authorized remote image build" if mode == "remote" else "Explicitly selected packaging environment"
            ),
            "azure": "Authorized Azure deployment and live acceptance; never local emulation.",
            "optional": "Local Docker, Functions host, load tools and feed diagnostics only when selected.",
        },
        "serviceNotes": [{"id": value, "detail": SERVICE_REQUIREMENTS[value]} for value in selected],
        "conditions": [
            "Recheck after architecture changes services, build mode or local-host requirements.",
            "Remote builds require an explicitly chosen design and separate Azure authorization; "
            "never a failure fallback.",
            "The sdk mode requires an explicitly selected .NET SDK container build; "
            "verify the actual archive and publishing path without a container engine.",
            "Restore/build runs once on the selected packaging host; scenario acceptance runs after deployment.",
            "Actual restore/build validates package access; full diagnostics additionally probe NuGet HTTPS.",
            "Local emulators, browser automation and other new design-specific tools "
            "require explicit additional checks.",
        ],
    }


def effective_services(root: Path, request: dict, slug: str) -> list[str]:
    selected = request.get("services", ["foundry"])
    plan(selected)
    manifest = root / "generated-scenarios" / slug / "scenario-manifest.json"
    if manifest.is_file():
        value = json.loads(manifest.read_text(encoding="utf-8"))
        if not isinstance(value, dict):
            raise ValueError("Scenario manifest must be an object with reviewed services.")
        additions = value.get("services")
        plan(additions)
        selected = sorted(set(selected) | set(additions))
    return selected


def requires_load_tests(root: Path, slug: str) -> bool:
    manifest = root / "generated-scenarios" / slug / "scenario-manifest.json"
    if not manifest.is_file():
        return False
    value = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Scenario manifest must be an object.")
    tools = value.get("validationTools", [])
    if not isinstance(tools, list) or any(not isinstance(tool, str) for tool in tools):
        raise ValueError("Manifest validationTools must be a list of tool names.")
    return "k6" in tools


def stage_failures(report: dict, stage: str) -> list[dict]:
    if not isinstance(report, dict) or not {"services", "buildMode", "localFunctions", "checks"} <= report.keys():
        raise ValueError("Prerequisite report is missing its scope or check results.")
    profile = plan(
        report["services"], report["buildMode"], report["localFunctions"], report.get("loadTests", False),
        purpose=report.get("purpose", "authoring"),
    )
    if stage not in profile["stages"]:
        raise ValueError(f"The {profile['purpose']} prerequisite profile does not cover stage {stage}.")
    checks = report["checks"]
    if (
        not isinstance(checks, list)
        or any(not isinstance(item, dict) or not isinstance(item.get("id"), str)
               or type(item.get("ok")) is not bool for item in checks)
        or len({item["id"] for item in checks}) != len(checks)
    ):
        raise ValueError("Invalid prerequisite check results.")
    by_id = {item["id"]: item for item in checks}
    return [
        by_id.get(identifier, {"id": identifier, "ok": False, "detail": "Required check has no result."})
        for identifier in profile["stages"].get(stage, [])
        if identifier not in by_id or not by_id[identifier]["ok"]
    ]
