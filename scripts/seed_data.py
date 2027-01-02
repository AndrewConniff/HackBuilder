"""Write the synthetic data described by hack-spec.json and coach-only expected results.

    python scripts\\seed_data.py <slug>

Data is always built: repeatable, with edge cases and a held-back set. Data introduced in a later challenge
goes to data\\challenge-NN with an Upload-Data.ps1. Existing files are never replaced.
"""

from __future__ import annotations

import argparse
import csv
import datetime
import json
import random
import sys
from pathlib import Path

import hack_spec

ROOT = Path(__file__).resolve().parents[1]
BASE_DATE = datetime.date(2025, 1, 6)
EXPECTED_FILE = "tests/coach/expected-results.json"
UPLOAD_SCRIPT = "Upload-Data.ps1"
NOT_FOUND = ["not found", "no record", "could not find", "couldn't find", "cannot find", "can't find",
             "does not exist", "doesn't exist", "no information", "not in the", "no matching"]


def identities(filename: str, column: str) -> list[str]:
    with (ROOT / filename).open(encoding="utf-8-sig", newline="") as handle:
        return [row[column].strip() for row in csv.DictReader(handle) if row.get(column)]


def generate(dataset: dict, total: int, seed: str, references: dict[str, list] | None = None) -> list[dict]:
    """Rows 1-2 hold the minimum and maximum, row 3 a blank optional field, rows 4-5 a repeated person."""
    rng = random.Random(seed)
    people = identities("fictitious_people_names.csv", "FullName")
    native = identities("fictitious_people_names.csv", "FullNameNative")
    companies = identities("fictitious_company_names.csv", "Company Name")
    rows = [{} for _ in range(total)]
    for field in dataset["fields"]:
        name, kind = field["name"], field["type"]
        values = field.get("values") or []
        linked = (references or {}).get(name)
        for index, row in enumerate(rows):
            if linked:
                value = rng.choice(linked)
            elif kind == "id":
                number = int(field.get("start", 1)) + index
                value = field["pattern"].format(number) if field.get("pattern") \
                    else f"{field.get('prefix') or name[:3].upper()}-{number:04d}"
            elif kind == "choice":
                value = values[index % len(values)] if index < len(values) else rng.choice(values)
            elif kind == "number":
                low, high = field.get("min", 0), field.get("max", 1000)
                decimals = int(field.get("decimals", 0))
                value = low if index == 0 else high if index == 1 else rng.uniform(low, high)
                value = round(float(value), decimals) if decimals else int(round(value))
            elif kind == "date":
                value = (BASE_DATE + datetime.timedelta(days=rng.randrange(365))).isoformat()
            elif kind == "time":
                value = f"{rng.randrange(6, 22):02d}:{rng.choice((0, 15, 30, 45)):02d}"
            elif kind == "person":
                value = rng.choice(people)
            elif kind == "company":
                value = rng.choice(companies)
            else:
                value = rng.choice(values) if values else f"{name.capitalize()} for record {index + 1}"
            row[name] = value
        if field.get("optional") and total > 2:
            rows[2][name] = ""
        if kind == "person" and total > 4:
            rows[4][name] = rows[3][name]
            if total > 5:
                rows[5][name] = rng.choice([item for item in native if not item.isascii()] or native)
    return rows


def write_rows(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix.lower() == ".json":
        path.write_text(json.dumps(rows, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        return
    with path.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def links(dataset: dict, datasets: list[dict]) -> list[tuple[str, dict]]:
    """Fields that name another table's ID, such as customerId on a tickets table."""
    names = {field["name"] for field in dataset["fields"] if field["name"] != dataset["key"]}
    return [(other["key"], other) for other in datasets
            if other is not dataset and other["key"] in names and not other.get("extends")
            and int(other.get("challenge") or 0) <= int(dataset.get("challenge") or 0)]


def references(scenario: Path, dataset: dict, datasets: list[dict]) -> dict[str, list]:
    found = {}
    for name, parent in links(dataset, datasets):
        path = hack_spec.data_path(scenario, parent)
        values = [row.get(name) for row in hack_spec.records(path)] if path.is_file() else []
        if values:
            found[name] = values
    return found


def generate_data(scenario: Path, spec: dict) -> list[str]:
    written = []
    held = int(spec.get("heldBack", 0))
    order = sorted(spec["data"], key=lambda item: (int(item.get("challenge") or 0), len(links(item, spec["data"]))))
    for dataset in order:
        if dataset.get("source") != "generated":
            continue
        target = hack_spec.data_path(scenario, dataset)
        if target.exists():
            continue
        if target.suffix.lower() not in {".json", ".csv"}:
            raise ValueError(f"{dataset['name']}: generated data must be .json or .csv.")
        count = int(dataset.get("rows", 40))
        extra = 0 if dataset.get("challenge") else held
        rows = generate(dataset, count + extra, f"{spec['title']}/{dataset['name']}",
                        references(scenario, dataset, spec["data"]))
        write_rows(target, rows[:count])
        written.append(target.relative_to(scenario).as_posix())
        heldback = scenario / "data" / "heldback" / dataset["file"]
        if extra and not heldback.exists():
            write_rows(heldback, rows[count:])
            written.append(heldback.relative_to(scenario).as_posix())
    return written


def upload_script(challenge: int) -> str:
    return f"""<#
.SYNOPSIS
    Loads the data introduced in challenge {challenge}. Run it when the challenge asks for it.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$ResourceGroup,
    [string]$SubscriptionId = '',
    [string]$AgentName = ''
)
$ErrorActionPreference = 'Stop'
$deploy = Join-Path -Path $PSScriptRoot -ChildPath '../../deploy/deploy_hack.py'
$arguments = @($deploy, '--challenge', '{challenge}', '--resource-group', $ResourceGroup)
if ($SubscriptionId) {{ $arguments += @('--subscription', $SubscriptionId) }}
if ($AgentName) {{ $arguments += @('--agent', $AgentName) }}
& python @arguments
if ($LASTEXITCODE -ne 0) {{ throw 'Loading the challenge data failed; fix the reported problem and rerun.' }}
"""


def write_upload_scripts(scenario: Path) -> list[str]:
    written = []
    for challenge, folder in hack_spec.challenge_folders(scenario):
        script = folder / UPLOAD_SCRIPT
        if not script.exists():
            script.write_text(upload_script(challenge), encoding="utf-8")
            written.append(script.relative_to(scenario).as_posix())
    return written


def expected_result(test: dict, rows: list[dict], key: str) -> dict:
    """Answer each test from the participant data so coaches never work from guesses."""
    result = {"id": test["id"], "challenge": test.get("challenge", 2), "prompt": test["prompt"],
              "expect": [], "expectAny": [], "reject": []}
    if test["type"] == "count":
        matches = [row for row in rows if all(str(row.get(name)) == str(value)
                                              for name, value in test.get("where", {}).items())]
        result["expect"] = [str(len(matches))]
    elif test["type"] == "lookup":
        row = next((item for item in rows if test.get("key") and str(item.get(key)) == str(test["key"])), None)
        row = row or rows[int(test.get("row", 0)) % len(rows)]
        result["prompt"] = test["prompt"].replace("{key}", str(row.get(key)))
        result["expect"] = [str(row.get(test["field"]) or "")]
        result["record"] = str(row.get(key))
    elif test["type"] == "absent":
        result["expectAny"] = NOT_FOUND
    else:
        result["expect"] = list(test.get("expect", []))
        result["expectAny"] = list(test.get("expectAny", []))
    result["reject"] = list(test.get("reject", []))
    result["expect"] = [value for value in result["expect"] if value]
    return result


def expected_results(scenario: Path, spec: dict) -> list[dict]:
    """Learners at challenge N see data up to N; the coach environment holds everything (expectAll)."""
    datasets = {item["name"]: item for item in spec["data"]}
    results = []
    for test in spec.get("tests", []):
        dataset = datasets.get(test.get("dataset"))
        parts = [dataset] + [item for item in spec["data"] if item.get("extends") == test.get("dataset")] \
            if dataset else []
        loaded = [(int(item.get("challenge") or 0), hack_spec.records(hack_spec.data_path(scenario, item)))
                  for item in parts]
        rows = [row for challenge, part in loaded for row in part if challenge <= int(test.get("challenge", 2))]
        if test["type"] != "behavior" and not rows:
            raise ValueError(f"Test {test.get('id')} needs tabular data in {test.get('dataset')}.")
        key = dataset["key"] if dataset else ""
        result = expected_result(test, rows, key)
        everything = [row for _, part in loaded for row in part]
        if test["type"] == "count" and len(everything) != len(rows):
            full = expected_result(test, everything, key)["expect"]
            if full != result["expect"]:
                result["expectAll"] = full
        results.append(result)
    return results


def seed(scenario: Path) -> dict:
    spec = hack_spec.load(scenario)
    written = generate_data(scenario, spec) + write_upload_scripts(scenario)
    path = scenario / EXPECTED_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    results = expected_results(scenario, spec)
    path.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"written": written, "expected": len(results), "file": EXPECTED_FILE}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project")
    args = parser.parse_args()
    scenario = ROOT / "generated-scenarios" / args.project
    try:
        report = seed(scenario)
    except (OSError, ValueError, KeyError) as error:
        print(f"Seed data stopped: {error}", file=sys.stderr)
        return 1
    for name in report["written"]:
        print(f"Wrote {name}")
    print(f"Wrote {report['expected']} coach-only expected results to {report['file']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
