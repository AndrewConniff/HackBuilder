"""Prepare an explicit synthetic JSON/CSV fixture without contacting Azure."""

from __future__ import annotations

import argparse
import csv
import io
import json
import sys
from pathlib import Path


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"Nonstandard JSON number: {value}")


def read_records(path: Path, collection: str | None = None) -> tuple[str, list[dict[str, object]]]:
    """Keep JSON text and CSV field values intact; reject ambiguous or malformed records."""
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        payload = json.loads(text, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
        if collection is not None:
            if not isinstance(payload, dict) or collection not in payload:
                raise ValueError(f"JSON collection field not found: {collection}")
            selected = payload[collection]
        else:
            selected = payload
        rows = [selected] if isinstance(selected, dict) else selected
    elif path.suffix.lower() == ".csv":
        if collection is not None:
            raise ValueError("--collection applies only to JSON objects.")
        reader = csv.DictReader(io.StringIO(text, newline=""))
        headers = reader.fieldnames
        if not headers or any(not field.strip() for field in headers) or len(set(headers)) != len(headers):
            raise ValueError("CSV needs distinct, nonempty column names.")
        rows = []
        for number, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"CSV row {number} does not match the header column count.")
            rows.append(row)
        text = json.dumps(rows, ensure_ascii=False, indent=2) + "\n"
    else:
        raise ValueError("Choose one explicit .json or .csv synthetic input file.")
    if not isinstance(rows, list) or not rows or any(not isinstance(row, dict) for row in rows):
        raise ValueError("The selected dataset must contain at least one object record.")
    return text, rows


def prepare(source: Path, output: Path, required: list[str], collection: str | None = None) -> int:
    """Validate selected fields and create a new asset; never overwrite another file."""
    text, rows = read_records(source, collection)
    if output.suffix.lower() != ".json":
        raise ValueError("Output must have a .json extension.")
    for number, row in enumerate(rows, 1):
        missing = [field for field in required if field not in row or row[field] is None or row[field] == ""]
        if missing:
            raise ValueError(f"Record {number} is missing required fields: {', '.join(missing)}")
    with output.open("x", encoding="utf-8", newline="") as stream:
        stream.write(text)
    return len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True, help="New .json file in an existing folder.")
    parser.add_argument("--required-field", action="append", default=[])
    parser.add_argument("--collection", help="Top-level JSON record collection; the complete input is preserved.")
    args = parser.parse_args()
    try:
        count = prepare(args.input, args.output, args.required_field, args.collection)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Fixture preparation failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"status": "prepared-locally", "recordCount": count, "output": str(args.output)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
