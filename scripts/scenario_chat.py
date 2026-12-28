"""Associate portal scenarios with native editor chats using exact handoff and progress-report evidence."""

from __future__ import annotations

import argparse
import json
import logging
import os
import re
import sqlite3
import sys
import uuid
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import unquote, urlsplit

import agent_workflow
from portal_status import ROOT, STAGES, STATUSES, scenario_state, state_directory, write_json

LOG = logging.getLogger(__name__)
ACTIVITY_LABELS = {
    "view": "Reviewing solution information",
    "read_file": "Reviewing solution information",
    "rg": "Finding relevant solution information",
    "glob": "Finding relevant solution information",
    "apply_patch": "Updating the solution",
    "edit": "Updating the solution",
    "create": "Updating the solution",
    "powershell": "Processing a solution task",
    "bash": "Processing a solution task",
    "task": "Working with a specialist",
    "web_search": "Checking service guidance",
    "web_fetch": "Checking service guidance",
}
HANDOFF = re.compile(
    r"Follow the attached (scenario|scoping|composition|deployment-review) handoff for "
    r"([a-z0-9]+(?:-[a-z0-9]+)*). Report progress to portal_status\.py\."
    r"(?: [AF]BC Builder chat trace: ([a-f0-9]{32})\.)?"
)
UNSAFE_COMMENTARY = re.compile(
    r"(?i)(?:https?://|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}|"
    r"(?:[a-z]:\\|\\\\|/[\w.-]+/)|`|"
    r"\b(?:password|passwd|secret|token|api[\s_-]*key|connection[\s_-]*string)\b|"
    r"\b[A-Za-z0-9_+/=-]{48,}\b)"
)


def public_commentary(event: dict) -> dict | None:
    data = event.get("data") or {}
    content = data.get("content")
    if (event.get("agentId") or data.get("phase") != "commentary" or not isinstance(content, str)
            or not content.strip() or len(content) > 400 or "\n" in content or "\r" in content
            or UNSAFE_COMMENTARY.search(content)):
        return None
    timestamp = datetime.fromisoformat(event["timestamp"])
    if timestamp.tzinfo is None or timestamp > datetime.now(timezone.utc):
        return None
    return {"summary": content.strip(), "observedAtUtc": timestamp.isoformat()}

class ActivityReader:
    """Observe metadata from an exactly linked chat without returning its transcript."""

    def __init__(self) -> None:
        self.sessions: dict[tuple, dict] = {}

    def observe(self, root: Path, slug: str, session: dict, *, storage: Path | None = None,
                history: Path | None = None) -> dict:
        editor_id = str(uuid.UUID(session["editorSessionId"]))
        sdk_id = str(uuid.UUID(session["sdkSessionId"]))
        storage = storage if storage is not None else editor_storage()
        history = history if history is not None else Path.home() / ".copilot" / "session-state"
        if session_metadata(storage / editor_id, root.resolve()) != sdk_id:
            raise ValueError("Linked chat identity no longer matches this workspace.")
        path = history / sdk_id / "events.jsonl"
        stat = path.stat()
        key = (str(root.resolve()), slug, editor_id, sdk_id, session.get("traceId"), stat.st_dev, stat.st_ino)
        state = self.sessions.get(key)
        if state is None or stat.st_size < state["offset"]:
            evidence = history_evidence(path, sdk_id, root, slug, "scenario", session.get("traceId"))
            if evidence is None:
                raise ValueError("Linked chat does not have matching scenario handoff evidence.")
            state = {"offset": max(0, stat.st_size - 1024 * 1024), "events": [], "latestCommentary": None}
            self.sessions = {name: value for name, value in self.sessions.items()
                             if name[:4] != key[:4]}
            self.sessions[key] = state
        with path.open("rb") as stream:
            if stat.st_size - state["offset"] > 1024 * 1024:
                state["offset"] = stat.st_size - 1024 * 1024
            stream.seek(state["offset"])
            if state["offset"]:
                stream.seek(state["offset"] - 1)
                if stream.read(1) != b"\n":
                    stream.readline()
            while stream.tell() < stat.st_size:
                start = stream.tell()
                line = stream.readline()
                if not line.endswith(b"\n"):
                    stream.seek(start)
                    break
                event = json.loads(line)
                if event.get("type") == "user.message":
                    state["latestCommentary"] = None
                elif event.get("type") == "assistant.message" and not event.get("agentId"):
                    data = event.get("data") or {}
                    if data.get("phase") == "commentary" and data.get("content"):
                        commentary = public_commentary(event)
                        if commentary is not None:
                            state["latestCommentary"] = commentary
                    elif data.get("phase") in {"final", "final_answer"}:
                        state["latestCommentary"] = None
                if event.get("type") != "tool.execution_start":
                    continue
                data = event.get("data") or {}
                label = ACTIVITY_LABELS.get(data.get("toolName"))
                if label is None:
                    continue
                timestamp = datetime.fromisoformat(event["timestamp"])
                if timestamp.tzinfo is None or timestamp > datetime.now(timezone.utc):
                    continue
                state["events"].append({"summary": label, "observedAtUtc": timestamp.isoformat()})
                state["events"] = state["events"][-5:]
            state["offset"] = stream.tell()
        events = list(state["events"])
        return {"status": "unknown", "source": "linked-chat", "events": events,
                **({"latestCommentary": state["latestCommentary"]} if state["latestCommentary"] else {}),
                **({"lastSignal": "tool", "observedAtUtc": events[-1]["observedAtUtc"]} if events else {})}


def editor_storage() -> Path:
    if sys.platform == "win32":
        return Path(os.environ["APPDATA"]) / "Code" / "agentSessionData"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Code" / "agentSessionData"
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "Code" / "agentSessionData"


def workspace_path(value: str) -> Path | None:
    parsed = urlsplit(value)
    if parsed.scheme != "file" or parsed.netloc:
        return None
    decoded = unquote(parsed.path)
    if sys.platform == "win32":
        decoded = decoded.removeprefix("/")
    return Path(decoded).resolve()


def session_metadata(folder: Path, root: Path) -> str | None:
    database = folder / "session.db"
    if not database.is_file():
        return None
    try:
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=1)) as connection:
            if not connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='session_metadata'"
            ).fetchone():
                return None
            values = dict(connection.execute(
                "SELECT key, value FROM session_metadata "
                "WHERE key IN ('copilot.workingDirectory', 'defaultChatProviderData')"
            ))
    except sqlite3.Error as error:
        LOG.warning("Cannot read editor session identity at %s: %s", database, error)
        return None
    if workspace_path(values.get("copilot.workingDirectory", "")) != root:
        return None
    provider = json.loads(values.get("defaultChatProviderData", "{}"))
    sdk_id = provider.get("sdkSessionId") if isinstance(provider, dict) else None
    if not isinstance(sdk_id, str):
        return None
    try:
        return str(uuid.UUID(sdk_id))
    except ValueError as error:
        raise ValueError(f"Invalid SDK session identity in {database}.") from error


def history_evidence(
    path: Path, sdk_id: str, root: Path, slug: str, phase: str, trace_id: str | None,
) -> dict | None:
    if not path.is_file():
        return None
    matched = False
    pending = set()
    latest = None
    matched_trace = None
    scope_evidence = "original-handoff"
    integrated = phase == "scenario" and (scenario_state(root, slug) / agent_workflow.FILE).is_file()
    reference = (root / "generated-scenarios" / slug / "01-requirements.md").resolve()
    command_pattern = re.compile(rf"portal_status\.py[\"']?\s+[\"']?{re.escape(slug)}(?:[\"']?\s|$)")
    with path.open(encoding="utf-8") as stream:
        for index, line in enumerate(stream):
            event = json.loads(line)
            data = event.get("data", {})
            kind = event.get("type")
            if kind == "session.start" and data.get("sessionId") != sdk_id:
                raise ValueError(f"SDK session identity does not match {path}.")
            if not matched:
                if kind != "user.message":
                    if index >= 128:
                        return None
                    continue
                marker = HANDOFF.fullmatch(data.get("content", "").strip())
                if marker:
                    conversation = "composition" if marker[1] == "composition" else "scenario"
                    if marker[2] != slug or conversation != phase or (trace_id and marker[3] != trace_id):
                        return None
                    matched_trace = marker[3]
                elif not trace_id and phase == "scenario" and any(
                    isinstance(item.get("path"), str) and Path(item["path"]).resolve() == reference
                    for item in data.get("attachments", []) if isinstance(item, dict)
                ):
                    scope_evidence = "original-reference-attachment"
                else:
                    return None
                matched = True
            if kind == "tool.execution_start" and command_pattern.search(json.dumps(data.get("arguments", {}))):
                pending.add(data.get("toolCallId"))
            elif kind == "tool.execution_complete" and data.get("toolCallId") in pending:
                pending.remove(data["toolCallId"])
                if data.get("success") is not True:
                    continue
                result = data.get("result", {})
                for output in result.get("content", "").splitlines():
                    if not output.lstrip().startswith("{"):
                        continue
                    try:
                        report = json.loads(output)
                    except json.JSONDecodeError:
                        continue
                    stage = report.get("stage")
                    if (report.get("schemaVersion") != 1 or report.get("projectSlug") != slug
                            or stage not in STAGES or report.get("status") not in STATUSES
                            or (not integrated and stage.startswith("hack-") != (phase == "composition"))):
                        continue
                    timestamp = datetime.fromisoformat(report["updatedAtUtc"]).astimezone(timezone.utc).isoformat()
                    latest = max(latest or timestamp, timestamp)
    if not matched or (scope_evidence == "original-reference-attachment" and latest is None):
        return None
    return {"traceId": matched_trace, "lastReportedAtUtc": latest, "scopeEvidence": scope_evidence}


def resolve_publication(
    root: Path, identifier: str, *, storage: Path | None = None, history: Path | None = None,
) -> dict:
    if not isinstance(identifier, str) or not re.fullmatch(r"[a-f0-9]{32}", identifier):
        raise ValueError("Invalid publication review ID.")
    directory = state_directory(root) / "test-publications" / identifier
    request = directory / "publication-request.json"
    handoff = directory / "handoff.txt"
    if not request.is_file() or not handoff.is_file():
        raise FileNotFoundError("The publication handoff is unavailable.")
    expected = {request.resolve(), handoff.resolve()}
    storage = storage if storage is not None else editor_storage()
    history = history if history is not None else Path.home() / ".copilot" / "session-state"
    if not storage.is_dir():
        raise ValueError("The local editor session catalog is unavailable. No new conversation was created.")
    candidates = []
    for folder in storage.iterdir():
        if not folder.is_dir():
            continue
        try:
            editor_id = str(uuid.UUID(folder.name))
        except ValueError:
            continue
        sdk_id = session_metadata(folder, root.resolve())
        if not sdk_id:
            continue
        event_file = history / sdk_id / "events.jsonl"
        if not event_file.is_file():
            continue
        with event_file.open(encoding="utf-8") as stream:
            for index, line in enumerate(stream):
                if index >= 128:
                    break
                event = json.loads(line)
                data = event.get("data", {})
                if event.get("type") == "session.start" and data.get("sessionId") != sdk_id:
                    raise ValueError("The editor and session history identities do not match.")
                if event.get("type") != "user.message":
                    continue
                paths = {
                    Path(item["path"]).resolve() for item in data.get("attachments", [])
                    if isinstance(item, dict) and isinstance(item.get("path"), str)
                }
                if (data.get("content", "").strip()
                        == "Follow the attached existing-repository delivery handoff. Confirm any publication in this chat."
                        and expected.issubset(paths)):
                    candidates.append({
                        "editorSessionId": editor_id, "sdkSessionId": sdk_id,
                        "resource": f"agent-host-session://ahp-session/{editor_id}?connectionAuthority=local",
                    })
                break
    if len(candidates) != 1:
        raise ValueError("The publication chat could not be uniquely verified. No new conversation was created.")
    return candidates[0]


def resolve(
    root: Path, slug: str, phase: str, *, storage: Path | None = None, history: Path | None = None,
) -> dict:
    directory = scenario_state(root, slug)
    if phase not in {"scenario", "composition"}:
        raise ValueError("Choose scenario or composition chat.")
    filename = directory / "chat-sessions.json"
    saved = json.loads(filename.read_text(encoding="utf-8")) if filename.is_file() else {
        "schemaVersion": 1, "sessions": {},
    }
    if saved.get("schemaVersion") != 1 or not isinstance(saved.get("sessions"), dict):
        raise ValueError("Unsupported chat-sessions.json format.")
    storage = storage if storage is not None else editor_storage()
    if phase in saved["sessions"]:
        selected = saved["sessions"][phase]
        editor_id = selected.get("editorSessionId")
        if (selected.get("source") in {
            "handoff-trace", "handoff-and-progress-history", "reference-attachment-and-progress-history",
        } and isinstance(editor_id, str) and selected.get("resource") == (
            f"agent-host-session://copilot/{editor_id}?connectionAuthority=local"
        )):
            try:
                editor_id = str(uuid.UUID(editor_id))
            except ValueError as error:
                raise ValueError("Invalid saved editor session identity. Relink the existing conversation.") from error
            sdk_id = session_metadata(storage / editor_id, root.resolve())
            if not sdk_id or sdk_id != selected.get("sdkSessionId"):
                raise ValueError("The saved chat identity could not be verified in this editor profile. "
                                 "Relink the existing conversation; no replacement was created.")
            selected["resource"] = f"agent-host-session://ahp-session/{editor_id}?connectionAuthority=local"
            write_json(filename, saved)
        return selected
    launch = directory / f"{phase}-chat-started.json"
    receipt = json.loads(launch.read_text(encoding="utf-8")) if launch.is_file() else {}
    trace_id = receipt.get("traceId")
    history = history if history is not None else Path.home() / ".copilot" / "session-state"
    if not storage.is_dir():
        raise ValueError("The local editor session catalog is unavailable. No new conversation was created.")
    candidates = []
    for folder in storage.iterdir():
        if not folder.is_dir():
            continue
        try:
            editor_id = str(uuid.UUID(folder.name))
        except ValueError:
            continue
        sdk_id = session_metadata(folder, root.resolve())
        if not sdk_id:
            continue
        evidence = history_evidence(history / sdk_id / "events.jsonl", sdk_id, root, slug, phase, trace_id)
        if evidence is not None:
            candidates.append({
                "editorSessionId": editor_id, "sdkSessionId": sdk_id,
                "resource": f"agent-host-session://ahp-session/{editor_id}?connectionAuthority=local",
                **evidence,
            })
    if not candidates:
        raise ValueError(
            f"No verified {phase} chat was found for {slug}. Its original handoff must exist in this editor profile. "
            "No new conversation was created."
        )
    reported = [item for item in candidates if item["lastReportedAtUtc"]]
    ranked = sorted(reported or candidates, key=lambda item: item["lastReportedAtUtc"] or "", reverse=True)
    if len(ranked) > 1 and ranked[0]["lastReportedAtUtc"] == ranked[1]["lastReportedAtUtc"]:
        raise ValueError(f"Multiple {phase} chats match {slug} without a unique latest progress report. "
                         "No conversation was selected or created.")
    selected = {
        **ranked[0], "linkedAtUtc": datetime.now(timezone.utc).isoformat(),
        "source": "handoff-trace" if trace_id else (
            "reference-attachment-and-progress-history" if ranked[0]["scopeEvidence"] == "original-reference-attachment"
            else "handoff-and-progress-history"
        ),
        "relatedSessions": [
            {key: item[key] for key in ("editorSessionId", "sdkSessionId", "lastReportedAtUtc")}
            for item in candidates
        ],
    }
    saved["sessions"][phase] = selected
    write_json(filename, saved)
    return selected


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project")
    parser.add_argument("--phase", choices=("scenario", "composition"), default="scenario")
    args = parser.parse_args()
    try:
        print(json.dumps(resolve(ROOT, args.project, args.phase)))
        return 0
    except (OSError, ValueError, TypeError) as error:
        print(f"Chat association failed: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
