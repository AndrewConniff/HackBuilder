"""Catch known deployment defects before the deployment review is presented.

    python scripts\\predeploy_check.py <slug> [--azd-preview] [--json]

Local only by default: compile the reference Bicep, run the resource policy and the known-issues register, and scan
the scenario for defects that cost approval rounds before (direct template deployment from an azd hook, ACR-hostile
Dockerfile lines, Windows ownership calls, a Foundry account without publicNetworkAccess, a project identity that
cannot write agent files). `--azd-preview` also runs `azd provision --preview --no-prompt`, but only when the planned
resource group already exists, because azd can offer to create a missing group and that is a write.
Exit code 1 means fix these before presenting the review.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import known_issues
import package_skillable

ROOT = Path(__file__).resolve().parents[1]
BLOB_CONTRIBUTOR = "ba92f5b4-2d11-453d-a403-e96b0029c9fe"
FOUNDRY_ACCOUNT = "microsoft.cognitiveservices/accounts"


def static_findings(scenario: Path) -> list[str]:
    """Scan source files for defects that already failed a real deployment."""
    found = []
    is_azd_folder = (scenario / "azure.yaml").is_file() and not (scenario / "azuredeploy.json").is_file()
    for script in sorted((scenario / "deploy").glob("*.py")) if (scenario / "deploy").is_dir() else []:
        text = script.read_text(encoding="utf-8", errors="replace")
        direct = re.search(r"\"deployment\",\s*\"(group|sub)\",\s*\"create\"", text)
        if is_azd_folder and direct and "azuredeploy.json" not in text:
            found.append(f"{script.name}: an azd folder must not deploy templates directly; roll out with "
                         "azd env set and a second azd provision (see known issue azd-hook-direct-template-deployment).")
    dockerfile = scenario / "Dockerfile"
    if dockerfile.is_file() and re.search(r"^FROM\s+--platform", dockerfile.read_text(encoding="utf-8"),
                                          re.MULTILINE | re.IGNORECASE):
        found.append("Dockerfile: ACR Tasks cannot parse FROM --platform (known issue acr-build-from-platform).")
    for source in (scenario / "src").rglob("*.cs") if (scenario / "src").is_dir() else []:
        if "SetOwner(" in source.read_text(encoding="utf-8", errors="replace"):
            found.append(f"{source.name}: DirectorySecurity.SetOwner fails on Entra-joined Windows hosts; "
                         "use the access rule alone.")
    return found


def compiled_findings(template: dict) -> list[str]:
    """Check the compiled reference template for the defects that only surface at rollout."""
    found = []
    resources = [item for scope in known_issues.scopes(template) for item in scope.values()]
    accounts = [item for item in resources if str(item.get("type", "")).lower() == FOUNDRY_ACCOUNT
                and item.get("kind") == "AIServices"]
    for item in accounts:
        if "publicNetworkAccess" not in (item.get("properties") or {}):
            found.append("Foundry account has no publicNetworkAccess; a later rollout is rejected with "
                         "'PublicNetworkAccess is required' (known issue foundry-public-network-access).")
    has_project = any(str(item.get("type", "")).lower() == f"{FOUNDRY_ACCOUNT}/projects" for item in resources)
    if has_project and BLOB_CONTRIBUTOR not in json.dumps(template):
        found.append("A Foundry project exists but no Storage Blob Data Contributor is assigned; agent file upload "
                     "returns 403 (known issue foundry-agent-file-storage-role).")
    return found


def run(command: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)


def azd_preview(scenario: Path) -> list[str]:
    """Read-only what-if, and only against a resource group that already exists."""
    azd, az = shutil.which("azd"), shutil.which("az")
    if not azd or not az:
        return ["azd preview skipped: azd and az are required."]
    values = run([azd, "env", "get-values"], scenario).stdout
    group = re.search(r'^AZURE_RESOURCE_GROUP="?([^"\r\n]+)"?', values, re.MULTILINE)
    if not group:
        return ["azd preview skipped: AZURE_RESOURCE_GROUP is not set in the azd environment."]
    if run([az, "group", "exists", "-n", group[1]], scenario).stdout.strip() != "true":
        return [f"azd preview skipped: resource group {group[1]} does not exist; azd could offer to create it, "
                "which is a write needing its own authority."]
    result = run([azd, "provision", "--preview", "--no-prompt"], scenario)
    if result.returncode:
        return [f"azd provision --preview failed: {(result.stderr or result.stdout).strip()[-600:]}"]
    return []


def check(scenario: Path, *, preview: bool = False) -> dict:
    problems: list[str] = static_findings(scenario)
    template_path = scenario / "infra" / "main.bicep"
    if not template_path.is_file():
        return {"ok": False, "problems": problems + ["infra/main.bicep is missing."], "checked": []}
    checked = ["static scan"]
    template = package_skillable.compile_bicep(template_path)
    checked.append("bicep compile")
    problems += compiled_findings(template)
    with tempfile.TemporaryDirectory() as folder:
        compiled = Path(folder) / "main.json"
        compiled.write_text(json.dumps(template), encoding="utf-8")
        policy = run([sys.executable, str(ROOT / "scripts" / "resource_policy.py"), str(compiled), "--reference"], ROOT)
        checked.append("resource policy")
        if policy.returncode:
            problems.append(f"resource policy: {(policy.stderr or policy.stdout).strip()[-600:]}")
    problems += [f"known issue template check: {line}" for line in known_issues.check_template(template)]
    checked.append("known issues")
    if preview:
        checked.append("azd preview")
        problems += [line for line in azd_preview(scenario) if "failed" in line]
    return {"ok": not problems, "problems": problems, "checked": checked}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project")
    parser.add_argument("--azd-preview", action="store_true")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    scenario = ROOT / "generated-scenarios" / args.project
    if not scenario.is_dir():
        print(f"No scenario workspace named {args.project}.", file=sys.stderr)
        return 1
    try:
        result = check(scenario, preview=args.azd_preview)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Predeploy check stopped: {error}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print("Checked: " + ", ".join(result["checked"]))
        for problem in result["problems"]:
            print(f"- {problem}")
        print("OK: no known deployment defects." if result["ok"] else "Fix these before presenting the review.")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
