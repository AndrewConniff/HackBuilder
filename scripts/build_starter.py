"""Build the minimum FBC starter from an imported input pack, then list what to approve.

    python scripts\\build_starter.py <slug> --plan              # show what would be built
    python scripts\\build_starter.py <slug>                     # app + Blob data viewer
    python scripts\\build_starter.py <slug> --mode agents       # Foundry project for agent-only hacks

Reads only the imported inputs, never calls Azure and never replaces existing files.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import io
import json
import re
import shutil
import sys
from pathlib import Path

import assemble_templates
import build_sheet
import data_schema
import default_model
import hack_spec
import hack_types
import scenario_contracts
import seed_data

ROOT = Path(__file__).resolve().parents[1]
AGENTS_ONLY = re.compile(r"\bagents?[- ]only\b|\bonly (build|create) (the )?agents?\b|\bno (web )?app(lication)?\b",
                         re.IGNORECASE)
DATA_SUFFIXES = {".json", ".jsonl", ".ndjson", ".csv", ".tsv", ".xlsx", ".xlsm", ".xlsb", ".xls", ".txt"}
# Never put answers, scoring material or intake metadata where learners can read it.
PROTECTED = re.compile(r"answer|coach|protected|scoring|held[-_ ]?(back|out)|secret|hidden|solution|rubric",
                       re.IGNORECASE)
# Brief metadata can sit at any depth of the pack (request files, coordinator status and traceability, intake notes).
METADATA = re.compile(r"(^|/)(request|scenario_request|intake[\w-]*|build-manifest)\.json$"
                      r"|(^|/)(demo-deploy-intake|coordinator-run)/", re.IGNORECASE)
README = re.compile(r"(^|/)readme[^/]*$", re.IGNORECASE)
COMPONENTS = {"app": ["app", "foundation"], "agents": ["agent-foundation"]}


def profile(path: Path) -> dict:
    """Summarize a data file so the data fit can be approved at a glance."""
    suffix = path.suffix.lower()
    try:
        if suffix in {".csv", ".tsv"}:
            text = path.read_text(encoding="utf-8-sig")
            header = text.split("\n", 1)[0]
            delimiter = "\t" if suffix == ".tsv" else max(",;|\t", key=header.count)
            rows = list(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter))
            if rows and any(len(row) != len(rows[0]) for row in rows[1:] if row):
                return {"problem": "Rows do not match the header column count."}
            return {"columns": rows[0] if rows else [], "rows": max(0, sum(1 for row in rows if row) - 1)}
        if suffix == ".json":
            value = json.loads(path.read_text(encoding="utf-8-sig"))
            records = value if isinstance(value, list) else next(
                (item for item in value.values() if isinstance(item, list)), None) if isinstance(value, dict) else None
            if records is None:
                return {"shape": "document"}
            columns = list(dict.fromkeys(key for item in records if isinstance(item, dict) for key in item))
            return {"columns": columns, "rows": len(records)}
        if suffix in {".xlsx", ".xlsm"}:
            import openpyxl

            workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
            try:
                return {"sheets": {sheet.title: max(0, sheet.max_row - 1) for sheet in workbook.worksheets}}
            finally:
                workbook.close()
    except ImportError:
        return {"note": "Install openpyxl to profile Excel sheets; the app reads them either way."}
    except (UnicodeDecodeError, ValueError, csv.Error) as error:
        return {"problem": str(error)[:200]}
    return {}


def select_data(input_folder: Path) -> tuple[list[dict], list[dict]]:
    included, excluded, names = [], [], set()
    for path in sorted(input_folder.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in DATA_SUFFIXES:
            continue
        relative = path.relative_to(input_folder).as_posix()
        if METADATA.search(relative):
            excluded.append({"path": relative, "reason": "Intake metadata"})
        elif PROTECTED.search(relative):
            excluded.append({"path": relative, "reason": "Looks protected (answers or coach material)"})
        elif data_schema.read(path, relative):
            excluded.append({"path": relative, "reason": "Data schema; the data is built from it"})
        else:
            included.append(data_entry(path, relative, names))
    # Guides that sit beside the data (brand voice, policies) ground the agent, so they travel with it.
    data_folders = {Path(item["path"]).parent for item in included}
    for path in sorted(input_folder.rglob("*.md")):
        relative = path.relative_to(input_folder).as_posix()
        if (path.is_file() and Path(relative).parent in data_folders and not METADATA.search(relative)
                and not PROTECTED.search(relative) and not README.search(relative)):
            included.append({**data_entry(path, relative, names), "grounding": True})
    return included, excluded


def data_entry(path: Path, relative: str, names: set) -> dict:
    challenge = data_schema.challenge_of(relative)
    folder = hack_spec.folder_name(challenge)
    name = path.name if (folder, path.name.lower()) not in names else relative.replace("/", "-")
    names.add((folder, name.lower()))
    return {"path": relative, "name": name, "folder": folder, "challenge": challenge, "size": path.stat().st_size,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), **profile(path)}


def requirement_record(input_folder: Path, mode: str) -> dict:
    """Draft a provenance record: one quoted user goal plus non-blocking builder defaults."""
    entries = []
    for brief in sorted(input_folder.rglob("*.md")):
        lines = [line.strip("#-* \t") for line in brief.read_text(encoding="utf-8-sig", errors="replace").splitlines()]
        quote = next((line for line in lines if len(line) >= 12), None)
        if quote:
            entries.append({"id": "R1", "kind": "requirement", "source": "user", "statement": quote,
                            "evidence": {"file": brief.relative_to(input_folder.parent).as_posix(), "quote": quote}})
            break
    defaults = [
        "Blob storage holds the participant data; queues only when the brief has events.",
        "Every resource that supports it uses a managed identity; Key Vault only when keyless wiring is slow.",
        "Use the shared data viewer with sign-in, paged tables and record lookup." if mode == "app"
        else "Deploy the agent foundation only; participants build the agents.",
    ]
    entries += [{"id": f"D{number}", "kind": "default", "source": "builder-default", "statement": statement}
                for number, statement in enumerate(defaults, 1)]
    entries.append({"id": "P1", "kind": "restriction", "source": "policy",
                    "statement": "Resources, SKUs and region follow the FBC allowed-resource policy.",
                    "evidence": {"reference": ".github/skills/hack-builder-workflow/references/"
                                              "allowed-azure-resources.md"}})
    return {"schemaVersion": 1, "entries": entries}


def detect_mode(input_folder: Path) -> str:
    """Agent-only hacks skip the app when the brief says so; everything else gets the app and viewer."""
    text = " ".join(path.read_text(encoding="utf-8-sig", errors="replace")
                    for path in sorted(input_folder.rglob("*.md")))
    return "agents" if AGENTS_ONLY.search(text) else "app"


def build(scenario: Path, mode: str, plan: bool, request: dict, *, resolve_model: bool = True) -> dict:
    hack = hack_types.buildable(request.get("hackType") or "fbc")
    if hack["id"] != "fbc":
        raise ValueError(f"{hack['name']} hacks are built by {hack['agent']}, not this Azure starter.")
    input_folder = scenario / "input"
    if not input_folder.is_dir():
        raise ValueError("Import the input pack first; no input folder was found.")
    included, excluded = select_data(input_folder)
    data_folder = scenario / "data" / "participant"
    targets = [scenario / "data" / item["folder"] / item["name"] for item in included]
    existing = [str(path.relative_to(scenario)) for path in targets if path.exists()]
    if existing:
        raise FileExistsError(f"Existing files are never replaced: {', '.join(existing[:5])}")
    components = COMPONENTS[mode]
    assembled = assemble_templates.assemble(scenario, components, plan=plan)
    report = {
        "schemaVersion": 1, "mode": mode, "planned": plan, "components": components,
        "templateFiles": assembled["fileCount"], "data": included, "excluded": excluded,
        "problems": [f"{item['path']}: {item['problem']}" for item in included if "problem" in item]
        + ([] if included else ["No data files supplied; check the data built from the schemas in hack-spec.json."]),
        "upload": "deploy\\deploy_hack.py loads data/participant; data/challenge-NN loads when the challenge asks.",
    }
    if plan:
        return report
    data_folder.mkdir(parents=True, exist_ok=True)
    for item, target in zip(included, targets):
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(input_folder / item["path"], target)
    record = scenario / scenario_contracts.RECORD_FILE
    if not record.exists():
        record.write_text(json.dumps(requirement_record(input_folder, mode), indent=2) + "\n", encoding="utf-8")
    scenario_contracts.validate_lifecycle(scenario)
    if resolve_model:
        report.update(pin_model(scenario, report["problems"]))
    report.update(seed_scenario(scenario, request, report["problems"]))
    if mode == "app":
        report.update(set_pictures(scenario, input_folder, request, report["problems"]))
    else:
        report.update(save_sheet(scenario, input_folder, request, mode, report["problems"]))
    (scenario / "starter-report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def seed_scenario(scenario: Path, request: dict, problems: list[str]) -> dict:
    """Draft the one scenario file, fill any generated data and compute the coach expected results."""
    try:
        hack_spec.write_new(scenario, industry=request.get("industry") or "")
        seeded = seed_data.seed(scenario)
    except (OSError, ValueError, KeyError, ImportError) as error:
        problems.append(f"Seed data needs attention: {str(error)[:200]}")
        return {}
    return {"spec": hack_spec.SPEC_FILE, "generated": seeded["written"], "expectedResults": seeded["expected"]}


def brief_of(input_folder: Path, request: dict) -> str:
    return request.get("prompt") or " ".join(
        path.read_text(encoding="utf-8-sig", errors="replace") for path in sorted(input_folder.rglob("*.md")))


def save_sheet(scenario: Path, input_folder: Path, request: dict, mode: str, problems: list[str]) -> dict:
    """The one lookup of this scenario; agent-only hacks get the sheet too but no pictures."""
    try:
        sheet = build_sheet.ensure(scenario, industry=request.get("industry") or "", brief=brief_of(input_folder, request),
                                   base="agents" if mode == "agents" else "app")
    except (OSError, ValueError, KeyError) as error:
        problems.append(f"The build sheet was not saved: {str(error)[:200]}")
        return {}
    return {"buildSheet": build_sheet.SHEET, "askTheUser": build_sheet.open_questions(sheet)}


def set_pictures(scenario: Path, input_folder: Path, request: dict, problems: list[str]) -> dict:
    """Fill the app's picture slots and story text from the saved build sheet; the generic set is the default."""
    script = ROOT / ".github" / "skills" / "industry-solution-library" / "scripts" / "apply_images.py"
    if not script.is_file():
        return {}
    try:
        sheet = build_sheet.ensure(scenario, industry=request.get("industry") or "", brief=brief_of(input_folder, request))
        spec = importlib.util.spec_from_file_location("fbc_apply_images", script)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.apply(scenario, sheet=sheet)
    except (OSError, ValueError, KeyError) as error:
        problems.append(f"The generic pictures stay in place: {str(error)[:200]}")
        return {}
    return {"pictures": result["pictures"], "businessPattern": result["businessPattern"], "buildSheet": build_sheet.SHEET,
            "askTheUser": build_sheet.open_questions(sheet)}


def pin_model(scenario: Path, problems: list[str]) -> dict:
    """Pin today's newest full GPT for this hack; keep the template's earlier pick if Azure cannot be read."""
    path = scenario / "infra" / "default-model.json"
    if not path.is_file():
        return {}
    try:
        pinned = default_model.resolve()
        default_model.write(path, pinned)
    except (OSError, ValueError) as error:
        pinned = json.loads(path.read_text(encoding="utf-8"))
        problems.append(f"Kept the model pinned on {pinned['resolved']}: {str(error)[:200]}")
    blocked = path.with_name("blocked-regions.json")
    listed = sorted(set(json.loads(blocked.read_text(encoding="utf-8"))) | set(pinned["unavailable"]))
    default_model.write(blocked, listed)
    return {"model": pinned["default"]}


def summarize(report: dict) -> str:
    lines = [f"{'Plan' if report['planned'] else 'Built'}: {report['mode']} starter, "
             f"{report['templateFiles']} template files."]
    lines += [f"  data  {item['path']}  " + ", ".join(
        f"{key}={len(value) if key == 'columns' else value}" for key, value in item.items()
        if key in {"rows", "columns", "sheets", "shape"}) for item in report["data"]]
    lines += [f"  skip  {item['path']} ({item['reason']})" for item in report["excluded"]]
    lines += [f"  CHECK {problem}" for problem in report["problems"]]
    lines += [f"  ASK   {question}" for question in report.get("askTheUser", [])]
    if "model" in report:
        lines.append(f"Model pinned for this hack: {report['model']['name']} ({report['model']['version']})")
    if "spec" in report:
        lines.append(f"Scenario file: {report['spec']}; {len(report['generated'])} seed files written, "
                     f"{report['expectedResults']} coach-only expected results.")
    lines.append("Deploy with `azd up` (or deploy\\deploy_hack.py): uploads data, creates the agent, publishes.")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project")
    parser.add_argument("--mode", choices=COMPONENTS, help="Default: agents if the brief says agents only.")
    parser.add_argument("--plan", action="store_true")
    args = parser.parse_args()
    try:
        scenario = ROOT / "generated-scenarios" / args.project
        if not scenario.is_dir():
            raise ValueError(f"No scenario workspace named {args.project}.")
        saved = ROOT / ".fbcbuilder-portal" / "scenarios" / args.project / "request.json"
        request = json.loads(saved.read_text(encoding="utf-8")) if saved.is_file() else {}
        report = build(scenario, args.mode or detect_mode(scenario / "input"), args.plan, request)
    except (OSError, ValueError) as error:
        print(f"Starter build stopped: {error}", file=sys.stderr)
        return 1
    print(summarize(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
