"""Give a deployed Foundry project its data and agent: upload files, index them, create the agent.

    python deploy\\foundry_setup.py --endpoint <project endpoint> --model <deployment>

Standard library only. CSV, TSV, JSON Lines and Excel are converted to JSON because File Search cannot
read them. An existing agent is kept unless --replace is given.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = "api-version=v1"
SEARCHABLE = {".c", ".cs", ".cpp", ".doc", ".docx", ".html", ".java", ".json", ".md", ".pdf", ".php",
              ".pptx", ".py", ".rb", ".tex", ".txt", ".css", ".js", ".sh", ".ts"}
# Passed on every call instead of changing the signed-in user's default subscription.
SUBSCRIPTION = ""


def az(*args: str, check: bool = True) -> str:
    """Run the signed-in Azure CLI and return its standard output."""
    executable = shutil.which("az")
    if not executable:
        raise RuntimeError("Azure CLI is required and was not found on PATH.")
    scope = ["--subscription", SUBSCRIPTION] if SUBSCRIPTION else []
    result = subprocess.run([executable, *args, *scope], capture_output=True, text=True, encoding="utf-8",
                            errors="replace", check=False)
    if check and result.returncode:
        raise RuntimeError(f"az {' '.join(args[:3])} failed: {result.stderr.strip()[-800:]}")
    return result.stdout.strip()


def token() -> str:
    return az("account", "get-access-token", "--resource", "https://ai.azure.com", "--query", "accessToken",
              "-o", "tsv")


def request(method: str, url: str, access: str, body: bytes | None = None,
            content_type: str = "application/json", attempts: int = 8) -> dict:
    """Call the project endpoint, waiting out role assignments that are still propagating."""
    for attempt in range(1, attempts + 1):
        call = urllib.request.Request(url, data=body, method=method, headers={
            "Authorization": f"Bearer {access}", "Content-Type": content_type})
        try:
            with urllib.request.urlopen(call, timeout=120) as response:
                return json.loads(response.read() or b"{}")
        except urllib.error.HTTPError as error:
            detail = error.read().decode("utf-8", "replace")[:500]
            if error.code not in {401, 403, 429, 500, 502, 503} or attempt == attempts:
                raise RuntimeError(f"{method} {url.split('?')[0]} returned {error.code}: {detail}") from error
            print(f"Waiting for access ({error.code}), attempt {attempt} of {attempts}...")
            time.sleep(min(15 * attempt, 60))
    raise RuntimeError("The request did not complete.")


def rows_from(path: Path) -> list:
    suffix = path.suffix.lower()
    if suffix in {".csv", ".tsv"}:
        text = path.read_text(encoding="utf-8-sig")
        header = text.split("\n", 1)[0]
        delimiter = "\t" if suffix == ".tsv" else max(",;|\t", key=header.count)
        return list(csv.DictReader(io.StringIO(text, newline=""), delimiter=delimiter))
    if suffix in {".jsonl", ".ndjson"}:
        return [json.loads(line) for line in path.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    try:
        import openpyxl
    except ImportError as error:
        raise RuntimeError(f"Install openpyxl to index {path.name}: python -m pip install openpyxl") from error
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        records = []
        for sheet in workbook.worksheets:
            rows = sheet.iter_rows(values_only=True)
            header = [str(value or f"column{index + 1}") for index, value in enumerate(next(rows, []))]
            records += [{"sheet": sheet.title, **{name: str(value) if value is not None else ""
                                                  for name, value in zip(header, row)}} for row in rows]
        return records
    finally:
        workbook.close()


def searchable_files(data_folder: Path, prefix: str = "") -> tuple[list[tuple[str, bytes]], list[str]]:
    """Return upload names and contents, converting tabular formats File Search cannot read."""
    files, skipped, names = [], [], set()
    for path in sorted(data_folder.rglob("*")):
        if not path.is_file() or path.name.startswith(".") or path.suffix.lower() == ".ps1":
            continue
        suffix = path.suffix.lower()
        relative = prefix + path.relative_to(data_folder).as_posix().replace("/", "-")
        if suffix in {".csv", ".tsv", ".jsonl", ".ndjson", ".xlsx", ".xlsm"}:
            name = f"{Path(relative).stem}.json"
            if name in names:
                name = f"{relative}.json"
            content = json.dumps(rows_from(path), ensure_ascii=False, indent=1).encode("utf-8")
        elif suffix in SEARCHABLE:
            name, content = relative, path.read_bytes()
        else:
            skipped.append(relative)
            continue
        names.add(name)
        files.append((name, content))
    return files, skipped


def upload(endpoint: str, access: str, name: str, content: bytes) -> str:
    boundary = uuid.uuid4().hex
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"purpose\"\r\n\r\nassistants\r\n"
            f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"{name}\"\r\n"
            "Content-Type: application/octet-stream\r\n\r\n").encode() + content + f"\r\n--{boundary}--\r\n".encode()
    return request("POST", f"{endpoint}/openai/v1/files", access, body,
                   f"multipart/form-data; boundary={boundary}")["id"]


def index(endpoint: str, access: str, name: str, file_ids: list[str]) -> str:
    store = request("POST", f"{endpoint}/openai/v1/vector_stores", access,
                    json.dumps({"name": name, "file_ids": file_ids}).encode())
    return wait_for(endpoint, access, store["id"])


def wait_for(endpoint: str, access: str, store_id: str) -> str:
    store = request("GET", f"{endpoint}/openai/v1/vector_stores/{store_id}", access)
    for _ in range(60):
        counts = store.get("file_counts", {})
        if store.get("status") != "in_progress" and not counts.get("in_progress"):
            break
        time.sleep(5)
        store = request("GET", f"{endpoint}/openai/v1/vector_stores/{store_id}", access)
    failed = store.get("file_counts", {}).get("failed", 0)
    if store.get("status") != "completed" or failed:
        raise RuntimeError(f"Indexing did not finish cleanly: status {store.get('status')}, {failed} failed.")
    return store_id


def agent(endpoint: str, access: str, name: str) -> dict | None:
    try:
        return request("GET", f"{endpoint}/agents/{name}?{API}", access)
    except RuntimeError as error:
        if " returned 404" in str(error):
            return None
        raise


def vector_stores(found: dict) -> list[str]:
    latest = found.get("versions", {}).get("latest", found)
    return [store for tool in latest.get("definition", {}).get("tools", [])
            if tool.get("type") == "file_search" for store in tool.get("vector_store_ids", [])]


def add_files(endpoint: str, name: str, folder: Path, prefix: str) -> bool:
    """Add later data to an existing agent's File Search index; False when there is nothing to add it to."""
    endpoint = endpoint.rstrip("/")
    access = token()
    found = agent(endpoint, access, name)
    stores = vector_stores(found) if found else []
    if not stores:
        return False
    files, skipped = searchable_files(folder, prefix)
    if skipped:
        print(f"Not searchable, left in storage only: {', '.join(skipped[:10])}")
    for file_name, content in files:
        request("POST", f"{endpoint}/openai/v1/vector_stores/{stores[0]}/files", access,
                json.dumps({"file_id": upload(endpoint, access, file_name, content)}).encode())
    wait_for(endpoint, access, stores[0])
    print(f"Added {len(files)} files to the agent {name}.")
    return True


def setup(endpoint: str, model: str, definition_spec: dict, data_folders: list[tuple[str, Path]], *,
          replace: bool = False) -> str:
    """Create the grounded prompt agent described by the spec and return its name."""
    endpoint = endpoint.rstrip("/")
    name = definition_spec.get("name") or "hack-agent"
    access = token()
    if not replace and agent(endpoint, access, name):
        print(f"Kept the existing agent {name}.")
        return name
    definition = {"kind": "prompt", "model": model, "instructions": definition_spec["instructions"]}
    if "file_search" in definition_spec.get("tools", ["file_search"]):
        files, skipped = [], []
        for prefix, folder in data_folders:
            found, ignored = searchable_files(folder, prefix)
            files += found
            skipped += ignored
        if skipped:
            print(f"Not searchable, left in storage only: {', '.join(skipped[:10])}")
        if not files:
            raise RuntimeError(f"No searchable files found in {data_folders[0][1]}.")
        ids = [upload(endpoint, access, file_name, content) for file_name, content in files]
        definition["tools"] = [{"type": "file_search",
                                "vector_store_ids": [index(endpoint, access, f"{name}-data", ids)]}]
    request("POST", f"{endpoint}/agents/{name}/versions?{API}", access,
            json.dumps({"definition": definition}).encode())
    print(f"Agent {name} is ready on {model}.")
    return name


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--endpoint", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--spec", type=Path, default=ROOT / "hack-spec.json")
    parser.add_argument("--data", type=Path, default=ROOT / "data" / "participant")
    parser.add_argument("--replace", action="store_true", help="Publish a new version of an existing agent.")
    args = parser.parse_args()
    try:
        spec = json.loads(args.spec.read_text(encoding="utf-8-sig"))
        setup(args.endpoint, args.model, spec["agent"], [("", args.data)], replace=args.replace)
    except (OSError, ValueError, KeyError, RuntimeError) as error:
        print(f"Agent setup stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
