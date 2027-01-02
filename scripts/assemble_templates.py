"""Copy selected reusable sources and map saved deployment outputs; never execute cloud operations."""

from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

ROOT = Path(__file__).resolve().parents[1]
TEMPLATES = ROOT / "reusable templates"
COMPONENTS = {
    "app": ("dotnet-hack-app", ""),
    "foundation": ("azure-foundation", ""),
    "agent-foundation": ("azure-foundation", ""),
    "data-loader": ("synthetic-data-loader", "tools/data-loader"),
    "smoke-tests": ("azure-smoke-tests", "tools/smoke-tests"),
    "diagrams": ("foundry-diagrams", "diagram-source"),
}
# Agent-only hacks deploy agents.bicep as the azd entry point, without the app foundation.
AGENT_FOUNDATION_FILES = {
    "azure.yaml": "azure.yaml",
    "infra/agents.bicep": "infra/main.bicep",
    "infra/coach-agents.bicep": "infra/coach.bicep",
    "infra/main.parameters.agents.json": "infra/main.parameters.json",
    "infra/blocked-regions.json": "infra/blocked-regions.json",
    "infra/default-model.json": "infra/default-model.json",
    "infra/foundry-project.bicep": "infra/foundry-project.bicep",
    "infra/modules/patterns.bicep": "infra/modules/patterns.bicep",
    "infra/modules/pattern-access.bicep": "infra/modules/pattern-access.bicep",
    "infra/modules/agent-state.bicep": "infra/modules/agent-state.bicep",
    "infra/modules/event-function.bicep": "infra/modules/event-function.bicep",
    "infra/modules/github-identity.bicep": "infra/modules/github-identity.bicep",
    "deploy/deploy_hack.py": "deploy/deploy_hack.py",
    "deploy/foundry_setup.py": "deploy/foundry_setup.py",
    "deploy/answer_check.py": "deploy/answer_check.py",
    "lifecycle.agents.json": "lifecycle.json",
}
HOSTED_SETTINGS = (
    "AZURE_CLIENT_ID",
    "APP_ACCOUNTS_BLOB_URI",
    "APP_SESSION_KEYS_BLOB_URI",
    "APP_DATA_CONTAINER_URI",
    "APPLICATIONINSIGHTS_CONNECTION_STRING",
)
OPTIONAL_SETTINGS = (
    "APP_FOUNDRY_PROJECT_ENDPOINT",
    "APP_FOUNDRY_AGENT_NAME",
    "APP_PUBLIC_URL",
    "APP_DISPLAY_NAME",
    "APP_QUEUE_URI",
)
SKIP_PARTS = {
    "bin",
    "obj",
    "node_modules",
    "App_Data",
    ".local",
    ".git",
    ".vs",
    "TestResults",
    "__pycache__",
}


def deployment_settings(source: Path | None) -> dict[str, str]:
    """Read only allowlisted non-secret settings from azd or ARM output JSON."""
    if source is None:
        return {}
    raw = json.loads(source.read_text(encoding="utf-8-sig"))
    if not isinstance(raw, dict):
        raise ValueError("Deployment outputs must be a JSON object.")
    if "properties" in raw and isinstance(raw["properties"], dict):
        raw = raw["properties"].get("outputs", raw)
    if "outputs" in raw:
        raw = raw["outputs"]
    if not isinstance(raw, dict):
        raise ValueError("Deployment outputs must contain an object.")
    values = {key: value.get("value") if isinstance(value, dict) else value for key, value in raw.items()}
    settings = {}
    for key in (*HOSTED_SETTINGS, *OPTIONAL_SETTINGS, "AZURE_STORAGE_BLOB_ENDPOINT"):
        if key in values:
            if key == "APP_QUEUE_URI" and values[key] == "":
                continue
            if not isinstance(values[key], str) or not values[key].strip():
                raise ValueError(f"{key} must be a non-empty string.")
            settings[key] = values[key]
    endpoint = settings.pop("AZURE_STORAGE_BLOB_ENDPOINT", None)
    if endpoint:
        uri = urlsplit(endpoint)
        if (
            uri.scheme != "https"
            or not uri.hostname
            or not uri.hostname.endswith(".blob.core.windows.net")
            or uri.username
            or uri.password
            or uri.query
            or uri.fragment
            or uri.path not in ("", "/")
            or uri.port not in (None, 443)
        ):
            raise ValueError("AZURE_STORAGE_BLOB_ENDPOINT must be a credential-free HTTPS Azure Blob endpoint.")
        for key, path in (
            ("APP_ACCOUNTS_BLOB_URI", "app-accounts/accounts.json"),
            ("APP_SESSION_KEYS_BLOB_URI", "app-session-keys/keys.xml"),
            ("APP_DATA_CONTAINER_URI", "scenario-data"),
        ):
            settings.setdefault(key, f"{endpoint.rstrip('/')}/{path}")
    if "AZURE_CLIENT_ID" in settings:
        UUID(settings["AZURE_CLIENT_ID"])
    if "APPLICATIONINSIGHTS_CONNECTION_STRING" in settings:
        fields = {}
        for field in settings["APPLICATIONINSIGHTS_CONNECTION_STRING"].rstrip(";").split(";"):
            key, separator, value = field.partition("=")
            if not separator or key in fields or key not in {
                "InstrumentationKey", "IngestionEndpoint", "LiveEndpoint", "ApplicationId"
            }:
                raise ValueError("Application Insights outputs must contain only non-secret routing metadata.")
            fields[key] = value
        UUID(fields.get("InstrumentationKey", ""))
        if "IngestionEndpoint" not in fields:
            raise ValueError("Application Insights routing metadata requires an actual IngestionEndpoint.")
        if "ApplicationId" in fields:
            UUID(fields["ApplicationId"])
        for key in ("IngestionEndpoint", "LiveEndpoint"):
            if key in fields:
                uri = urlsplit(fields[key])
                if (
                    uri.scheme != "https" or not uri.hostname or uri.username or uri.password
                    or uri.query or uri.fragment or uri.port not in (None, 443) or uri.path not in ("", "/")
                ):
                    raise ValueError("Application Insights routing endpoints must be credential-free HTTPS.")
    for key, value in settings.items():
        if key.endswith("_URI") or key.endswith("_URL") or key == "APP_FOUNDRY_PROJECT_ENDPOINT":
            uri = urlsplit(value)
            if uri.scheme != "https" or not uri.hostname or uri.username or uri.password or uri.query or uri.fragment:
                raise ValueError(f"{key} must be credential-free HTTPS without query strings.")
    has_endpoint = "APP_FOUNDRY_PROJECT_ENDPOINT" in settings
    has_name = "APP_FOUNDRY_AGENT_NAME" in settings
    if has_endpoint != has_name:
        raise ValueError("Supply both APP_FOUNDRY_PROJECT_ENDPOINT and APP_FOUNDRY_AGENT_NAME, or neither.")
    return settings


def _raise_walk_error(error: OSError) -> None:
    raise error


def selected_files(components: list[str]) -> list[tuple[Path, Path]]:
    """Select canonical source inputs, excluding state, dependencies and generated build output."""
    files = []
    for component in components:
        folder, destination = COMPONENTS[component]
        source = TEMPLATES / folder
        if not source.is_dir():
            raise FileNotFoundError(f"Canonical template folder is missing: {source}")
        for directory, folders, names in os.walk(source, onerror=_raise_walk_error):
            folder = Path(directory)
            folders[:] = sorted(
                name
                for name in folders
                if name not in SKIP_PARTS
                and not name.startswith(".private")
                and "wwwroot/lib/fluentui" not in (folder / name).relative_to(source).as_posix()
            )
            for name in sorted(names):
                file = folder / name
                relative = file.relative_to(source)
                if name.startswith((".env", "participant-access.", "coach-access.", "secrets.")):
                    continue
                if file.is_symlink():
                    raise ValueError(f"Template links are not copied: {file}")
                if component == "app" and relative.parts[0] not in {
                    "src",
                    "tests",
                    "client",
                    "scripts",
                    ".template.config",
                    "Dockerfile",
                    "NuGet.Config",
                    "package.json",
                    "package-lock.json",
                    ".gitignore",
                    ".dockerignore",
                    "README.md",
                }:
                    continue
                if component == "foundation" and relative in (
                    Path("README.md"), Path("lifecycle.agents.json"), Path("infra/coach-agents.bicep"),
                    Path("infra/main.parameters.agents.json"),
                ):
                    continue
                if component == "agent-foundation":
                    target = AGENT_FOUNDATION_FILES.get(relative.as_posix())
                    if target:
                        files.append((file, Path(target)))
                    continue
                if component == "foundation" and relative == Path("lifecycle.app.json"):
                    files.append((file, Path("lifecycle.json")))
                    continue
                files.append((file, Path(destination) / relative))
    return files


def assemble(
    workspace: Path,
    components: list[str],
    outputs: Path | None = None,
    *,
    plan: bool = False,
) -> dict:
    """Preflight every target before copying, preserving existing files and all approval boundaries."""
    workspace = workspace.resolve()
    if not components or len(set(components)) != len(components) or any(item not in COMPONENTS for item in components):
        raise ValueError("Select distinct supported components.")
    if outputs and "app" not in components:
        raise ValueError("Deployment output mapping requires the app component.")
    if not plan and not workspace.is_dir():
        raise NotADirectoryError("Create the scenario workspace before assembling templates.")
    settings = deployment_settings(outputs)
    files = selected_files(components)
    local_settings = Path("src/FbcHackApp.Web/.local/appsettings.json")
    generated = [Path("template-assembly.json")]
    if settings:
        generated.append(local_settings)
    targets = [relative for _, relative in files] + generated
    if len(targets) != len(set(targets)):
        raise ValueError("Selected components contain conflicting destination files.")
    for relative in targets:
        target = workspace / relative
        if not target.resolve().is_relative_to(workspace):
            raise ValueError(f"Destination escapes the workspace: {relative}")
        if target.exists() or target.is_symlink():
            raise FileExistsError(f"Existing files are never replaced: {target}")
        if any(
            parent.exists() and not parent.is_dir() for parent in target.parents if parent.is_relative_to(workspace)
        ):
            raise NotADirectoryError(f"A destination parent is not a directory: {relative}")
    summary = {
        "preparedOnly": True,
        "components": components,
        "fileCount": len(files),
        "missingHostedSettings": [key for key in HOSTED_SETTINGS if "app" in components and key not in settings],
        "agentSettings": "provided" if "APP_FOUNDRY_AGENT_NAME" in settings else "absent",
        "localSettings": str(local_settings) if settings else None,
    }
    if plan:
        return summary
    for source, relative in files:
        target = workspace / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if source.name == "coach-agents.bicep":
            # Agent-only workspaces install the agents template as main.bicep.
            with target.open("xb") as writer:
                writer.write(source.read_bytes().replace(b"'agents.bicep'", b"'main.bicep'"))
            continue
        with source.open("rb") as reader, target.open("xb") as writer:
            shutil.copyfileobj(reader, writer)
    if settings:
        target = workspace / local_settings
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf-8") as writer:
            json.dump(settings, writer, indent=2)
    with (workspace / "template-assembly.json").open("x", encoding="utf-8") as writer:
        json.dump(summary, writer, indent=2)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--components", nargs="+", choices=COMPONENTS, required=True)
    parser.add_argument("--deployment-outputs", type=Path)
    parser.add_argument(
        "--plan",
        action="store_true",
        help="Validate and print the selection without writing.",
    )
    args = parser.parse_args()
    print(
        json.dumps(
            assemble(args.workspace, args.components, args.deployment_outputs, plan=args.plan),
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
