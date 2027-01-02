"""One scenario file per hack: data, agent, tests and learner prompts, drafted and checked here.

    python scripts\\hack_spec.py draft <slug>   # draft scenario\\hack-spec.json from the participant data
    python scripts\\hack_spec.py check <slug>   # check the spec, app changes and learner leaks

The spec stays private: its expected answers and coach prompts must never reach learner material.
"""

from __future__ import annotations

import argparse
import csv
import filecmp
import io
import json
import re
import sys
from pathlib import Path

import data_schema

ROOT = Path(__file__).resolve().parents[1]
SPEC_FILE = "hack-spec.json"
TEMPLATE_SOURCE = ROOT / "reusable templates" / "dotnet-hack-app" / "src"
# What a learner starts with. agent: a project and a bare agent, with the app already connected (default).
# project: a project and no agent. account: only the Foundry account; learners create the project and the agent.
LEARNER_STARTS = ("agent", "project", "account")
DEFAULT_LEARNER_STARTS = "agent"
# Who writes the app's Foundry connection code. prebuilt (default): nobody, it is already connected.
# code: the learner app ships a stub client and the hack is about writing that call.
LEARNER_CONNECTS = ("prebuilt", "code")
DEFAULT_LEARNER_CONNECTS = "prebuilt"
# The starter agent: no tools, no data, no web search. Learners add everything else.
BARE_AGENT = {"instructions": "You are a helpful assistant.", "tools": []}
FIELD_TYPES = {"id", "choice", "number", "date", "time", "person", "company", "text"}
TEST_TYPES = {"count", "lookup", "absent", "behavior"}
BUILD_PARTS = {"bin", "obj", "node_modules", "app_data", ".local", "__pycache__"}
TEXT_SUFFIXES = {".md", ".txt", ".json", ".ps1", ".py", ".yaml", ".yml", ".csv", ".jsonl", ".tsv"}
DATA_SUFFIXES = {".json", ".csv", ".tsv", ".xlsx", ".xlsm", ".jsonl", ".ndjson"}


def learner_starts(spec: dict) -> str:
    return spec.get("learnerStarts") or DEFAULT_LEARNER_STARTS


def learner_connects(spec: dict) -> str:
    return spec.get("learnerConnects") or DEFAULT_LEARNER_CONNECTS


def load(scenario: Path) -> dict:
    return json.loads((scenario / SPEC_FILE).read_text(encoding="utf-8-sig"))


def folder_name(challenge: int) -> str:
    """Initial data is participant; data introduced later sits in its challenge folder."""
    return f"challenge-{challenge:02d}" if challenge else "participant"


def data_path(scenario: Path, dataset: dict) -> Path:
    return scenario / "data" / folder_name(int(dataset.get("challenge") or 0)) / str(dataset.get("file"))


def challenge_folders(root: Path) -> list[tuple[int, Path]]:
    folders = [(data_schema.challenge_of(path.name + "/"), path)
               for path in sorted((root / "data").glob("challenge-*")) if path.is_dir()]
    return [(number, path) for number, path in folders if number]


def records(path: Path) -> list[dict]:
    """Read tabular records from a participant data file; non-tabular files return nothing."""
    suffix = path.suffix.lower()
    if suffix in {".csv", ".tsv"}:
        text = path.read_text(encoding="utf-8-sig")
        header = text.split("\n", 1)[0]
        delimiter = "\t" if suffix == ".tsv" else max(",;|\t", key=header.count)
        return list(csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter))
    if suffix in {".jsonl", ".ndjson"}:
        return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    if suffix == ".json":
        value = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(value, dict):
            value = next((item for item in value.values() if isinstance(item, list)), [])
        return [item for item in value if isinstance(item, dict)]
    if suffix in {".xlsx", ".xlsm"}:
        import openpyxl

        workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
        try:
            rows = list(workbook.worksheets[0].iter_rows(values_only=True))
        finally:
            workbook.close()
        if not rows:
            return []
        header = [str(value or f"column{index + 1}") for index, value in enumerate(rows[0])]
        return [dict(zip(header, row)) for row in rows[1:] if any(value is not None for value in row)]
    return []


def infer_field(name: str, values: list) -> dict:
    present = [str(value) for value in values if value not in (None, "")]
    distinct = list(dict.fromkeys(present))
    if re.search(r"(^|_)id$|Id$|ID$|number$|Number$", name) and len(distinct) == len(present):
        return {"name": name, "type": "id"}
    if present and all(re.fullmatch(r"-?\d+(\.\d+)?", value) for value in present):
        return {"name": name, "type": "number"}
    if present and all(re.match(r"\d{4}-\d{2}-\d{2}", value) for value in present):
        return {"name": name, "type": "date"}
    if 1 < len(distinct) <= 8 and len(present) > len(distinct):
        return {"name": name, "type": "choice", "values": distinct}
    return {"name": name, "type": "text"}


def generic_dataset() -> dict:
    """A usable default when the intake brings no tabular data; seed_data.py fills it."""
    return {
        "name": "Records", "file": "records.json", "source": "generated", "key": "recordId", "rows": 40,
        "fields": [
            {"name": "recordId", "type": "id", "prefix": "REC"},
            {"name": "status", "type": "choice", "values": ["Open", "In review", "Closed"]},
            {"name": "priority", "type": "choice", "values": ["Low", "Medium", "High"]},
            {"name": "owner", "type": "person"},
            {"name": "customer", "type": "company"},
            {"name": "amount", "type": "number", "min": 100, "max": 5000},
            {"name": "openedOn", "type": "date"},
            {"name": "notes", "type": "text", "optional": True},
        ],
    }


def imported_datasets(scenario: Path) -> list[dict]:
    datasets = []
    folders = [(0, scenario / "data" / "participant"), *challenge_folders(scenario)]
    for challenge, folder in folders:
        for path in sorted(folder.rglob("*")) if folder.is_dir() else []:
            if not path.is_file() or path.suffix.lower() not in DATA_SUFFIXES:
                continue
            try:
                rows = records(path)
            except (ImportError, ValueError, csv.Error, UnicodeDecodeError):
                rows = []
            if not rows:
                continue
            columns = list(dict.fromkeys(key for row in rows for key in row))
            fields = [infer_field(column, [row.get(column) for row in rows]) for column in columns]
            key = next((field["name"] for field in fields if field["type"] == "id"), columns[0])
            item = {"name": path.stem, "file": path.relative_to(folder).as_posix(), "source": "imported",
                    "key": key, "rows": len(rows), "fields": fields}
            if challenge:
                item["challenge"] = challenge
            datasets.append(item)
    return datasets


def base_name(name: str) -> str:
    return data_schema.slug(re.sub(r"(?i)[-_ ]*(challenge[-_ ]?\d+|new|added|updates?|later)$", "", name))


def continue_ids(scenario: Path, base: dict, fields: list[dict], offset: int) -> None:
    """New rows of an existing table keep its ID format and never reuse a key."""
    key = next((item for item in fields if item["name"] == base["key"]), None)
    base_key = next(item for item in base["fields"] if item["name"] == base["key"])
    if base_key["type"] != "id":
        return
    if key is None:
        fields.insert(0, dict(base_key))
        key = fields[0]
    else:
        key.update({name: value for name, value in base_key.items() if name in ("type", "prefix")})
    if base["source"] == "generated":
        key["start"] = base_key.get("start", 1) + base["rows"] + offset
        return
    values = [str(row.get(base["key"])) for row in records(data_path(scenario, base))]
    numbered = [match for match in (re.fullmatch(r"(.*?)(\d+)", value) for value in values) if match]
    if numbered:
        last = max(numbered, key=lambda match: int(match[2]))
        key["pattern"] = last[1].replace("{", "{{").replace("}", "}}") + f"{{:0{len(last[2])}d}}"
        key["start"] = int(last[2]) + 1 + offset


def draft_datasets(scenario: Path, held_back: int = 5) -> list[dict]:
    """Real files first, then schema-described data; later-challenge additions extend their base table."""
    datasets = imported_datasets(scenario)
    present = {(base_name(item["name"]), item.get("challenge", 0)) for item in datasets}
    datasets += [item for item in data_schema.intake_datasets(scenario / "input")
                 if (base_name(item["name"]), item.get("challenge", 0)) not in present]
    datasets.sort(key=lambda item: item.get("challenge", 0))
    bases = {base_name(item["name"]): item for item in datasets if not item.get("challenge")}
    added: dict[str, int] = {}
    for item in datasets:
        base = bases.get(base_name(item["name"]))
        challenge = item.get("challenge", 0)
        if not challenge or base is None:
            continue
        item["extends"] = base["name"]
        if item["source"] == "generated":
            name = f"{base_name(item['name'])}-challenge-{challenge:02d}"
            item.update(name=name, file=f"{name}{Path(item['file']).suffix}", key=base["key"])
            offset = added.get(base["name"], 0) + (held_back if base["source"] == "generated" else 0)
            continue_ids(scenario, base, item["fields"], offset)
            added[base["name"]] = added.get(base["name"], 0) + item["rows"]
    names: set[str] = set()
    for item in datasets:
        if item["name"] in names:
            item["name"] = f"{item['name']}-{folder_name(item.get('challenge', 0))}"
        names.add(item["name"])
    if not any(not item.get("challenge") for item in datasets):
        datasets.insert(0, generic_dataset())
    return datasets


def draft_tests(dataset: dict) -> list[dict]:
    """Questions whose answers seed_data.py computes from the data, so they are never guessed."""
    name = dataset["name"]
    key = dataset["key"]
    tests = []
    choice = next((field for field in dataset["fields"] if field["type"] == "choice"), None)
    if choice and choice.get("values"):
        value = choice["values"][0]
        tests.append({"type": "count", "dataset": name, "where": {choice["name"]: value},
                      "prompt": f"How many {name} have {choice['name']} '{value}'? Reply with the number."})
    field = next((item["name"] for item in dataset["fields"]
                  if item["type"] in {"person", "company", "choice", "number", "text"} and item["name"] != key), None)
    keyed = any(item["name"] == key and item["type"] == "id" for item in dataset["fields"])
    if field and keyed:
        tests.append({"type": "lookup", "dataset": name, "row": 2, "field": field,
                      "prompt": f"What is the {field} of {key} {{key}}?"})
    if keyed:
        tests.append({"type": "absent", "dataset": name, "missing": "ZZ-000000",
                      "prompt": f"What is the status of {key} ZZ-000000?"})
    for number, test in enumerate(tests, 1):
        test["id"] = f"T{number}"
        test["challenge"] = 2
    return tests


def draft(scenario: Path, title: str = "", industry: str = "", summary: str = "") -> dict:
    datasets = draft_datasets(scenario)
    title = title or scenario.name.replace("-", " ").title()
    keys = ", ".join(dict.fromkeys(f"{item['key']} for {item.get('extends') or item['name']}" for item in datasets))
    instructions = "\n".join([
        f"You are the {title} assistant.",
        "Answer only from the scenario files available through file search.",
        f"Identify each record by its key ({keys}) and cite it in the answer.",
        "If a record is not in the files, say it was not found. Never guess or invent values.",
        "Keep answers short and ask one question when the request is ambiguous.",
    ])
    initial = [item for item in datasets if not item.get("challenge")]
    counted = next((item for item in initial if any(field["type"] == "choice" for field in item["fields"])),
                   initial[0])
    return {
        "schemaVersion": 1, "title": title, "industry": industry, "summary": summary,
        "learnerStarts": DEFAULT_LEARNER_STARTS, "learnerConnects": DEFAULT_LEARNER_CONNECTS, "data": datasets, "heldBack": 5,
        "agent": {"name": "hack-agent", "instructions": instructions, "tools": ["file_search"]},
        "tests": draft_tests(counted), "learnerPrompts": [], "customAppReason": "",
    }


def shape_problems(spec: dict, scenario: Path) -> list[str]:
    problems = []
    if not spec.get("title"):
        problems.append("Spec needs a title.")
    datasets = {item.get("name"): item for item in spec.get("data", [])}
    if not datasets:
        problems.append("Spec needs at least one dataset.")
    for name, item in datasets.items():
        bad = [field.get("type") for field in item.get("fields", []) if field.get("type") not in FIELD_TYPES]
        if bad:
            problems.append(f"{name}: unsupported field types {bad}.")
        if item.get("key") not in [field.get("name") for field in item.get("fields", [])]:
            problems.append(f"{name}: key '{item.get('key')}' is not a field.")
        if not 0 <= int(item.get("challenge") or 0) <= 3:
            problems.append(f"{name}: challenge must be 0 (from the start) to 3.")
        if not data_path(scenario, item).is_file():
            problems.append(f"{name}: data file {item.get('file')} is missing; run scripts\\seed_data.py.")
    for test in spec.get("tests", []):
        if test.get("type") not in TEST_TYPES:
            problems.append(f"Test {test.get('id')}: unsupported type {test.get('type')}.")
        elif test["type"] != "behavior" and test.get("dataset") not in datasets:
            problems.append(f"Test {test.get('id')}: unknown dataset {test.get('dataset')}.")
        elif test["type"] != "behavior" and \
                int(datasets[test["dataset"]].get("challenge") or 0) > int(test.get("challenge", 2)):
            problems.append(f"Test {test.get('id')}: its data arrives after the challenge.")
        if not test.get("prompt"):
            problems.append(f"Test {test.get('id')}: a prompt is required.")
    if not spec.get("agent", {}).get("instructions"):
        problems.append("Spec needs agent instructions.")
    if learner_starts(spec) not in LEARNER_STARTS:
        problems.append(f"learnerStarts must be one of {', '.join(LEARNER_STARTS)}.")
    if learner_connects(spec) not in LEARNER_CONNECTS:
        problems.append(f"learnerConnects must be one of {', '.join(LEARNER_CONNECTS)}.")
    return problems


def custom_files(scenario: Path) -> list[str]:
    """App files that differ from the shared viewer; each needs a stated reason."""
    source = scenario / "src"
    changed = []
    for path in sorted(source.rglob("*")) if source.is_dir() else []:
        relative = path.relative_to(source)
        parts = {part.lower() for part in relative.parts}
        if (not path.is_file() or parts & BUILD_PARTS or "wwwroot/lib" in relative.as_posix()
                or "wwwroot/images/scenario" in relative.as_posix()):
            continue
        template = TEMPLATE_SOURCE / relative
        if not template.is_file() or not filecmp.cmp(path, template, shallow=False):
            changed.append(relative.as_posix())
    return changed


def private_strings(scenario: Path, spec: dict) -> list[tuple[str, str]]:
    """Text that would reveal answers if it appeared in learner material."""
    allowed = {" ".join(text.split()).lower() for text in spec.get("learnerPrompts", [])}
    found = [("coach test prompt", test["prompt"]) for test in spec.get("tests", []) if test.get("prompt")]
    found += [("agent instruction", line) for line in spec.get("agent", {}).get("instructions", "").splitlines()
              if len(line) >= 30]
    heldback = scenario / "data" / "heldback"
    keys = {item.get("file"): item.get("key") for item in spec.get("data", [])}
    for path in sorted(heldback.rglob("*")) if heldback.is_dir() else []:
        key = keys.get(path.relative_to(heldback).as_posix())
        if key:
            found += [("held-back record", str(row[key])) for row in records(path) if row.get(key)]
    return [(kind, text) for kind, text in found if " ".join(text.split()).lower() not in allowed]


def leak_problems(scenario: Path, learner_folders: list[Path]) -> list[str]:
    spec = load(scenario)
    secrets = [(kind, " ".join(text.split()).lower(), text) for kind, text in private_strings(scenario, spec)]
    problems = []
    for folder in learner_folders:
        for path in sorted(folder.rglob("*")) if folder.is_dir() else []:
            if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
                continue
            content = " ".join(path.read_text(encoding="utf-8-sig", errors="ignore").split()).lower()
            for kind, needle, text in secrets:
                if re.search(rf"(?<![\w-]){re.escape(needle)}(?![\w-])", content):
                    problems.append(f"{path.name} reveals a {kind}: {text[:60]}")
    return problems


PICTURE_SLOTS = ("hero", "story", "signin", "agent")
IMAGE_TAG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)


def picture_problems(scenario: Path) -> list[str]:
    """Every page with a heading needs a marked picture slot, and only library pictures or icons may appear."""
    web = scenario / "src" / "FbcHackApp.Web"
    pages = web / "Pages"
    if not pages.is_dir():
        return []
    problems = []
    for path in sorted(pages.rglob("*.cshtml")):
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        name = path.relative_to(pages).as_posix()
        if path.name.startswith("_") or not re.search(r"(?m)^@page\b", text) or "<h1" not in text.lower():
            continue
        slots = re.findall(r'data-picture-slot="(\w+)"', text)
        if not slots:
            problems.append(f"{name} has no picture slot; add an image marked data-picture-slot "
                            f"({', '.join(PICTURE_SLOTS)}) that uses ~/images/scenario/<slot>.webp.")
        for tag in IMAGE_TAG.findall(text):
            slot = re.search(r'data-picture-slot="(\w+)"', tag)
            source = re.search(r'src="([^"]*)"', tag)
            source = source.group(1) if source else ""
            if slot and (slot.group(1) not in PICTURE_SLOTS or source != f"~/images/scenario/{slot.group(1)}.webp"):
                problems.append(f"{name}: slot {slot.group(1)} must use ~/images/scenario/<{'|'.join(PICTURE_SLOTS)}>.webp.")
            elif not slot and not source.startswith(("~/images/scenario/", "~/lib/fluentui/icons/")):
                problems.append(f"{name}: picture {source or tag[:40]} is not from the industry library or an approved photo.")
    for slot in PICTURE_SLOTS:
        if not (web / "wwwroot" / "images" / "scenario" / f"{slot}.webp").is_file():
            problems.append(f"Picture file {slot}.webp is missing; run apply_images.py or restore the generic set.")
    return problems


def check(scenario: Path) -> list[str]:
    if not (scenario / SPEC_FILE).is_file():
        return [f"{SPEC_FILE} is missing; run scripts\\hack_spec.py draft {scenario.name}."]
    spec = load(scenario)
    problems = shape_problems(spec, scenario)
    problems += picture_problems(scenario)
    changed = custom_files(scenario)
    if changed and not str(spec.get("customAppReason", "")).strip():
        problems.append(f"The shared app was changed ({', '.join(changed[:3])}); record customAppReason "
                        "or return to the shared viewer.")
    packages = scenario / "packages"
    problems += leak_problems(scenario, [packages / "hack", packages / "participant"])
    return problems


def write_new(scenario: Path, **details: str) -> Path | None:
    """Draft the spec once; an edited spec is never replaced."""
    path = scenario / SPEC_FILE
    if path.exists():
        return None
    path.write_text(json.dumps(draft(scenario, **details), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=("draft", "check"))
    parser.add_argument("project")
    args = parser.parse_args()
    scenario = ROOT / "generated-scenarios" / args.project
    try:
        if not scenario.is_dir():
            raise ValueError(f"No scenario workspace named {args.project}.")
        if args.command == "draft":
            path = write_new(scenario)
            print(f"Drafted {path}" if path else f"Kept the existing {SPEC_FILE}.")
            return 0
        problems = check(scenario)
    except (OSError, ValueError, KeyError) as error:
        print(f"Spec check stopped: {error}", file=sys.stderr)
        return 1
    print("\n".join(f"CHECK {problem}" for problem in problems) or "Spec, app and learner material passed.")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
