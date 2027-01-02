"""Fast build: one agent runs these steps instead of handing each stage to a specialist.

    python scripts\\fast_build.py docs <slug>                          # reference documents and diagrams
    azd up                                                           # after deployment approval
    python scripts\\fast_build.py verify <slug> --resource-group <rg>  # live checks, then ready for review
    python scripts\\hack_workflow.py approve <scenario> --message "<user's words>"
    python scripts\\fast_build.py pages <slug>                         # instruction files to fill in
    python scripts\\fast_build.py package <slug>                       # Skillable repository, validated
    python scripts\\fast_build.py publish <slug> --repo owner/name     # after publication approval

The three approvals (deployment, working scenario, publication) are unchanged. Checks run for real;
a failed check is recorded as failed.
"""

from __future__ import annotations

import argparse
import http.cookiejar
import json
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import coach_fast_track
import hack_spec
import hack_workflow
import package_skillable
import seed_data
import skillable_delivery as delivery

ROOT = Path(__file__).resolve().parents[1]
DEPLOY = ROOT / "reusable templates" / "azure-foundation" / "deploy"
sys.path.insert(0, str(DEPLOY))

import answer_check  # noqa: E402
import deploy_hack  # noqa: E402
import foundry_setup  # noqa: E402

CHALLENGE_TEMPLATE = ROOT / ".github" / "skills" / "skillable-lod-authoring" / "assets" / "challenge-page.template.md"
INDUSTRIES = ("energy-oil-gas", "financial-services", "government-public-sector", "healthcare",
              "hospitality-travel", "manufacturing", "media-communications", "retail")
TITLES = ("Secure foundation", "Build the agent", "Ground it", "Bonus tools and hardening")


def scenario_folder(slug: str) -> Path:
    path = ROOT / "generated-scenarios" / slug
    if not path.is_dir():
        raise ValueError(f"No scenario workspace named {slug}.")
    return path.resolve()


def brief_text(scenario: Path) -> str:
    request = scenario / "input" / "request.json"
    if request.is_file():
        prompt = json.loads(request.read_text(encoding="utf-8-sig")).get("prompt")
        if prompt:
            return prompt
    notes = sorted((scenario / "input").rglob("*.md"))
    return notes[0].read_text(encoding="utf-8-sig") if notes else "No written brief was supplied."


def industry_slug(spec: dict, scenario: Path) -> str:
    request = scenario / "input" / "request.json"
    supplied = spec.get("industry") or (
        json.loads(request.read_text(encoding="utf-8-sig")).get("industry") if request.is_file() else "")
    words = set(re.findall(r"[a-z]+", str(supplied).lower()))
    match = next((item for item in INDUSTRIES if words & set(item.split("-")) - {"services", "and"}), None)
    sheet = scenario / "build-sheet.json"
    if not match and sheet.is_file():
        # The one lookup already matched the brief to a Skillable industry; typed values above still win.
        found = json.loads(sheet.read_text(encoding="utf-8"))["business"].get("skillableIndustry")
        match = found if found in INDUSTRIES else None
    if not match:
        raise ValueError(f"Set \"industry\" in hack-spec.json to one of: {', '.join(INDUSTRIES)}.")
    return match


def write_missing(path: Path, text: str) -> bool:
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def data_table(spec: dict) -> str:
    rows = ["| Dataset | Rows | Available from | Fields |", "| --- | --- | --- | --- |"]
    for item in spec["data"]:
        when = f"Challenge {item['challenge']}" if item.get("challenge") else "Start"
        rows.append(f"| {item['name']} | {item.get('rows', '')} | {when} | "
                    f"{', '.join(field['name'] for field in item['fields'])} |")
    return "\n".join(rows)


def diagram_source(title: str, name: str, runtime: bool, app: bool) -> str:
    body = ["from diagrams import Cluster, Diagram", "from diagrams.azure.ml import CognitiveServices",
            "from diagrams.azure.compute import ContainerApps, ContainerRegistries",
            "from diagrams.azure.monitor import ApplicationInsights", "from diagrams.azure.storage import BlobStorage",
            "from diagrams.onprem.client import User", "",
            f"with Diagram({title!r}, filename={name!r}, show=False, direction=\"LR\"):",
            "    user = User(\"Participant\")", "    with Cluster(\"Hack resource group\"):",
            "        blobs = BlobStorage(\"Scenario data\")", "        agent = CognitiveServices(\"Foundry agent\")",
            "        traces = ApplicationInsights(\"Monitoring\")"]
    if app:
        body.append("        web = ContainerApps(\"Web app\")")
        if not runtime:
            body.append("        images = ContainerRegistries(\"Registry\")")
            body.append("        images >> web")
        body += ["    user >> web >> agent >> blobs", "    web >> blobs", "    web >> traces"]
    else:
        body += ["    user >> agent >> blobs", "    agent >> traces"]
    return "\n".join(body) + "\n"


def docs(scenario: Path) -> list[str]:
    """Reference documents generated from the scenario file; edit them only where the scenario differs."""
    spec = hack_spec.load(scenario)
    seed_data.seed(scenario)
    app = (scenario / "Dockerfile").is_file()
    blocked = json.loads((scenario / "infra" / "blocked-regions.json").read_text(encoding="utf-8"))
    model = json.loads((scenario / "infra" / "default-model.json").read_text(encoding="utf-8"))
    title = spec["title"]
    tests = "\n".join(f"- Challenge {test.get('challenge', 2)}: {test['prompt']}" for test in spec.get("tests", []))
    custom = spec.get("customAppReason") or "None: the shared data viewer is used unchanged."
    written = []
    documents = {
        "00-region-availability.json": json.dumps(
            {"schemaVersion": 1, "blockedRegions": blocked, "model": model}, indent=2) + "\n",
        "01-requirements.md": f"# {title}: requirements\n\n## Brief\n\n{brief_text(scenario)}\n\n"
                              f"## Data\n\n{data_table(spec)}\n\n## Acceptance checks\n\n{tests}\n",
        "02-architecture-assessment.md": (
            f"# {title}: architecture\n\nStandard FBC starter, deployed per team into its own resource group.\n\n"
            "## Components\n\n- Blob storage for scenario data (managed identity, no shared keys).\n"
            "- Foundry account and project with the pinned GPT and embedding models.\n"
            "- A prompt agent with File Search over the scenario data.\n"
            + ("- Container Apps web app, Container Registry and app sign-in.\n" if app else "")
            + "- Log Analytics and Application Insights (connection string in app settings).\n\n"
            f"## Custom application logic\n\n{custom}\n\n## Data timeline\n\n{data_table(spec)}\n"),
        "demoguide/demoguide.md": (
            f"# {title}: demonstration\n\n1. Open the app and sign in.\n1. Browse the scenario data.\n"
            f"1. Ask the agent:\n\n{tests}\n"),
    }
    for name, text in documents.items():
        if write_missing(scenario / name, text):
            written.append(name)
    for number, runtime, stem in ((3, False, "03-architect-diagram"), (4, True, "04-runtime-diagram")):
        source = scenario / f"{stem}.py"
        write_missing(source, diagram_source(f"{title} ({'runtime' if runtime else 'architecture'})", stem,
                                             runtime, app))
        if not (scenario / f"{stem}.png").is_file():
            result = subprocess.run([sys.executable, source.name], cwd=scenario, capture_output=True, text=True,
                                    check=False)
            if result.returncode:
                raise ValueError(f"Diagram {number} failed (needs the diagrams package and Graphviz): "
                                 f"{result.stderr.strip()[-400:]}")
            written.append(f"{stem}.png")
    return written


def app_chat(url: str, account: dict, question: str) -> bool:
    """Sign in as the participant and ask the app's agent page one question."""
    opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))

    def fetch(path: str, form: dict | None = None) -> str:
        data = urllib.parse.urlencode(form).encode() if form else None
        with opener.open(f"{url}{path}", data=data, timeout=120) as response:
            return response.read().decode("utf-8", "replace")

    def antiforgery(page: str) -> str:
        match = re.search(r'name="__RequestVerificationToken"[^>]*value="([^"]+)"', page)
        if not match:
            raise ValueError("The app page had no antiforgery token.")
        return match[1]

    fetch("/Account/Login", {"Username": account["username"], "Password": account["password"],
                            "__RequestVerificationToken": antiforgery(fetch("/Account/Login"))})
    page = fetch("/Agent")
    answer = fetch("/Agent", {"Question": question, "__RequestVerificationToken": antiforgery(page)})
    return 'class="agent-answer"' in answer


def participant_account(scenario: Path) -> dict:
    found = sorted((scenario / ".private").glob("access-*/participant-access.json"))
    if not found:
        raise ValueError("No participant sign-in file; the deploy step creates it under .private.")
    return json.loads(found[-1].read_text(encoding="utf-8"))


def live_checks(scenario: Path, group: str) -> dict:
    spec = hack_spec.load(scenario)
    outputs, _ = deploy_hack.foundation(group)
    app = (scenario / "Dockerfile").is_file()
    endpoint = outputs.get("app_foundry_project_endpoint", "")
    url = outputs.get("app_public_url", "")
    agent = spec.get("agent", {}).get("name", "hack-agent")
    expected = json.loads((scenario / seed_data.EXPECTED_FILE).read_text(encoding="utf-8"))
    absent = {test["id"] for test in spec.get("tests", []) if test.get("type") == "absent"}
    access = foundry_setup.token()
    results, answered = [], False
    for test in expected:
        body = {"agent_reference": {"type": "agent_reference", "name": agent}, "input": test["prompt"]}
        response = foundry_setup.request("POST", f"{endpoint.rstrip('/')}/openai/v1/responses", access,
                                         json.dumps(body).encode())
        answer = answer_check.answer_text(response)
        answered = answered or bool(answer.strip())
        problems = answer_check.grade({**test, "expect": test.get("expectAll", test.get("expect", []))}, answer)
        results.append({"id": test["id"], "passed": not problems, "problems": problems})
    checks = {
        "deployment": bool(endpoint) and (not app or bool(url)),
        "modelInference": answered,
        "agentInvocation": bool(results) and all(item["passed"] for item in results),
        "negativeCase": bool(absent) and all(item["passed"] for item in results if item["id"] in absent),
    }
    if app:
        try:
            checks["applicationChat"] = app_chat(url, participant_account(scenario), expected[0]["prompt"])
        except (OSError, ValueError, KeyError, urllib.error.URLError) as error:
            print(f"App chat check failed: {error}", file=sys.stderr)
            checks["applicationChat"] = False
    return {"url": url, "endpoint": endpoint, "checks": checks, "tests": results}


def verify(scenario: Path, group: str) -> dict:
    live = live_checks(scenario, group)
    now = datetime.now(timezone.utc).isoformat()
    evidence = {"schemaVersion": 1, "evidenceType": "runtime-validation",
                "status": "passed" if all(live["checks"].values()) else "failed", "checkedAtUtc": now,
                "applicationUrl": live["url"] or None, "checks": live["checks"], "tests": live["tests"]}
    (scenario / "scenario-validation.json").write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    (scenario / "06-deployment-summary.md").write_text(
        f"# Deployment summary\n\n- Resource group: {group}\n- App: {live['url'] or 'none (agents only)'}\n"
        f"- Project endpoint: {live['endpoint']}\n- Checked: {now}\n- Result: {evidence['status']}\n",
        encoding="utf-8")
    if evidence["status"] == "passed":
        hack_workflow.snapshot(scenario)
    return evidence


def root_files(spec: dict, industry: str, declaration: str = "") -> dict[str, str]:
    title = spec["title"]
    links = "\n".join(f"- [{name}](Instructions/{industry}/{file})"
                      for name, file in zip(TITLES, delivery.EXPECTED_CHALLENGE_FILES))
    return {
        "README.md": f"# {title}\n\n{spec.get('summary') or 'Build an agent over the scenario data.'}\n\n"
                     f"## Challenges\n\n{links}\n\n## What is already provided\n\n{package_skillable.provided_at_start(spec)}\n{declaration}",
        "index.md": f"---\nlayout: default\ntitle: \"{title}\"\n---\n\n# {title}\n\n{links}\n",
        "_config.yml": "remote_theme: MicrosoftLearning/Jekyll-Theme\nmarkdown: kramdown\n"
                       "plugins:\n  - jekyll-sitemap\nexclude:\n  - README.md\n  - _build.yml\n",
        "_build.yml": "trigger:\n  branches:\n    include:\n      - main\n\npool:\n  vmImage: ubuntu-latest\n",
        "resources.md": "# Resources\n\n- [Microsoft Foundry documentation]"
                        "(https://learn.microsoft.com/azure/ai-foundry/)\n",
        "Allfiles/README.md": "# Lab files\n\nData and deployment scripts are in your asset folder.\n",
    }


def pages(scenario: Path, packages: Path | None = None) -> list[str]:
    """Write every instruction file; only the four learner challenge pages need authoring.

    Before approval pass the draft folder (packages-draft); the default is the real packages folder.
    """
    spec = hack_spec.load(scenario)
    industry = industry_slug(spec, scenario)
    packages = packages or scenario / "packages"
    written = []
    for folder in ("hack", "coach-guide"):
        for name, text in root_files(spec, industry, package_skillable.picture_declaration(scenario)).items():
            if write_missing(packages / folder / name, text):
                written.append(f"{folder}/{name}")
    for number, name in enumerate(delivery.EXPECTED_CHALLENGE_FILES):
        page = CHALLENGE_TEMPLATE.read_text(encoding="utf-8")
        for token, value in {"<CHALLENGE_TITLE>": TITLES[number], "<MODULE_TITLE>": spec["title"],
                             "<CHALLENGE_NUMBER>": f"Challenge {number}", "<ZERO_BASED_NUMBER>": str(number),
                             "<INDUSTRY_NAME>": industry, "<MINUTES>": ("30", "45", "45", "30")[number]}.items():
            page = page.replace(token, value)
        if write_missing(packages / "hack" / "Instructions" / industry / name, page):
            written.append(f"hack/Instructions/{industry}/{name}")
    finale = "# Coach finale\n\n" + "".join(
        f"## Challenge {number} — {title}\n\n- [ ] The team met the Done when list.\n\n"
        for number, title in enumerate(TITLES))
    for name, text in {"solution-overview.md": f"# Solution overview\n\n{brief_text(scenario)}\n\n"
                                               f"## Data\n\n{data_table(spec)}\n",
                       "deployment-guide.md": "# Deployment guide\n\nRun `Coach Assets\\Deploy.ps1` for the "
                                              "full solution, then use `deploy\\answer_check.py`.\n",
                       f"Instructions/{industry}/99-finale.md": finale}.items():
        if write_missing(packages / "coach-guide" / name, text):
            written.append(f"coach-guide/{name}")
    return written


def package(scenario: Path) -> Path:
    unfilled = [path.name for path in sorted((scenario / "packages" / "hack").rglob("*.md"))
                if delivery.PLACEHOLDER.search(path.read_text(encoding="utf-8-sig"))]
    if unfilled:
        raise ValueError(f"Fill the learner pages first: {', '.join(unfilled)}.")
    coach_fast_track.draft_pages(scenario)
    return package_skillable.package(scenario)


def publish(scenario: Path, repository: str, visibility: str) -> str:
    hack_workflow.check_approval(scenario)
    delivery.validate_delivery(scenario / "packages")
    source = scenario / "packages" / delivery.DELIVERY_FOLDER
    if not re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("Name the destination as owner/repository.")

    def run(*command: str, cwd: Path) -> str:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True, check=False)
        if result.returncode:
            raise ValueError(f"{' '.join(command[:3])} failed: {result.stderr.strip()[-600:]}")
        return result.stdout.strip()

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        copy = Path(folder) / "repository"
        shutil.copytree(source, copy)
        run("git", "init", "-q", "-b", "main", cwd=copy)
        run("git", "add", "-A", cwd=copy)
        run("git", "commit", "-q", "-m", "Add hack", cwd=copy)
        # gh refuses an existing repository, so nothing there is ever replaced.
        run("gh", "repo", "create", repository, f"--{visibility}", "--source", ".", "--push", cwd=copy)
    return f"https://github.com/{repository}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("step", choices=("docs", "verify", "pages", "package", "publish"))
    parser.add_argument("project")
    parser.add_argument("--resource-group")
    parser.add_argument("--subscription", default="")
    parser.add_argument("--repo")
    parser.add_argument("--visibility", choices=("public",), default="public",
                        help="Always public: Skillable must read the repository.")
    args = parser.parse_args()
    try:
        scenario = scenario_folder(args.project)
        if args.step == "docs":
            print("\n".join(f"Wrote {name}" for name in docs(scenario)) or "Reference documents already exist.")
        elif args.step == "verify":
            if not args.resource_group:
                raise ValueError("Pass --resource-group.")
            foundry_setup.SUBSCRIPTION = args.subscription
            evidence = verify(scenario, args.resource_group)
            for name, passed in evidence["checks"].items():
                print(f"{'PASS' if passed else 'FAIL'} {name}")
            if evidence["status"] != "passed":
                return 1
            print(f"Ready for your review: {evidence['applicationUrl'] or 'the Foundry agent'}")
        elif args.step == "pages":
            print("\n".join(f"Wrote {name}" for name in pages(scenario)) or "Instruction files already exist.")
        elif args.step == "package":
            print(f"Validated Skillable repository: {package(scenario)}")
        else:
            if not args.repo:
                raise ValueError("Pass --repo owner/name.")
            print(f"Published: {publish(scenario, args.repo, args.visibility)}")
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Fast build stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
