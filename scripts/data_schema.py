"""Read the data schemas an intake supplies, so the builder can generate the data they describe.

Accepted: JSON Schema, field-list JSON ({"datasets": [{"name", "fields": [...]}]}), data dictionaries
(CSV, Excel or Markdown files named like *schema* or *dictionary*) and header-only CSV or Excel files.
Files under a challenge-N folder describe data introduced in that challenge.
"""

from __future__ import annotations

import csv
import io
import json
import re
from pathlib import Path

CHALLENGE_FOLDER = re.compile(r"(?:^|/)challenge[-_ ]?0?([1-9])(?=/|[-_. ])", re.IGNORECASE)
DICTIONARY_NAME = re.compile(r"schema|dictionary|data[-_ ]?model|field[-_ ]?list", re.IGNORECASE)
NAME_COLUMNS = ("field", "column", "name", "attribute", "field name", "column name")
TYPE_COLUMNS = ("type", "data type", "datatype", "data_type")
GROUP_COLUMNS = ("dataset", "table", "entity", "file")
VALUE_COLUMNS = ("values", "allowed values", "enum", "allowed_values")
CHOICES = {"status": ["Open", "In review", "Closed"], "priority": ["Low", "Medium", "High"],
           "severity": ["Low", "Medium", "High"], "category": ["Standard", "Express", "Custom"],
           "type": ["Standard", "Express", "Custom"]}


def challenge_of(relative: str) -> int:
    """The challenge that introduces a file, from a challenge-N folder or file name; 0 means from the start."""
    match = CHALLENGE_FOLDER.search(relative.replace("\\", "/"))
    return int(match[1]) if match else 0


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "data"


def field(name: str, kind: str = "", **extra) -> dict:
    """Map a declared type, or else the column name, to a generator field type."""
    kind = kind.lower().strip()
    result = {"name": name}
    lowered = name.lower().replace("_", " ")
    if extra.get("values"):
        return {**result, "type": "choice", **extra}
    if kind in ("person", "company", "choice", "date", "time", "id"):
        prefix = {"prefix": slug(re.sub(r"(?i)[_ ]?id$", "", name) or "rec")[:4].upper()} if kind == "id" else {}
        if kind == "choice":
            prefix = {"values": next((values for key, values in CHOICES.items() if key in lowered),
                                     CHOICES["category"])}
        return {**result, "type": kind, **prefix, **extra}
    if re.match(r"(bool|boolean|bit)$", kind):
        return {**result, "type": "choice", "values": [True, False], **extra}
    if re.match(r"(guid|uuid|id|identifier|key)$", kind) or re.search(r"(^id$|_id$|[a-z]Id$|ID$| id$)", name):
        return {**result, "type": "id", "prefix": slug(re.sub(r"(?i)[_ ]?id$", "", name) or "rec")[:4].upper(), **extra}
    if re.match(r"(date|datetime|timestamp|date-time)", kind) or re.search(r"date|timestamp|( on| at)$", lowered) \
            or re.search(r"[a-z](On|At)$", name):
        return {**result, "type": "date", **extra}
    if kind == "time" or re.search(r"(?<!date)time$", lowered):
        return {**result, "type": "time", **extra}
    if re.match(r"(int|integer|number|numeric|decimal|float|double|money|currency)", kind):
        if re.match(r"(number|decimal|float|double|money|currency|numeric)", kind):
            extra.setdefault("decimals", 2)
        return {**result, "type": "number", **extra}
    if re.match(r"(enum|category|choice|picklist)$", kind):
        default = next((values for key, values in CHOICES.items() if key in lowered), CHOICES["category"])
        return {**result, "type": "choice", "values": default, **extra}
    if re.search(r"owner|assignee|contact|person|manager|reviewer|employee|(submitted|assigned|created) ?by|"
                 r"full ?name|customer ?name|^name$", lowered):
        return {**result, "type": "person", **extra}
    if re.search(r"company|supplier|vendor|organi[sz]ation|customer$|client$|account name", lowered):
        return {**result, "type": "company", **extra}
    if kind in ("", "string", "text", "varchar", "nvarchar", "char"):
        choice = next((values for key, values in CHOICES.items() if lowered.endswith(key)), None)
        if choice:
            return {**result, "type": "choice", "values": choice, **extra}
        if not kind and re.search(r"amount|total|count|qty|quantity|price|cost|score|hours|rate|balance|headcount",
                                  lowered):
            return {**result, "type": "number", **extra}
    return {**result, "type": "text", **extra}


def dataset(name: str, fields: list[dict], challenge: int, suffix: str = ".json", rows: int | None = None) -> dict:
    singular = slug(name).rstrip("s")
    ids = [item["name"] for item in fields if item["type"] == "id"]
    key = next((item for item in ids if singular and singular in item.lower()), ids[0] if ids else None)
    result = {"name": name, "file": f"{slug(name)}{suffix}", "source": "generated",
              "key": key or fields[0]["name"], "rows": int(rows or (10 if challenge else 40)), "fields": fields}
    if challenge:
        result["challenge"] = challenge
    return result


def from_property(name: str, spec: dict, required: list) -> dict:
    kind = spec.get("type")
    kind = next((item for item in kind if item != "null"), "") if isinstance(kind, list) else kind or ""
    extra = {}
    if spec.get("enum"):
        extra["values"] = spec["enum"]
    if spec.get("format") in ("date", "date-time", "time"):
        kind = spec["format"]
    for source, target in (("minimum", "min"), ("maximum", "max")):
        if source in spec:
            extra[target] = spec[source]
    if required and name not in required:
        extra["optional"] = True
    if kind == "integer":
        result = field(name, "integer", **extra)
        return result
    return field(name, str(kind), **extra)


def object_fields(schema: dict) -> list[dict]:
    required = schema.get("required") or []
    return [from_property(name, spec if isinstance(spec, dict) else {}, required)
            for name, spec in (schema.get("properties") or {}).items()
            if not (isinstance(spec, dict) and spec.get("type") in ("object", "array"))]


def from_json_schema(schema: dict, name: str, challenge: int) -> list[dict]:
    items = schema.get("items")
    if schema.get("type") == "array" and isinstance(items, dict):
        return [dataset(schema.get("title") or name, object_fields(items), challenge, rows=schema.get("minItems"))]
    tables = {key: value["items"] for key, value in (schema.get("properties") or {}).items()
              if isinstance(value, dict) and value.get("type") == "array" and isinstance(value.get("items"), dict)}
    tables = tables or (schema.get("$defs") or schema.get("definitions") or {} if not schema.get("properties") else {})
    if tables:
        return [dataset(key, object_fields(value), challenge) for key, value in tables.items() if object_fields(value)]
    fields = object_fields(schema)
    return [dataset(schema.get("title") or name, fields, challenge)] if fields else []


def listed_field(item) -> dict | None:
    if isinstance(item, str):
        return field(item)
    if not isinstance(item, dict):
        return None
    name = item.get("name") or item.get("column") or item.get("field")
    if not name:
        return None
    extra = {}
    values = item.get("values") or item.get("enum") or item.get("allowedValues")
    if values:
        extra["values"] = values
    extra.update({key: item[key] for key in ("min", "max", "optional") if key in item})
    return field(str(name), str(item.get("type") or item.get("dataType") or ""), **extra)


def from_field_list(document: dict, name: str, challenge: int) -> list[dict]:
    tables = next((document[key] for key in ("datasets", "tables", "entities") if isinstance(document.get(key), list)),
                  [document] if isinstance(document.get("fields") or document.get("columns"), list) else [])
    result = []
    for table in tables:
        if not isinstance(table, dict):
            return []
        listed = table.get("fields") or table.get("columns")
        if not isinstance(listed, list):
            return []
        fields = [item for item in (listed_field(entry) for entry in listed) if item]
        if fields:
            result.append(dataset(str(table.get("name") or name), fields,
                                  int(table.get("challenge") or challenge), rows=table.get("rows")))
    return result


def column(header: list[str], names: tuple[str, ...]) -> str | None:
    return next((item for item in header if item.lower().strip() in names), None)


def from_dictionary(rows: list[dict], name: str, challenge: int) -> list[dict]:
    header = list(rows[0]) if rows else []
    name_column, type_column = column(header, NAME_COLUMNS), column(header, TYPE_COLUMNS)
    if not name_column or not type_column:
        return []
    group_column, value_column = column(header, GROUP_COLUMNS), column(header, VALUE_COLUMNS)
    groups: dict[tuple, list] = {}
    for row in rows:
        if not str(row.get(name_column) or "").strip():
            continue
        table = str(row.get(group_column) or name).strip() if group_column else name
        later = int(re.sub(r"\D", "", str(row.get("challenge") or "")) or challenge)
        values = [item.strip() for item in re.split(r"[;|,]", str(row.get(value_column) or "")) if item.strip()] \
            if value_column else []
        extra = {"values": values} if values else {}
        groups.setdefault((table, later), []).append(
            field(str(row[name_column]).strip(), str(row.get(type_column) or ""), **extra))
    return [dataset(table, fields, later) for (table, later), fields in groups.items()]


def markdown_tables(text: str, name: str) -> list[tuple[str, list[dict]]]:
    found, heading, header, rows = [], name, None, []
    for line in [*text.splitlines(), ""]:
        stripped = line.strip()
        if stripped.startswith("|"):
            cells = [cell.strip().strip("`") for cell in stripped.strip("|").split("|")]
            if header is None:
                header = cells
            elif not all(set(cell) <= {"-", ":", " "} for cell in cells):
                rows.append(dict(zip(header, cells)))
            continue
        if header is not None:
            found.append((heading, rows))
            header, rows = None, []
        if stripped.startswith("#"):
            heading = stripped.lstrip("# ").strip()
    return found


def excel_sheets(path: Path) -> list[tuple[str, list[list]]]:
    import openpyxl

    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        return [(sheet.title, [list(row) for row in sheet.iter_rows(values_only=True)])
                for sheet in workbook.worksheets]
    finally:
        workbook.close()


def read(path: Path, relative: str) -> list[dict]:
    """Datasets described by a schema file; an empty list means the file is ordinary data or text."""
    suffix = path.suffix.lower()
    challenge = challenge_of(relative)
    name = re.sub(r"(?i)[-_. ]*(schema|data[-_ ]?dictionary|dictionary|data[-_ ]?model|field[-_ ]?list)$",
                  "", path.stem) or path.stem
    name = re.sub(r"(?i)^challenge[-_ ]?\d[-_ ]*", "", name) or name
    try:
        if suffix == ".json":
            document = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(document, dict):
                return []
            if "json-schema" in str(document.get("$schema", "")) or isinstance(document.get("properties"), dict) \
                    and document.get("type") == "object" or document.get("type") == "array" and "items" in document:
                return from_json_schema(document, name, challenge)
            return from_field_list(document, name, challenge)
        if suffix in (".md", ".markdown") and DICTIONARY_NAME.search(path.stem):
            tables = markdown_tables(path.read_text(encoding="utf-8-sig"), name)
            return [item for heading, rows in tables for item in from_dictionary(rows, heading, challenge)]
        if suffix in (".csv", ".tsv"):
            text = path.read_text(encoding="utf-8-sig")
            delimiter = "\t" if suffix == ".tsv" else max(",;|\t", key=text.split("\n", 1)[0].count)
            rows = [row for row in csv.reader(io.StringIO(text, newline=""), delimiter=delimiter) if any(row)]
            if not rows:
                return []
            if DICTIONARY_NAME.search(path.stem):
                return from_dictionary([dict(zip(rows[0], row)) for row in rows[1:]], name, challenge)
            if len(rows) == 1 and len(rows[0]) > 1:
                return [dataset(name, [field(item) for item in rows[0] if item], challenge, ".csv")]
        if suffix in (".xlsx", ".xlsm"):
            sheets = [(title, rows) for title, rows in excel_sheets(path) if rows]
            if DICTIONARY_NAME.search(path.stem):
                return [item for title, rows in sheets for item in from_dictionary(
                    [dict(zip([str(cell or "") for cell in rows[0]], row)) for row in rows[1:]],
                    title if len(sheets) > 1 else name, challenge)]
            if sheets and all(len(rows) == 1 for _, rows in sheets):
                return [dataset(title if len(sheets) > 1 else name,
                                [field(str(cell)) for cell in rows[0] if cell], challenge, ".csv")
                        for title, rows in sheets]
    except (ImportError, UnicodeDecodeError, ValueError, TypeError, csv.Error, AttributeError):
        return []
    return []


def intake_datasets(input_folder: Path) -> list[dict]:
    found = []
    for path in sorted(input_folder.rglob("*")) if input_folder.is_dir() else []:
        if path.is_file() and path.name.lower() not in ("request.json", "scenario_request.json"):
            found += read(path, path.relative_to(input_folder).as_posix())
    return found
