"""Read-only preview of an existing Skillable repository for publication testing."""

from __future__ import annotations

import argparse
import hashlib
import http.client
import io
import ipaddress
import json
import re
import socket
import ssl
import stat
import sys
import zipfile
from pathlib import Path
from urllib.parse import urljoin, urlsplit

import intake_import
import skillable_delivery

MAX_FILES = 1000
MAX_BYTES = 30 * 1024 * 1024
AUDIENCES = ("Challenger", "Coach")


class PublicHTTPSConnection(http.client.HTTPSConnection):
    def connect(self) -> None:
        addresses = socket.getaddrinfo(self.host, self.port, type=socket.SOCK_STREAM)
        if not addresses or any(not ipaddress.ip_address(item[4][0]).is_global for item in addresses):
            raise ValueError("The HTTPS host must resolve only to public addresses.")
        failure = None
        for item in addresses[:4]:
            connection = None
            try:
                timeout = min(self.timeout, 5) if isinstance(self.timeout, (int, float)) else 5
                connection = socket.create_connection((item[4][0], self.port), timeout)
                self.sock = self._context.wrap_socket(connection, server_hostname=self.host)
                return
            except OSError as error:
                if connection is not None:
                    connection.close()
                failure = error
        raise OSError("Cannot establish a secure connection to the public source.") from failure


def download_archive(url: str) -> dict[str, bytes]:
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
            or parsed.port not in (None, 443) or parsed.query or parsed.fragment):
        raise ValueError("Use a public HTTPS repository or ZIP URL without credentials or query parameters.")
    if parsed.hostname == "github.com" and re.fullmatch(r"/[^/]+/[^/]+/?", parsed.path):
        owner, repository = parsed.path.strip("/").split("/")
        repository = repository.removesuffix(".git")
        url = f"https://api.github.com/repos/{owner}/{repository}/zipball"
    for _ in range(5):
        parsed = urlsplit(url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password
                or parsed.port not in (None, 443) or parsed.fragment or parsed.query):
            raise ValueError("Use a public HTTPS repository or ZIP URL without credentials or query parameters.")
        connection = PublicHTTPSConnection(parsed.hostname, 443, timeout=20, context=ssl.create_default_context())
        try:
            connection.request("GET", parsed.path or "/", headers={"User-Agent": "FBC-Builder-Test-Preview"})
            response = connection.getresponse()
            if response.status in {301, 302, 303, 307, 308}:
                location = response.getheader("Location")
                if not location:
                    raise ValueError("The HTTPS source returned a redirect without a location.")
                url = urljoin(url, location)
                continue
            if response.status != 200:
                raise ValueError(f"The HTTPS source returned HTTP {response.status}.")
            data = response.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError("The HTTPS archive exceeds the 30 MiB limit.")
        finally:
            connection.close()
        break
    else:
        raise ValueError("The HTTPS source redirected too many times.")

    files = {}
    seen = set()
    total = 0
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            entries = archive.infolist()
            if len(entries) > MAX_FILES * 2:
                raise ValueError("The archive contains too many entries.")
            for entry in entries:
                path = intake_import._path(entry.filename.rstrip("/"))
                if stat.S_ISLNK(entry.external_attr >> 16):
                    raise ValueError("Archive links are not supported.")
                if entry.is_dir():
                    continue
                if entry.flag_bits & 1 or path.casefold() in seen:
                    raise ValueError("Encrypted or duplicate archive entries are not supported.")
                total += entry.file_size
                if total > MAX_BYTES or len(files) >= MAX_FILES:
                    raise ValueError("The archive exceeds the 1000-file / 30 MiB limit.")
                seen.add(path.casefold())
                files[path] = archive.read(entry)
    except (zipfile.BadZipFile, RuntimeError) as error:
        raise ValueError("The HTTPS source is not a readable ZIP archive.") from error
    if not files:
        raise ValueError("The HTTPS archive is empty.")
    roots = {name.split("/", 1)[0] for name in files}
    if len(roots) == 1 and all("/" in name for name in files):
        prefix = roots.pop() + "/"
        files = {name[len(prefix):]: content for name, content in files.items()}
    lowered = {name.casefold() for name in files}
    for name in files:
        parts = name.split("/")
        if any("/".join(parts[:index]).casefold() in lowered for index in range(1, len(parts))):
            raise ValueError("An archive file conflicts with a directory.")
    return files


def credential_matches(text: str, suffix: str) -> bool:
    for match in skillable_delivery.SECRET_PATTERN.finditer(text):
        value = match.group().split("=", 1)[-1].lstrip() if "=" in match.group() else ""
        if suffix == ".cs" and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value):
            continue
        return True
    return False


def template_resources(template: dict, audience: str) -> list[dict]:
    result = []

    def visit(entries: object) -> None:
        if isinstance(entries, dict):
            entries = list(entries.values())
        if not isinstance(entries, list):
            return
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            result.append({"audience": audience, "type": entry.get("type", "unknown"),
                           "name": entry.get("name", "symbolic or unspecified")})
            visit(entry.get("resources"))
            properties = entry.get("properties")
            nested = properties.get("template") if isinstance(properties, dict) else None
            if isinstance(nested, dict):
                visit(nested.get("resources"))

    visit(template.get("resources"))
    return result


def preview(directory: Path) -> dict:
    if directory.is_symlink():
        raise ValueError("Linked repository directories are not supported.")
    directory = directory.resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("Choose an existing Skillable repository folder.")
    if (directory / "packages" / skillable_delivery.DELIVERY_FOLDER).is_dir():
        directory = directory / "packages" / skillable_delivery.DELIVERY_FOLDER
    count = size = entries = 0
    for path in directory.rglob("*"):
        entries += 1
        if entries > MAX_FILES * 2:
            raise ValueError("The repository contains too many entries.")
        if path.is_symlink() or path.resolve() != directory / path.relative_to(directory):
            raise ValueError(f"Linked delivery content is not allowed: {path.relative_to(directory)}")
        if path.is_file():
            count += 1
            size += path.stat().st_size
            if count > MAX_FILES or size > MAX_BYTES:
                raise ValueError("The repository exceeds the 1000-file / 30 MiB preview limit.")
    files = skillable_delivery.regular_files(directory)
    if not files:
        raise ValueError("The selected repository is empty.")
    fingerprint = hashlib.sha256()
    warnings = [
        "Static checks do not prove deployment, initialization, application behavior or Skillable import.",
        "Credential matching is limited; a complete public-content review is still required.",
    ]
    errors = []
    resources = []
    text_files = {}
    for name, path in files.items():
        fingerprint.update(name.encode("utf-8") + b"\0")
        with path.open("rb") as stream:
            fingerprint.update(bytes.fromhex(skillable_delivery.checksum(stream)))
        if path.suffix.lower() in {".ps1", ".json", ".md", ".txt", ".yaml", ".yml", ".csv", ".cs"}:
            try:
                text = path.read_text(encoding="utf-8-sig")
            except UnicodeDecodeError:
                errors.append(f"Cannot review non-UTF-8 text file: {name}")
                continue
            text_files[name] = text
            if credential_matches(text, path.suffix.lower()):
                errors.append(f"Potential credential requires review: {name}")

    required = (f"{audience} {kind}" for audience in AUDIENCES for kind in ("Assets", "Instructions"))
    if not (directory / "README.md").is_file():
        errors.append("Missing required repository item: README.md")
    for name in sorted(required):
        if not (directory / name).is_dir():
            errors.append(f"Missing required repository item: {name}")
    for audience in AUDIENCES:
        folder = directory / f"{audience} Assets"
        template_path = folder / "azuredeploy.json"
        initializer = folder / "Initialize.ps1"
        if not template_path.is_file():
            errors.append(f"{audience}: missing azuredeploy.json.")
            continue
        try:
            if template_path.stat().st_size > 4 * 1024 * 1024:
                raise ValueError("ARM template exceeds 4 MiB.")
            template = skillable_delivery.read_object(template_path)
            skillable_delivery.validate_template(template)
            resources.extend(template_resources(template, audience))
            if "containerapps-helloworld" in json.dumps(template).lower():
                warnings.append(f"{audience}: the ARM template uses a hello-world container image.")
        except (ValueError, json.JSONDecodeError, UnicodeDecodeError) as error:
            errors.append(f"{audience} ARM structure/resource policy: {error}")
        if not initializer.is_file():
            warnings.append(f"{audience}: initialization script is missing.")
        elif "initialization prepared for" in text_files.get(f"{audience} Assets/Initialize.ps1", "").lower():
            warnings.append(f"{audience}: initializer only reports preparation; app and data setup are not implemented.")
    warnings.append("ARM checks cover supported structure and resource policy, not full JSON Schema validation.")
    return {
        "source": str(directory),
        "fingerprint": fingerprint.hexdigest(),
        "files": sorted(files),
        "resources": resources,
        "errors": errors,
        "warnings": warnings,
        "eligible": not errors,
    }


def verify_request(request_path: Path) -> dict:
    request = skillable_delivery.read_object(request_path)
    if (request.get("schemaVersion") != 1 or not isinstance(request.get("source"), str)
            or not isinstance(request.get("fingerprint"), str)
            or not re.fullmatch(r"[a-f0-9]{64}", request["fingerprint"])):
        raise ValueError("Invalid publication request.")
    result = preview(Path(request["source"]))
    if result["fingerprint"] != request["fingerprint"] or not result["eligible"]:
        raise ValueError("The package changed or has blocking checks; preview it again.")
    return {"status": "passed", "fingerprint": result["fingerprint"], "warnings": result["warnings"]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["verify"])
    parser.add_argument("request", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(verify_request(args.request)))
    except (OSError, ValueError) as error:
        print(f"Preview verification failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error


if __name__ == "__main__":
    main()
