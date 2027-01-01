"""Validate imported scenario inputs before creating a workspace."""

from __future__ import annotations

import base64
import csv
import io
import json
import re
import stat
import zipfile
from pathlib import PurePosixPath, Path

import scenario_catalog

MAX_FILES = 1000


def _path(name: object) -> str:
    if not isinstance(name, str) or not name or "\\" in name or ":" in name:
        raise ValueError("Input file paths must be relative paths without backslashes or drive names.")
    parts = name.split("/")
    if any(not part or part in {".", ".."} or part.endswith((" ", "."))
           or any(ord(char) < 32 or char in '<>"|?*' for char in part) for part in parts):
        raise ValueError("Input file paths contain an unsafe component.")
    if any(re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", part) for part in parts):
        raise ValueError("Input file paths contain a reserved Windows name.")
    return str(PurePosixPath(name))


def _decode(value: object) -> bytes:
    if not isinstance(value, str):
        raise ValueError("Input data must be base64 text.")
    try:
        return base64.b64decode(value, validate=True)
    except ValueError as error:
        raise ValueError("Input data is not valid base64.") from error


def unpack(data: dict) -> tuple[str, dict[str, bytes]]:
    name = data.get("name")
    if not isinstance(name, str) or "/" in name or "\\" in name:
        raise ValueError("Provide the original folder or ZIP file name.")
    slug = data.get("projectSlug", name[:-4] if name.lower().endswith(".zip") else name)
    if not scenario_catalog.valid_slug(slug):
        raise ValueError("The project identifier must be at most 40 lowercase letters, numbers and single hyphens.")
    files: dict[str, bytes] = {}
    seen: set[str] = set()

    def add(path: str, content: bytes) -> None:
        path = _path(path)
        key = path.casefold()
        if key in seen:
            raise ValueError(f"Duplicate input path: {path}")
        seen.add(key)
        files[path] = content
        if len(files) > MAX_FILES:
            raise ValueError("Input exceeds the 1000-file limit.")

    if data.get("kind") == "zip":
        try:
            with zipfile.ZipFile(io.BytesIO(_decode(data.get("content")))) as archive:
                entries = archive.infolist()
                if len(entries) > MAX_FILES * 2:
                    raise ValueError("ZIP contains too many entries.")
                for entry in entries:
                    path = entry.filename.rstrip("/")
                    _path(path)
                    if stat.S_ISLNK(entry.external_attr >> 16):
                        raise ValueError("ZIP symbolic links are not supported.")
                    if entry.is_dir():
                        continue
                    if entry.flag_bits & 1:
                        raise ValueError("Encrypted ZIP entries are not supported.")
                    add(path, archive.read(entry))
        except (zipfile.BadZipFile, RuntimeError) as error:
            raise ValueError("Cannot read the supplied ZIP archive.") from error
    elif data.get("kind") == "folder":
        entries = data.get("files")
        if not isinstance(entries, list) or not 1 <= len(entries) <= MAX_FILES:
            raise ValueError("Choose a nonempty folder containing at most 1000 files.")
        for entry in entries:
            if not isinstance(entry, dict):
                raise ValueError("Invalid folder entry.")
            add(entry.get("path"), _decode(entry.get("content")))
        prefix = name + "/"
        if all(path.startswith(prefix) for path in files):
            files = {path[len(prefix):]: content for path, content in files.items()}
    else:
        raise ValueError("Choose a ZIP archive or folder.")
    if not any(path.lower().endswith(".md") for path in files):
        raise ValueError("Input must contain at least one Markdown (.md) file.")
    lowered = {path.casefold() for path in files}
    for path in files:
        parts = path.split("/")
        if any("/".join(parts[:index]).casefold() in lowered for index in range(1, len(parts))):
            raise ValueError(f"An input file conflicts with a directory: {path}")
    return slug, files


def request(root: Path, slug: str, files: dict[str, bytes]) -> dict:
    warnings = []
    supplied = {}
    metadata_paths = [path for path in files if path == "demo-deploy-intake/request.json"
                      or path.endswith("/demo-deploy-intake/request.json")]
    if len(metadata_paths) > 1:
        warnings.append("Multiple legacy intake request files were found; review them for conflicts.")
    elif metadata_paths:
        path = metadata_paths[0]
        try:
            metadata = json.loads(files[path].decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            warnings.append(f"Cannot read optional intake metadata in {path}; review the original file.")
        else:
            if isinstance(metadata, dict):
                supplied = metadata
            else:
                warnings.append(f"Optional intake metadata in {path} is not a JSON object; review the original file.")
    source_industry = supplied.get("industry")
    industry = source_industry
    if industry is not None and not isinstance(industry, str):
        warnings.append("The optional intake industry is not text; review the original metadata.")
        source_industry = None
        industry = None
    with (root / "microsoft_industry_verticals.csv").open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream))
    industries = {row["Industry"] for row in rows}
    if industry not in industries:
        matches = {row["Industry"] for row in rows
                   if isinstance(industry, str) and industry.casefold() == row["Vertical"].casefold()}
        industry = next(iter(matches)) if len(matches) == 1 else None
    prompt = supplied.get("prompt")
    if prompt is None:
        prompt = "Read the imported requirements and data to define this scenario."
    elif not isinstance(prompt, str) or not 1 <= len(prompt.strip()) <= 6000:
        warnings.append("The optional intake prompt is invalid; review the original metadata.")
        prompt = "Read the imported requirements and data to define this scenario."
    units = supplied.get("businessUnits")
    if units is not None:
        try:
            units = scenario_catalog.business_units(units)
        except ValueError as error:
            warnings.append(f"Invalid optional business units: {error} Review the original metadata.")
            units = None
    return {
        "schemaVersion": 1, "projectSlug": slug, "prompt": prompt.strip(),
        "industry": industry, "sourceIndustry": source_industry,
        "businessUnits": units, "services": [], "domains": [],
        "agenticPattern": "ai-decides", "intakeMode": "build",
        "resourceRestrictionProfile": "fbc", "inputPath": "input",
        "intakeWarnings": warnings, "targetPlatform": declared_platform(files),
    }


def declared_platform(files: dict[str, bytes]) -> str | None:
    """Read the target platform the intake tool declares in its request files, if any."""
    for path in sorted(files):
        if PurePosixPath(path).name not in {"request.json", "scenario_request.json"}:
            continue
        try:
            value = json.loads(files[path].decode("utf-8-sig"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue
        if isinstance(value, dict):
            for key in ("hackType", "targetPlatform"):
                if isinstance(value.get(key), str) and value[key].strip():
                    return value[key].strip()
    return None
