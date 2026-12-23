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

MAX_BYTES = 25 * 1024 * 1024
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
    if not isinstance(value, str) or len(value) > (MAX_BYTES * 4 // 3 + 8):
        raise ValueError("Input data exceeds the 25 MiB limit.")
    try:
        return base64.b64decode(value, validate=True)
    except ValueError as error:
        raise ValueError("Input data is not valid base64.") from error


def unpack(data: dict) -> tuple[str, dict[str, bytes]]:
    name = data.get("name")
    if not isinstance(name, str) or "/" in name or "\\" in name:
        raise ValueError("Provide the original folder or ZIP file name.")
    slug = name[:-4] if name.lower().endswith(".zip") else name
    if not scenario_catalog.valid_slug(slug):
        raise ValueError("The folder or ZIP name must be a lowercase project slug of at most 40 characters.")
    files: dict[str, bytes] = {}
    seen: set[str] = set()

    def add(path: str, content: bytes) -> None:
        path = _path(path)
        key = path.casefold()
        if key in seen:
            raise ValueError(f"Duplicate input path: {path}")
        seen.add(key)
        files[path] = content
        if len(files) > MAX_FILES or sum(map(len, files.values())) > MAX_BYTES:
            raise ValueError("Input exceeds the 1000-file / 25 MiB limit.")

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
                    if entry.flag_bits & 1 or entry.file_size > MAX_BYTES:
                        raise ValueError("Encrypted or oversized ZIP entries are not supported.")
                    if sum(map(len, files.values())) + entry.file_size > MAX_BYTES:
                        raise ValueError("Uncompressed input exceeds the 25 MiB limit.")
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
    else:
        raise ValueError("Choose a ZIP archive or folder.")
    if "demo-deploy-intake/01-requirements.md" not in files and files:
        roots = {path.split("/", 1)[0] for path in files}
        if len(roots) == 1 and all("/" in path for path in files):
            prefix = roots.pop() + "/"
            files = {path[len(prefix):]: content for path, content in files.items()}
    if "demo-deploy-intake/01-requirements.md" not in files:
        raise ValueError("Input must contain demo-deploy-intake/01-requirements.md.")
    lowered = {path.casefold() for path in files}
    for path in files:
        parts = path.split("/")
        if any("/".join(parts[:index]).casefold() in lowered for index in range(1, len(parts))):
            raise ValueError(f"An input file conflicts with a directory: {path}")
    return slug, files


def request(root: Path, slug: str, files: dict[str, bytes]) -> dict:
    content = files.get("demo-deploy-intake/request.json")
    try:
        supplied = json.loads(content.decode("utf-8-sig")) if content else {}
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ValueError("The intake request.json must be UTF-8 JSON.") from error
    if not isinstance(supplied, dict):
        raise ValueError("The intake request.json must be a JSON object.")
    try:
        requirements = files["demo-deploy-intake/01-requirements.md"].decode("utf-8-sig")
    except UnicodeDecodeError as error:
        raise ValueError("Requirements must be UTF-8 text.") from error
    if not requirements.strip():
        raise ValueError("The intake requirements file must not be empty.")
    industry = supplied.get("industry")
    if industry is not None and not isinstance(industry, str):
        raise ValueError("The intake industry must be text.")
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
        raise ValueError("The intake prompt must be 1-6000 characters.")
    units = supplied.get("businessUnits")
    if units is not None:
        units = scenario_catalog.business_units(units)
    return {
        "schemaVersion": 1, "projectSlug": slug, "prompt": prompt.strip(),
        "industry": industry, "sourceIndustry": supplied.get("industry"),
        "businessUnits": units, "services": [], "pillars": [], "domains": [],
        "agenticPattern": "ai-decides", "intakeMode": "build",
        "resourceRestrictionProfile": "fbc", "inputPath": "input",
    }
