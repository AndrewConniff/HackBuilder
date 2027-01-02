"""Check every official source behind the pattern library and record what changed.

    python check_sources.py run --scenario <slug> [--out <report.json>] [--force]
    python check_sources.py accept <source-id> [<source-id> ...] --note "<what was reviewed>"
    python check_sources.py status

`run` reads each page once, in parallel, and compares it with sources/manifest.json. It runs once per
scenario; --force repeats it. It needs only Python 3.10+ and internet access: no packages, keys or sign-in.

Results per source
  current      same update date as the version the steps were written from
  republished  new date, but every section is identical; recorded automatically
  changed      content differs; the report names the sections and the patterns that use them
  moved        the address redirects or the page is gone
  recorded     first check of a source that had no stored date
  unverified   the page could not be read; the last known date is kept

Exit code is 0 unless the command itself fails. A changed page is information, not an error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGENT = "foundry-agent-patterns/1.0 (source freshness check)"
NOTICE = re.compile(r"[^.\n]*\b(retir(?:ed|ing|ement)|deprecat(?:ed|ion)|no longer (?:supported|available)|"
                    r"breaking change)\b[^.\n]*", re.IGNORECASE)
NEEDS_REVIEW = ("changed", "moved")


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: dict) -> None:
    """Replace the file in one step so a parallel reader never sees half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(temporary, path)


def fetch(url: str, timeout: float) -> str:
    headers = {"User-Agent": AGENT}
    if url.startswith("https://api.github.com/"):
        headers["Accept"] = "application/vnd.github+json"
        if os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {os.environ['GITHUB_TOKEN']}"
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=timeout) as response:  # noqa: S310 - fixed https sources
        return response.read().decode("utf-8", errors="replace")


def front_matter(text: str) -> dict[str, str]:
    match = re.match(r"\s*---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not match:
        return {}
    return {key: value.strip().strip("'\"") for key, value in re.findall(r"^(\w[\w.]*): (.+)$", match[1], re.MULTILINE)}


def normal_date(value: str | None) -> str | None:
    """Compare dates to the second; Learn adds a fractional part that is always zero."""
    return re.sub(r"\.\d+(?=Z|[+-]|$)", "", value) if value else None


def sections(text: str) -> dict[str, str]:
    """A short hash per heading, so a review can go straight to the part that changed."""
    body = re.sub(r"\A\s*---\s*\n.*?\n---\s*\n", "", text, count=1, flags=re.DOTALL)
    result: dict[str, str] = {}
    heading, lines = "(introduction)", []
    fenced = False

    def close() -> None:
        content = " ".join(" ".join(lines).split())
        name, number = heading, 2
        while name in result:
            name, number = f"{heading} ({number})", number + 1
        result[name] = hashlib.sha256(content.encode("utf-8")).hexdigest()[:16]

    for line in body.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        match = None if fenced else re.match(r"#{1,4} +(.+?)\s*$", line)
        if match:
            close()
            heading, lines = match[1], []
        elif not line.strip().startswith("[![") and not line.strip().startswith("!["):
            lines.append(line)
    close()
    return result


def read_learn(source: dict, timeout: float) -> dict:
    """Learn returns any page as Markdown with its exact update time; fall back to the page's own metadata."""
    text = fetch(source["url"] + "?accept=text/markdown", timeout)
    meta = front_matter(text)
    if meta.get("updated_at"):
        return {"updatedAt": normal_date(meta["updated_at"]), "canonical": meta.get("canonicalUrl"),
                "sections": sections(text), "text": text}
    for name in ("updated_at", "ms.date"):
        match = re.search(rf'<meta\s+name="{re.escape(name)}"\s+content="([^"]+)"', text)
        if match:
            return {"updatedAt": normal_date(match[1]), "canonical": None, "sections": {}, "text": ""}
    raise ValueError("no update date on the page")


def read_github(source: dict, timeout: float) -> dict:
    url = f"https://api.github.com/repos/{source['repo']}/commits?per_page=1"
    if source.get("path"):
        url += f"&path={source['path']}"
    commits = json.loads(fetch(url, timeout))
    if not commits:
        raise FileNotFoundError("no commits at this path")
    return {"updatedAt": commits[0]["commit"]["committer"]["date"], "canonical": None, "sections": {}, "text": ""}


def read_web(source: dict, timeout: float) -> dict:
    fetch(source["url"], timeout)
    return {"updatedAt": None, "canonical": None, "sections": {}, "text": ""}


READERS = {"learn": read_learn, "github": read_github, "web": read_web}


def compare(source: dict, known: dict, timeout: float, readers: dict | None = None) -> dict:
    result = {"id": source["id"], "title": source["title"], "url": source["url"],
              "reviewedUpdatedAt": known.get("reviewedUpdatedAt"), "updatedAt": None,
              "status": "unverified", "changedSections": [], "notices": [], "detail": ""}
    try:
        page = (readers or READERS)[source["kind"]](source, timeout)
    except urllib.error.HTTPError as error:
        result["detail"] = f"HTTP {error.code}"
        if error.code in (404, 410):
            result["status"] = "moved"
        return result
    except (OSError, ValueError, KeyError, IndexError) as error:
        result["detail"] = f"{type(error).__name__}: {error}"[:160]
        return result
    result["updatedAt"] = page["updatedAt"]
    result["_sections"] = page["sections"]
    canonical = (page["canonical"] or source["url"]).split("?")[0].rstrip("/").lower()
    if canonical != source["url"].rstrip("/").lower():
        result.update(status="moved", detail=f"now at {page['canonical']}")
        return result
    if source["kind"] == "web":
        result.update(status="current", detail="Reachable. This site publishes no update date.")
        return result
    reviewed = known.get("reviewedUpdatedAt")
    if not reviewed:
        result["status"] = "recorded"
        return result
    if page["updatedAt"] == normal_date(reviewed):
        result["status"] = "current"
        return result
    old, new = known.get("sectionHashes") or {}, page["sections"]
    if old and old == new:
        result["status"] = "republished"
        return result
    result["status"] = "changed"
    if old and new:
        result["changedSections"] = [name for name in new if old.get(name) != new[name]] + [
            f"{name} (removed)" for name in old if name not in new]
    else:
        result["detail"] = "No stored section fingerprint yet, so review the whole page."
    result["notices"] = list(dict.fromkeys(
        " ".join(match.group(0).split())[:200] for match in NOTICE.finditer(page["text"])))[:3]
    return result


def users(root: Path) -> dict[str, list[str]]:
    """Which patterns rely on each source."""
    index = root / "references" / "pattern-index.json"
    used: dict[str, list[str]] = {}
    if index.is_file():
        for pattern in read_json(index)["patterns"]:
            for source in pattern["sources"]:
                used.setdefault(source, []).append(pattern["id"])
    return used


def run(root: Path, scenario: str, out: Path | None, force: bool, workers: int, timeout: float,
        readers: dict | None = None) -> dict:
    out = out or root / "sources" / "reports" / f"{scenario}.json"
    if out.is_file() and not force:
        report = read_json(out)
        report["alreadyChecked"] = True
        return report
    started = now()
    sources = read_json(root / "sources" / "sources.json")["sources"]
    manifest = read_json(root / "sources" / "manifest.json")
    known = manifest["sources"]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(
            lambda item: compare(item, known.setdefault(item["id"], {}), timeout, readers), sources))
    used = users(root)
    checked = now()
    for result in results:
        entry, hashes = known[result["id"]], result.pop("_sections", {})
        result["patterns"] = used.get(result["id"], [])
        entry["status"] = result["status"]
        if result["status"] != "unverified":
            entry["lastCheckedUtc"] = checked
            entry["lastSeenUpdatedAt"] = result["updatedAt"] or entry.get("lastSeenUpdatedAt")
        if result["status"] in ("current", "republished", "recorded") and result["updatedAt"]:
            entry["reviewedUpdatedAt"] = result["updatedAt"]
            entry["sectionHashes"] = hashes or entry.get("sectionHashes") or {}
    counts = {name: sum(item["status"] == name for item in results)
              for name in ("current", "republished", "recorded", "changed", "moved", "unverified")}
    review = [item for item in results if item["status"] in NEEDS_REVIEW]
    overall = "review-needed" if review else "unverified" if counts["unverified"] == len(results) else \
        "partly-verified" if counts["unverified"] else "current"
    report = {"schemaVersion": 1, "scenario": scenario, "startedUtc": started, "checkedUtc": checked,
              "overall": overall, "counts": counts,
              "patternsToReview": sorted({name for item in review for name in item["patterns"]}),
              "review": review, "unverified": [item["id"] for item in results if item["status"] == "unverified"],
              "sources": results}
    if counts["unverified"] < len(results):
        manifest["lastCheckedUtc"], manifest["lastScenario"] = checked, scenario
    write_json(root / "sources" / "manifest.json", manifest)
    write_json(out, report)
    return report


def accept(root: Path, ids: list[str], note: str, timeout: float, readers: dict | None = None) -> list[str]:
    """Record that the steps were reviewed against the page as it is now."""
    manifest = read_json(root / "sources" / "manifest.json")
    sources = {item["id"]: item for item in read_json(root / "sources" / "sources.json")["sources"]}
    unknown = [item for item in ids if item not in sources]
    if unknown:
        raise ValueError(f"Unknown source: {', '.join(unknown)}")
    done = []
    for item in ids:
        page = (readers or READERS)[sources[item]["kind"]](sources[item], timeout)
        manifest["sources"].setdefault(item, {}).update(
            reviewedUpdatedAt=page["updatedAt"], lastSeenUpdatedAt=page["updatedAt"], sectionHashes=page["sections"],
            reviewedOn=now()[:10], lastCheckedUtc=now(), status="current", note=note)
        done.append(f"{item}: reviewed against {page['updatedAt'] or 'the live page'}")
    write_json(root / "sources" / "manifest.json", manifest)
    return done


def summary(report: dict) -> str:
    lines = [f"Sources: {report['overall']} (checked {report['checkedUtc']})",
             "  " + ", ".join(f"{value} {name}" for name, value in report["counts"].items() if value)]
    if report.get("alreadyChecked"):
        lines.insert(0, "Already checked for this scenario. Use --force to check again.")
    for item in report["review"]:
        lines.append(f"REVIEW {item['id']} [{', '.join(item['patterns']) or 'not used by a pattern'}] {item['url']}")
        for name in item["changedSections"][:8]:
            lines.append(f"    section: {name}")
        for notice in item["notices"]:
            lines.append(f"    notice: {notice}")
        if item["detail"]:
            lines.append(f"    {item['detail']}")
    if report["unverified"]:
        lines.append(f"Could not read: {', '.join(report['unverified'])}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", type=Path, default=ROOT, help=argparse.SUPPRESS)
    parser.add_argument("--timeout", type=float, default=20)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("run")
    check.add_argument("--scenario", required=True)
    check.add_argument("--out", type=Path)
    check.add_argument("--force", action="store_true")
    check.add_argument("--workers", type=int, default=12)
    review = commands.add_parser("accept")
    review.add_argument("ids", nargs="+")
    review.add_argument("--note", required=True)
    commands.add_parser("status")
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", args.scenario):
                raise ValueError("Scenario names use letters, numbers, dots, hyphens and underscores.")
            print(summary(run(args.root, args.scenario, args.out, args.force, args.workers, args.timeout)))
        elif args.command == "accept":
            print("\n".join(accept(args.root, args.ids, args.note, args.timeout)))
        else:
            manifest = read_json(args.root / "sources" / "manifest.json")
            waiting = [name for name, item in manifest["sources"].items() if item["status"] in NEEDS_REVIEW]
            print(f"Library {manifest['libraryVersion']}: last checked {manifest['lastCheckedUtc'] or 'never'}")
            print(f"Waiting for review: {', '.join(waiting) or 'none'}")
    except (OSError, ValueError) as error:
        print(f"Source check stopped: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
