"""Deploy the unmodified reusable templates once into a throwaway group to catch template defects early.

    python scripts\\template_canary.py --subscription <id> --region <region> [--mode app|agents]
                                      [--keep] [--confirm-azure-writes]

Run it after any change to `reusable templates`, not per scenario. Without `--confirm-azure-writes` it only prints
the plan. With it, it uses the signed-in az and azd identity (never logs in), assembles a tiny synthetic scenario,
creates `rg-fbc-canary-<time>` tagged SecurityControl=Ignore, runs `azd provision` (its hook uploads data, creates
the agent, builds the image and rolls out the app), checks the login page and the anonymous-data denial, then tears
the group down. Azure writes and cost need the user's explicit authorization; it changes no shared default.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import build_starter

ROOT = Path(__file__).resolve().parents[1]
BRIEF = "Canary: deploy the reusable templates with a tiny synthetic data set.\n"
DATA = "ticketId,status,owner\nT-1,Open,Ana\nT-2,Closed,Ben\nT-3,Open,Cy\n"
Run = Callable[..., "tuple[int, str]"]


@dataclass
class Options:
    subscription: str
    region: str
    mode: str = "app"
    keep: bool = False
    confirm: bool = False


def plan(options: Options, name: str) -> list[str]:
    group = f"rg-{name}"
    return [
        f"Assemble a synthetic {options.mode} scenario from reusable templates in a temporary folder",
        f"az group create -n {group} -l {options.region} --tags SecurityControl=Ignore (subscription {options.subscription})",
        "azd env new, then azd provision --no-prompt (data upload, agent, ACR build, app rollout)",
        "Check /Account/Login returns 200 and /api/datasets is denied anonymously",
        "Keep the group" if options.keep else f"azd down --force --purge, then az group delete -n {group}",
    ]


def shell(*command: str, cwd: Path | None = None) -> tuple[int, str]:
    result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
    return result.returncode, "\n".join(part for part in (result.stdout, result.stderr) if part).strip()


def status_of(url: str) -> int:
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args, **kwargs):
            return None

    opener = urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(urllib.request.Request(url), timeout=60) as response:
            return response.status
    except urllib.error.HTTPError as error:
        return error.code


def build_scenario(folder: Path, mode: str) -> Path:
    scenario = folder / "canary"
    (scenario / "input").mkdir(parents=True)
    (scenario / "input" / "brief.md").write_text(BRIEF, encoding="utf-8")
    (scenario / "input" / "tickets.csv").write_text(DATA, encoding="utf-8")
    build_starter.build(scenario, mode, False, {"hackType": "fbc"})
    return scenario


def run_canary(options: Options, *, run: Run = shell, get: Callable[[str], int] = status_of,
               build: Callable[[Path, str], Path] = build_scenario, now: Callable[[], float] = time.time) -> dict:
    name = f"fbc-canary-{time.strftime('%m%d%H%M', time.gmtime(now()))}"
    steps = plan(options, name)
    report: dict = {"name": name, "plan": steps, "executed": False, "problems": [], "timings": {}}
    if not options.confirm:
        report["problems"].append("Dry run: pass --confirm-azure-writes to create and delete Azure resources.")
        return report
    report["executed"] = True
    group = f"rg-{name}"
    code, out = run("az", "account", "show", "--query", "id", "-o", "tsv")
    if code or out.strip() != options.subscription:
        report["problems"].append("The signed-in az subscription does not match --subscription; nothing was created.")
        return report
    group_created = False
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        try:
            scenario = build(Path(folder), options.mode)
            code, out = run("az", "group", "create", "-n", group, "-l", options.region,
                            "--subscription", options.subscription, "--tags", "SecurityControl=Ignore")
            group_created = code == 0
            if code:
                raise RuntimeError(f"group create failed: {out[-400:]}")
            code, principal = run("az", "ad", "signed-in-user", "show", "--query", "id", "-o", "tsv")
            for arguments in (
                ("env", "new", name, "--subscription", options.subscription, "--location", options.region,
                 "--no-prompt"),
                ("env", "set", "AZURE_RESOURCE_GROUP", group),
                ("env", "set", "AZURE_PRINCIPAL_ID", principal.strip()),
            ):
                code, out = run("azd", *arguments, cwd=scenario)
                if code:
                    raise RuntimeError(f"azd {arguments[0]} {arguments[1]} failed: {out[-400:]}")
            started = now()
            code, out = run("azd", "provision", "--no-prompt", cwd=scenario)
            report["timings"]["provision"] = round(now() - started)
            if code:
                errors = [line for line in out.splitlines() if "ERROR" in line]
                raise RuntimeError("azd provision failed: " + ("\n".join(errors) or out)[-800:])
            code, url = ("", "") if options.mode == "agents" else run(
                "azd", "env", "get-value", "APP_PUBLIC_URL", cwd=scenario)
            if options.mode == "app":
                if code or not url.startswith("https://"):
                    raise RuntimeError("The rollout produced no application URL.")
                for label, path, accepted in (("login page", "/Account/Login", {200}),
                                               ("anonymous data denied", "/api/datasets", {301, 302, 401, 403})):
                    status = get(url.rstrip("/") + path)
                    if status not in accepted:
                        raise RuntimeError(f"{label}: unexpected HTTP {status}")
                report["url"] = url
        except RuntimeError as error:
            report["problems"].append(str(error))
        finally:
            if group_created and not options.keep:
                run("azd", "down", "--force", "--purge", "--no-prompt", cwd=Path(folder) / "canary")
                code, out = run("az", "group", "delete", "-n", group, "--yes", "--subscription", options.subscription)
                report["tornDown"] = code == 0
                if code:
                    report["problems"].append(f"Tear down failed; delete {group} by hand: {out[-300:]}")
    report["ok"] = not report["problems"]
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--subscription", required=True)
    parser.add_argument("--region", required=True)
    parser.add_argument("--mode", choices=("app", "agents"), default="app")
    parser.add_argument("--keep", action="store_true", help="Leave the group for inspection (it keeps costing).")
    parser.add_argument("--confirm-azure-writes", action="store_true")
    args = parser.parse_args()
    report = run_canary(Options(args.subscription, args.region, args.mode, args.keep, args.confirm_azure_writes))
    print(json.dumps(report, indent=2))
    if not report["executed"]:
        return 2
    return 0 if report.get("ok") else 1


if __name__ == "__main__":
    sys.exit(main())
