"""Finish a hack deployment in one command: data, agent, app image, sign-in accounts and app.

    python deploy\\deploy_hack.py --resource-group <group>

Run after the foundation template has deployed (azd runs it automatically as the postprovision hook).
Standard library only; needs the signed-in Azure CLI and, for the app, the .NET 10 SDK.
Safe to rerun: data is refreshed, existing agents and accounts are kept.

Later data in data\\challenge-NN is loaded with --challenge N (learners), or with everything else via
--all-challenges (the coach's full solution).
"""

from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import foundry_setup
from foundry_setup import az

ROOT = Path(__file__).resolve().parents[1]
IMAGE_REPOSITORY = "hack-app"
HOOK_PHASE = "FBC_HOOK_PHASE"


def challenge_folders(root: Path) -> list[tuple[int, Path]]:
    """Data introduced later, in data\\challenge-NN."""
    found = [(int(match[1]), path) for path in sorted((root / "data").glob("challenge-*"))
             if path.is_dir() and (match := re.fullmatch(r"challenge-0?(\d+)", path.name))]
    return [(number, path) for number, path in found if number]


def upload_challenge(account: str, number: int, folder: Path) -> None:
    """Later data sits under its own prefix, so it never overwrites the starting data."""
    files = [path for path in sorted(folder.rglob("*")) if path.is_file() and path.suffix.lower() != ".ps1"]
    for path in files:
        retry_access("storage", "blob", "upload", "--account-name", account, "--container-name", "scenario-data",
                     "--name", f"challenge-{number:02d}/{path.relative_to(folder).as_posix()}",
                     "--file", str(path), "--auth-mode", "login", "--overwrite", "true", "--no-progress",
                     "-o", "none")
    print(f"Loaded {len(files)} challenge {number} files into {account}/scenario-data.")


def load_challenge(root: Path, group: str, number: int, agent_name: str = "") -> None:
    folder = dict(challenge_folders(root)).get(number)
    if not folder:
        raise RuntimeError(f"No data is introduced in challenge {number}.")
    spec_path = root / "hack-spec.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig")) if spec_path.is_file() else {}
    outputs, _ = foundation(group)
    upload_challenge(outputs["azure_storage_account_name"], number, folder)
    endpoint = outputs.get("app_foundry_project_endpoint")
    name = agent_name or (spec.get("agent") or {}).get("name") or "hack-agent"
    if endpoint and not foundry_setup.add_files(endpoint, name, folder, f"challenge-{number:02d}-"):
        print(f"No agent named {name} with file search yet; add the files from {folder} to your agent's "
              "knowledge, or rerun with -AgentName.")


def outputs_of(deployment: dict) -> dict:
    values = (deployment.get("properties") or {}).get("outputs") or {}
    return {name.lower(): item.get("value") for name, item in values.items()}


def foundation(group: str) -> tuple[dict, dict]:
    """The newest successful foundation deployment in the group supplies outputs and parameters."""
    deployments = json.loads(az("deployment", "group", "list", "-g", group, "-o", "json") or "[]")
    found = [item for item in deployments
             if item.get("properties", {}).get("provisioningState") == "Succeeded"
             and outputs_of(item).get("azure_storage_account_name")]
    if not found:
        raise RuntimeError(f"Deploy the foundation template to {group} first.")
    latest = max(found, key=lambda item: item["properties"].get("timestamp", ""))
    parameters = {name: item["value"] for name, item in (latest["properties"].get("parameters") or {}).items()
                  if "value" in item}
    return outputs_of(latest), parameters


def retry_access(*args: str, attempts: int = 10) -> str:
    for attempt in range(1, attempts + 1):
        try:
            return az(*args)
        except RuntimeError as error:
            denied = any(text in str(error) for text in
                         ("AuthorizationPermissionMismatch", "AuthorizationFailure", "permission", "403"))
            if not denied or attempt == attempts:
                raise
            print(f"Waiting for the new role assignments, attempt {attempt} of {attempts}...")
            time.sleep(30)
    return ""


def upload_data(account: str, data: Path) -> None:
    if not data.is_dir():
        print("No participant data folder; skipping upload.")
        return
    retry_access("storage", "blob", "upload-batch", "--account-name", account, "--destination", "scenario-data",
                 "--source", str(data), "--auth-mode", "login", "--overwrite", "true", "--no-progress", "-o", "none")
    print(f"Uploaded participant data to {account}/scenario-data.")


def build_image(root: Path, registry: str) -> str:
    """Build in Azure Container Registry, so no local Docker is needed."""
    ignore = root / ".dockerignore"
    if not ignore.exists() and (root / "dockerignore.txt").is_file():
        shutil.copyfile(root / "dockerignore.txt", ignore)
    tag = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d%H%M%S")
    print("Building the app image in Azure (a few minutes)...")
    retry_access("acr", "build", "--registry", registry, "--image", f"{IMAGE_REPOSITORY}:{tag}",
                 "--file", str(root / "Dockerfile"), str(root), "--no-logs", "-o", "none")
    digest = az("acr", "repository", "show", "--name", registry, "--image", f"{IMAGE_REPOSITORY}:{tag}",
                "--query", "digest", "-o", "tsv")
    if not digest.startswith("sha256:"):
        raise RuntimeError("The registry did not return an image digest.")
    return digest.removeprefix("sha256:")


def initialize_accounts(root: Path, outputs: dict, app_url: str) -> None:
    account = outputs["azure_storage_account_name"]
    present = retry_access("storage", "blob", "exists", "--account-name", account, "--container-name",
                           "app-accounts", "--name", "accounts.json", "--auth-mode", "login",
                           "--query", "exists", "-o", "tsv")
    if present.lower() == "true":
        print("Kept the existing app sign-in accounts.")
        return
    dotnet = shutil.which("dotnet")
    if not dotnet:
        raise RuntimeError("Install the .NET 10 SDK, then rerun to create the app sign-in accounts.")
    private = root / ".private" / f"access-{datetime.datetime.now():%Y%m%d%H%M%S}"
    private.parent.mkdir(exist_ok=True)
    environment = {**os.environ, "ASPNETCORE_ENVIRONMENT": "Production",
                   "APP_ACCOUNTS_BLOB_URI": outputs["app_accounts_blob_uri"],
                   "APP_PRIVATE_DIRECTORY": str(private), "APP_PUBLIC_URL": app_url}
    subprocess.run([dotnet, "run", "--project", str(root / "src" / "FbcHackApp.Web"), "--",
                    "--initialize-accounts"], cwd=root, env=environment, check=True)
    print(f"Sign-in guides: {private} (keep coach-access.md with coaches).")


def app_url(outputs: dict) -> str:
    domain = az("resource", "show", "--ids", outputs["azure_container_apps_environment_id"],
                "--query", "properties.defaultDomain", "-o", "tsv")
    suffix = outputs["azure_storage_account_name"].removeprefix("st")
    return f"https://app-{suffix}.{domain}"


def azd(root: Path, *args: str, environment: dict | None = None) -> str:
    executable = shutil.which("azd")
    if not executable:
        raise RuntimeError("Install the Azure Developer CLI (azd) to roll out the app.")
    result = subprocess.run([executable, *args], cwd=root, env=environment or os.environ, text=True,
                            capture_output=True, check=False)
    if result.returncode:
        output = "\n".join(part for part in (result.stderr, result.stdout) if part).strip()
        # A trailing "update available" banner must not hide the real failure.
        errors = [line for line in output.splitlines() if "ERROR" in line or "error:" in line.lower()]
        raise RuntimeError(f"azd {' '.join(args[:2])} failed: " + ("\n".join(errors) or output)[-1500:])
    return result.stdout.strip()


def redeploy(group: str, template: Path, parameters: dict) -> dict:
    """Skillable delivery only: the portable ARM export has no azd project to roll out through."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "parameters.json"
        path.write_text(json.dumps({
            "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentParameters.json#",
            "contentVersion": "1.0.0.0",
            "parameters": {name: {"value": value} for name, value in parameters.items()},
        }), encoding="utf-8")
        result = az("deployment", "group", "create", "-g", group, "--name", "hack-app", "--template-file",
                    str(template), "--parameters", f"@{path}", "-o", "json")
    return outputs_of(json.loads(result))


def roll_out_app(root: Path, group: str, parameters: dict, values: dict[str, str]) -> str:
    """Publish the app with the reviewed infrastructure that is in this folder.

    A delivered package carries azuredeploy.json and is redeployed directly. An FBC reference, coach or event
    folder carries Bicep and azd: direct template deployment is not allowed there, so the image goes into the azd
    environment and a second `azd provision` rolls the app out.
    """
    template = root / "azuredeploy.json"
    if template.is_file():
        return redeploy(group, template, parameters).get("app_public_url", "")
    for name, value in values.items():
        azd(root, "env", "set", name, value)
    # The nested provision would otherwise rerun this hook and rebuild the image.
    azd(root, "provision", "--no-prompt", environment={**os.environ, HOOK_PHASE: "rollout"})
    return azd(root, "env", "get-value", "APP_PUBLIC_URL")


def run(root: Path, group: str, *, skip_app: bool = False, skip_agent: bool = False,
        all_challenges: bool = False) -> dict:
    spec_path = root / "hack-spec.json"
    spec = json.loads(spec_path.read_text(encoding="utf-8-sig")) if spec_path.is_file() else {}
    outputs, parameters = foundation(group)
    data = root / "data" / "participant"
    upload_data(outputs["azure_storage_account_name"], data)
    folders = [("", data)]
    # The coach gets everything up front; learners load each challenge's data when it calls for it.
    if all_challenges:
        for number, folder in challenge_folders(root):
            upload_challenge(outputs["azure_storage_account_name"], number, folder)
            folders.append((f"challenge-{number:02d}-", folder))
    result = {"agent": "", "appUrl": ""}
    agent = spec.get("agent") or {}
    endpoint = outputs.get("app_foundry_project_endpoint")
    # Learner packages carry no instructions: building the agent is their challenge.
    if agent.get("instructions") and endpoint and not skip_agent:
        result["agent"] = foundry_setup.setup(
            endpoint, outputs["azure_foundry_model_deployment_name"], agent, folders)
    if skip_app or not (root / "Dockerfile").is_file() or "azure_container_registry_name" not in outputs:
        return result
    digest = build_image(root, outputs["azure_container_registry_name"])
    url = app_url(outputs)
    initialize_accounts(root, outputs, url)
    title = spec.get("title", parameters.get("displayName", ""))
    agent_name = result["agent"] or parameters.get("foundryAgentName", "")
    parameters.update(imageDigest=digest, imageRepository=IMAGE_REPOSITORY, displayName=title,
                      foundryAgentName=agent_name)
    result["appUrl"] = roll_out_app(root, group, parameters, {
        "FBC_IMAGE_DIGEST": digest,
        "FBC_IMAGE_REPOSITORY": IMAGE_REPOSITORY,
        "FBC_DISPLAY_NAME": title,
        "FBC_AGENT_NAME": agent_name,
    }) or url
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--resource-group", default=os.environ.get("AZURE_RESOURCE_GROUP", ""))
    parser.add_argument("--subscription", default=os.environ.get("AZURE_SUBSCRIPTION_ID", ""))
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--skip-app", action="store_true")
    parser.add_argument("--skip-agent", action="store_true")
    parser.add_argument("--all-challenges", action="store_true", help="Coach: also load every later challenge's data.")
    parser.add_argument("--challenge", type=int, help="Only load the data this challenge introduces.")
    parser.add_argument("--agent", default="", help="With --challenge: the agent that should search the new data.")
    args = parser.parse_args()
    if os.environ.get(HOOK_PHASE) == "rollout":
        print("App rollout provision: data, agent and image are already done; nothing to do.")
        return 0
    try:
        if not args.resource_group:
            raise RuntimeError("Pass --resource-group (azd sets AZURE_RESOURCE_GROUP automatically).")
        if args.subscription:
            foundry_setup.SUBSCRIPTION = args.subscription
        if args.challenge is not None:
            load_challenge(args.root.resolve(), args.resource_group, args.challenge, args.agent)
            return 0
        result = run(args.root.resolve(), args.resource_group, skip_app=args.skip_app, skip_agent=args.skip_agent,
                     all_challenges=args.all_challenges)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        print(f"Deployment stopped: {error}", file=sys.stderr)
        return 1
    if result["agent"]:
        print(f"Agent: {result['agent']}")
    if result["appUrl"]:
        print(f"App: {result['appUrl']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
