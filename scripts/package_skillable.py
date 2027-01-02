"""Build the Skillable repository from an approved scenario, then validate it.

    python scripts\\package_skillable.py <slug>

Needs the authored learner (packages\\hack) and coach (packages\\coach-guide) instructions. Compiles
main.bicep for learners and coach.bicep (the full solution) for the coach, adds the deploy scripts, data and app
source, and keeps the agent instructions, tests and expected answers in Coach Assets only. Never replaces
existing asset folders.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import hack_spec
import seed_data
import skillable_delivery as delivery
from hack_workflow import check_approval

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "reusable templates" / "azure-foundation" / "export.py"
APP_FILES = ("Dockerfile", "NuGet.Config", "package.json", "package-lock.json", "scripts/build-client.mjs")
APP_FOLDERS = ("src", "client")
SKIP = {"bin", "obj", "node_modules", "app_data", ".local", ".private", "__pycache__", "testresults"}

INITIALIZE = """<#
.SYNOPSIS
    Loads data, creates the agent when supplied, and publishes the app after the template deploys.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][guid]$SubscriptionId,
    [Parameter(Mandatory = $true)][string]$ResourceGroup
)
$ErrorActionPreference = 'Stop'
if (-not (Get-Command -Name python -ErrorAction SilentlyContinue)) { throw 'Python 3.11 or later is required.' }
$deploy = Join-Path -Path $PSScriptRoot -ChildPath 'deploy/deploy_hack.py'
& python $deploy --subscription "$SubscriptionId" --resource-group $ResourceGroup
if ($LASTEXITCODE -ne 0) { throw 'Initialization failed; fix the reported problem and rerun Initialize.ps1.' }
"""


PICTURE_DECLARATION = ("Pictures in the app are AI-generated illustrations (Microsoft 365 Copilot). They show no real "
                       "people, companies or places. The scenario and data are synthetic.")
AI_NOTICE = Path("src") / "FbcHackApp.Web" / "wwwroot" / "images" / "scenario" / "AI-GENERATED.txt"


def picture_declaration(scenario: Path) -> str:
    """The declaration for READMEs, only when the scenario's pictures are AI-generated (the build step decides)."""
    return f"\n## About the pictures\n\n{PICTURE_DECLARATION}\n" if (scenario / AI_NOTICE).is_file() else ""


def export_module():
    spec = importlib.util.spec_from_file_location("fbc_export", EXPORT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compile_bicep(source: Path) -> dict:
    compiler = shutil.which("bicep")
    if not compiler:
        candidate = Path.home() / ".azure" / "bin" / ("bicep.exe" if os.name == "nt" else "bicep")
        if not candidate.is_file():
            raise ValueError("The Bicep compiler is required (az bicep install).")
        compiler = str(candidate)
    built = subprocess.run([compiler, "build", str(source), "--stdout"], capture_output=True, text=True,
                           encoding="utf-8", check=False)
    if built.returncode:
        raise ValueError(f"Bicep compilation failed: {built.stderr.strip()[-800:]}")
    return json.loads(built.stdout)


def tree(source: Path, destination: str) -> dict[str, Path]:
    files = {}
    for path in sorted(source.rglob("*")) if source.is_dir() else []:
        relative = path.relative_to(source)
        posix = relative.as_posix()
        if (not path.is_file() or not path.stat().st_size or "wwwroot/lib/" in posix
                or any(part.lower() in SKIP or part.startswith(".") for part in relative.parts)
                or not delivery.safe_relative(posix)):
            continue
        files[f"{destination}/{posix}"] = path
    return files


def learner_source(scenario: Path, audience: str) -> Path:
    """Learners get the minimum starter when one was composed (it can differ from the reference: no coach page)."""
    starter = scenario / "packages" / "participant"
    return starter if audience != "coach" and (starter / "infra" / "main.bicep").is_file() else scenario


LEARNER_VARIANTS = ROOT / "reusable templates" / "dotnet-hack-app" / "learner-variants"
CLIENT_FILE = "src/FbcHackApp.Web/Services/FoundryAgentClient.cs"


def payload(scenario: Path, audience: str, spec: dict | None = None) -> dict[str, Path]:
    """Files copied into one audience's assets; answers only ever reach the coach."""
    source = learner_source(scenario, audience)
    files = tree(source / "data" / "participant", "data/participant")
    if not files:
        raise ValueError("No participant data; run scripts\\seed_data.py first.")
    for number, folder in hack_spec.challenge_folders(source):
        if not (folder / seed_data.UPLOAD_SCRIPT).is_file():
            raise ValueError(f"Challenge {number} data has no upload script; run scripts\\seed_data.py first.")
        files.update(tree(folder, f"data/{folder.name}"))
    if (source / "Dockerfile").is_file():
        for folder in APP_FOLDERS:
            files.update(tree(source / folder, folder))
        files.update({name: source / name for name in APP_FILES if (source / name).is_file()})
        if (source / ".dockerignore").is_file():
            files["dockerignore.txt"] = source / ".dockerignore"
    if audience != "coach" and spec and hack_spec.learner_connects(spec) == "code":
        if CLIENT_FILE not in files:
            raise ValueError("learnerConnects is code, but the app has no Foundry client to replace.")
        files[CLIENT_FILE] = LEARNER_VARIANTS / "FoundryAgentClient.cs.txt"
    deploy = EXPORT.parent / "deploy"
    names = ["deploy_hack.py", "foundry_setup.py"] + (["answer_check.py"] if audience == "coach" else [])
    files.update({f"deploy/{name}": deploy / name for name in names})
    if audience == "coach":
        files.update(tree(scenario / "data" / "heldback", "data/heldback"))
        expected = scenario / seed_data.EXPECTED_FILE
        if not expected.is_file():
            raise ValueError("Expected results are missing; run scripts\\seed_data.py first.")
        files[seed_data.EXPECTED_FILE] = expected
    return files


def audience_spec(spec: dict, audience: str) -> dict:
    """Learners never receive the coach agent or its tests. With learnerStarts agent they get the bare starter agent."""
    if audience == "coach":
        return spec
    starts = hack_spec.learner_starts(spec)
    agent = {"name": spec.get("agent", {}).get("name", "hack-agent")}
    if starts == "agent":
        agent.update(hack_spec.BARE_AGENT)
    return {key: spec[key] for key in ("schemaVersion", "title", "industry", "summary", "data", "learnerPrompts")
            if key in spec} | {"learnerStarts": starts, "learnerConnects": hack_spec.learner_connects(spec),
                               "agent": agent}


def provided_at_start(spec: dict) -> str:
    """What a learner starts with, in plain words. Derived from learnerStarts and learnerConnects so the pages cannot drift."""
    starts, connects = hack_spec.learner_starts(spec), hack_spec.learner_connects(spec)
    name = spec.get("agent", {}).get("name", "hack-agent")
    settings = "`APP_FOUNDRY_PROJECT_ENDPOINT` and `APP_FOUNDRY_AGENT_NAME` (the project endpoint and agent name; no key)"
    lines = ["A Microsoft Foundry account with a chat model deployed."]
    if starts == "agent":
        lines += [f"A Foundry project with a starter agent named `{name}`. It is a plain helpful assistant: no instructions "
                  "beyond that, no tools, no web search and no data. It answers from general knowledge only.",
                  "Your data in Azure Storage (container `scenario-data`). The agent is not connected to it or to any other "
                  "resource; connecting them is yours to do."]
    elif starts == "project":
        lines += ["A Foundry project with no agent. You create the agent.",
                  "Your data in Azure Storage (container `scenario-data`), not connected to anything."]
    else:
        lines += ["No project and no agent. You create both on the account.",
                  "Your data in Azure Storage (container `scenario-data`), not connected to anything."]
    if connects == "code" and starts == "agent":
        lines.append("The app is deployed with your agent's endpoint and name, and its managed identity can call your "
                     "project. The call itself is not written: you finish `FoundryAgentClient.AskAsync` and rerun "
                     "`Initialize.ps1` to rebuild the app.")
    elif connects == "code":
        lines.append(f"The app is deployed and its managed identity can call your project, but it is not connected. "
                     f"You write the call in `FoundryAgentClient.AskAsync`, set {settings} on the app, and rerun "
                     "`Initialize.ps1` to rebuild it.")
    elif starts == "agent":
        lines.append("The app is already connected to the starter agent. Its Agent page sends your question with the "
                     "records you choose, so a teammate can check the agent's answer against the data.")
    else:
        lines.append(f"The app is ready to connect: once your agent exists, set {settings} on the app (Container Apps, "
                     "environment variables). Its managed identity can already call your project. The Agent page then sends "
                     "your question with the records you choose, so a teammate can check the answer against the data.")
    return "\n".join(f"- {line}" for line in lines)


def initialize_script(audience: str) -> str:
    """The coach loads every challenge's data up front; learners load later data when a challenge asks."""
    return INITIALIZE.replace("$ResourceGroup\nif", "$ResourceGroup --all-challenges\nif") \
        if audience == "coach" else INITIALIZE


def readme(title: str, audience: str, has_app: bool, challenges: list[int], spec: dict | None = None) -> str:
    group = "Solution_Group" if audience == "coach" else "Starter_Group01"
    needs = "Azure CLI (signed in), Python 3.11 or later" + (" and the .NET 10 SDK" if has_app else "")
    text = (f"# {title}: {'coach' if audience == 'coach' else 'challenger'} deployment\n\n"
            f"Requires {needs}. From this folder:\n\n```powershell\n"
            f".\\Deploy.ps1 -SubscriptionId '<subscription-id>' -ResourceGroup '{group}' -Region '<region>'\n```\n\n"
            "Deploy.ps1 creates the resources, then Initialize.ps1 uploads the data"
            + (", builds and publishes the app and prints its sign-in guide." if has_app else ".")
            + " Rerun it after fixing any reported problem.\n")
    if challenges and audience == "coach":
        text += "\nEvery challenge's data is already loaded here.\n"
    elif challenges:
        text += "\n## Later data\n\nLoad each set only when its challenge asks:\n\n```powershell\n" + "".join(
            f".\\data\\challenge-{number:02d}\\Upload-Data.ps1 -ResourceGroup '{group}'\n"
            for number in challenges) + "```\n"
    if audience != "coach" and has_app and spec:
        text += f"\n## What is provided at the start\n\n{provided_at_start(spec)}\n"
    if audience == "coach":
        text += ("\nCoach only: check the agent against expected answers with\n"
                 "`python deploy\\answer_check.py --endpoint <project endpoint>`.\n")
    return text


def template_for(scenario: Path, export, spec: dict, audience: str) -> dict:
    """Learners get main.bicep; the coach gets coach.bicep, the full finished solution."""
    if audience == "coach":
        source = scenario / "infra" / "coach.bicep"
        if not source.is_file():
            raise ValueError("infra\\coach.bicep is missing; every hack needs its own coach template.")
        return export.select_audience(compile_bicep(source), "coach", "coach")
    main = compile_bicep(learner_source(scenario, audience) / "infra" / "main.bicep")
    phase = "foundation" if "imageDigest" in main.get("parameters", {}) else "agents"
    starts = hack_spec.learner_starts(spec)
    agent = spec.get("agent", {}).get("name", "hack-agent") if starts == "agent" else ""
    return export.select_audience(main, "learner", phase, include_project=starts != "account", learner_agent=agent)


def audience_parts(scenario: Path, audience: str, spec: dict, template: dict | None = None) -> dict[str, dict]:
    """One audience's asset files grouped by what they come from, so a draft can rebuild only what changed.

    Values are a file to copy or the text to write. Without a compiled template the template part is left out.
    """
    files = payload(scenario, audience, spec)
    challenges = [number for number, _ in hack_spec.challenge_folders(scenario)]
    parts: dict[str, dict] = {"template": {}, "scripts": {}, "data": {}, "app": {}, "spec": {}, "readme": {}}
    if template is not None:
        parts["template"][delivery.TEMPLATE_NAME] = json.dumps(template, indent=2) + "\n"
    parts["scripts"].update({"Deploy.ps1": delivery.DEPLOY_SCRIPT.read_text(encoding="utf-8-sig"),
                             "Initialize.ps1": initialize_script(audience)})
    parts["readme"]["README.md"] = readme(spec["title"], audience, "Dockerfile" in files, challenges, spec)
    parts["spec"]["hack-spec.json"] = json.dumps(audience_spec(spec, audience), indent=2, ensure_ascii=False) + "\n"
    for name, source in files.items():
        group = "data" if name.startswith("data/") or name == seed_data.EXPECTED_FILE else (
            "scripts" if name.startswith("deploy/") else "app")
        parts[group][name] = source
    return parts


def required_files(parts: dict[str, dict]) -> list[str]:
    names = {name for group in parts.values() for name in group} | {delivery.TEMPLATE_NAME}
    return sorted(names)


def manifest_text(audience: str, parts: dict[str, dict]) -> str:
    return json.dumps({"schemaVersion": 1, "audience": audience, "requiredFiles": required_files(parts)}, indent=2) + "\n"


def write_files(folder: Path, files: dict) -> None:
    for name, source in files.items():
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(source, Path):
            shutil.copyfile(source, target)
        else:
            target.write_text(source, encoding="utf-8")


def write_audience(scenario: Path, folder: Path, audience: str, spec: dict, template: dict) -> None:
    parts = audience_parts(scenario, audience, spec, template)
    for files in parts.values():
        write_files(folder, files)
    (folder / "deployment-manifest.json").write_text(manifest_text(audience, parts), encoding="utf-8")


def package(scenario: Path) -> Path:
    check_approval(scenario)
    spec = hack_spec.load(scenario)
    packages = scenario / "packages"
    delivery.instruction_sources(packages)
    repository = packages / delivery.DELIVERY_FOLDER
    folders = {audience: repository / delivery.AUDIENCES[audience][0] for audience in delivery.AUDIENCES}
    existing = [folder.name for folder in folders.values() if folder.exists()]
    if existing:
        raise FileExistsError(f"Existing asset folders are never replaced: {', '.join(existing)}")
    export = export_module()
    templates = {audience: template_for(scenario, export, spec, audience) for audience in folders}
    for audience, folder in folders.items():
        folder.mkdir(parents=True)
        write_audience(scenario, folder, audience, spec, templates[audience])
    root_readme = repository / "README.md"
    if not root_readme.exists():
        root_readme.write_text(
            f"# {spec['title']}\n\n{spec.get('summary', '')}\n\n"
            "- Learners: `Challenger Instructions` and `Challenger Assets`\n"
            "- Coaches: `Coach Instructions` and `Coach Assets` (answers; keep away from learners)\n"
            + picture_declaration(scenario),
            encoding="utf-8")
    return delivery.build_delivery(packages)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project")
    args = parser.parse_args()
    try:
        scenario = ROOT / "generated-scenarios" / args.project
        if not scenario.is_dir():
            raise ValueError(f"No scenario workspace named {args.project}.")
        repository = package(scenario.resolve())
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        print(f"Packaging stopped: {error}", file=sys.stderr)
        return 1
    print(f"Skillable repository built and validated: {repository}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
