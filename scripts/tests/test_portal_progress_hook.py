"""Verify automatic reconciliation reminders stay scoped to the linked scenario."""

import io
import json
import sys
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import portal_progress_hook
import portal_status


class PortalProgressHookTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.slug = "test-scenario"
        self.session = str(uuid.uuid4())
        self.folder = portal_status.scenario_state(self.root, self.slug)
        portal_status.write_json(self.folder / "chat-sessions.json", {
            "schemaVersion": 1, "sessions": {"scenario": {"sdkSessionId": self.session}},
        })
        self.event = {"cwd": str(self.root), "sessionId": self.session,
                      "stopReason": "end_turn", "stop_hook_active": False}

    def report(self, status: str, stage: str = "deployment") -> None:
        portal_status.report(self.root, self.slug, stage, status, "Verified status")

    def test_followup_reminds_once_and_requests_a_report_before_turn_end(self) -> None:
        self.report("blocked")
        before = (self.folder / "status.json").read_bytes()
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "prompt"))
        reminder = portal_progress_hook.handle(self.root, self.event, "tool")
        self.assertIn("verified work", reminder["additionalContext"])
        self.assertIn("do not infer approval or success", reminder["additionalContext"])
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "tool"))
        self.assertEqual("block", portal_progress_hook.handle(self.root, self.event, "stop")["decision"])
        self.assertEqual({}, portal_progress_hook.handle(
            self.root, {**self.event, "stop_hook_active": True}, "stop",
        ))
        self.assertEqual(before, (self.folder / "status.json").read_bytes())

    def test_verified_report_resolves_pending_followup_even_if_still_blocked(self) -> None:
        self.report("blocked")
        portal_progress_hook.handle(self.root, self.event, "prompt")
        self.report("blocked")
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "tool"))
        self.assertEqual("block", portal_progress_hook.handle(self.root, self.event, "stop")["decision"])
        portal_progress_hook.handle(self.root, self.event, "prompt")
        self.report("running")
        self.assertEqual("block", portal_progress_hook.handle(self.root, self.event, "stop")["decision"])

    def test_activity_can_trigger_reminder_without_a_new_prompt(self) -> None:
        self.report("blocked")
        self.assertIn("deployment", portal_progress_hook.handle(
            self.root, self.event, "tool",
        )["additionalContext"])
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "tool"))

    def test_activity_signals_are_scoped_and_do_not_contain_conversation_text(self) -> None:
        self.report("running")
        path = self.folder / f"chat-activity-{self.session}.json"
        for kind in ("prompt", "tool"):
            portal_progress_hook.handle(self.root, {**self.event, "prompt": "private text"}, kind)
            signal = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(kind, signal["signal"])
            self.assertEqual(self.session, signal["sessionId"])
            self.assertNotIn("private text", path.read_text(encoding="utf-8"))
        portal_progress_hook.handle(self.root, {**self.event, "stop_hook_active": True}, "stop")
        self.assertEqual("stop", json.loads(path.read_text(encoding="utf-8"))["signal"])
        self.report("blocked")
        portal_progress_hook.handle(self.root, self.event, "prompt")
        self.assertEqual("block", portal_progress_hook.handle(self.root, self.event, "stop")["decision"])
        self.assertEqual("stop-blocked", json.loads(path.read_text(encoding="utf-8"))["signal"])

    def test_command_hook_outputs_json_without_recording_the_prompt(self) -> None:
        self.report("waiting_for_user")
        input_stream = io.StringIO(json.dumps({**self.event, "prompt": "private conversation text"}))
        output_stream = io.StringIO()
        with (patch.object(portal_progress_hook, "ROOT", self.root),
              patch.object(sys, "argv", ["portal_progress_hook.py", "prompt"]),
              patch.object(sys, "stdin", input_stream),
              patch.object(sys, "stdout", output_stream)):
            self.assertEqual(0, portal_progress_hook.main())
        self.assertEqual({}, json.loads(output_stream.getvalue()))
        marker = self.folder / f"progress-followup-{self.session}.json"
        self.assertNotIn("private conversation text", marker.read_text(encoding="utf-8"))

    def test_scope_and_non_actionable_reports_are_ignored(self) -> None:
        self.report("blocked")
        self.assertEqual({}, portal_progress_hook.handle(
            self.root, {**self.event, "sessionId": str(uuid.uuid4())}, "prompt",
        ))
        self.assertEqual({}, portal_progress_hook.handle(
            self.root, {**self.event, "cwd": str(self.root.parent)}, "prompt",
        ))
        self.report("running")
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "prompt"))
        self.assertEqual("block", portal_progress_hook.handle(self.root, self.event, "stop")["decision"])
        self.report("completed")
        self.report("blocked", "hack-content")
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "prompt"))
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "stop"))

    def test_pre_stop_check_is_bounded_and_respects_user_decisions(self) -> None:
        for state in ("running", "blocked", "failed", "completed"):
            with self.subTest(state=state):
                self.report(state, "bicep")
                before = (self.folder / "status.json").read_bytes()
                result = portal_progress_hook.handle(self.root, self.event, "stop")
                self.assertEqual("block", result["decision"])
                self.assertIn("user requested a stop or pause", result["reason"])
                self.assertIn("permission and approval boundaries", result["reason"])
                self.assertIn("independent", result["reason"])
                self.assertEqual({}, portal_progress_hook.handle(
                    self.root, {**self.event, "stop_hook_active": True}, "stop",
                ))
                self.assertEqual(before, (self.folder / "status.json").read_bytes())
        for stage, state in (("architecture", "waiting_for_user"), ("review", "completed"),
                             ("hack-content", "running")):
            with self.subTest(stage=stage, state=state):
                self.report(state, stage)
                self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "stop"))

    def test_interrupted_or_ambiguous_stops_never_force_continuation(self) -> None:
        self.report("blocked")
        portal_progress_hook.handle(self.root, self.event, "prompt")
        for overrides in ({"stopReason": "user_cancel"}, {"stopReason": None}, {"stop_hook_active": None}):
            with self.subTest(overrides=overrides):
                self.assertEqual({}, portal_progress_hook.handle(self.root, {**self.event, **overrides}, "stop"))
        vscode_event = {key: value for key, value in self.event.items() if key != "stopReason"}
        vscode_event["stop_reason"] = "end_turn"
        self.assertEqual("block", portal_progress_hook.handle(self.root, vscode_event, "stop")["decision"])

    def test_followup_reconciles_an_earlier_blocker_without_overwriting_current_stage(self) -> None:
        self.report("blocked", "architecture")
        self.report("running")
        portal_progress_hook.handle(self.root, self.event, "prompt")
        reminder = portal_progress_hook.handle(self.root, self.event, "tool")
        self.assertIn("architecture", reminder["additionalContext"])
        self.assertIn("Preserve any newer active stage", reminder["additionalContext"])
        portal_status.report(self.root, self.slug, "architecture", "completed",
                             "Verified", preserve_current=True)
        result = portal_progress_hook.handle(self.root, self.event, "stop")
        self.assertEqual("block", result["decision"])
        self.assertNotIn("still shows the previous architecture", result["reason"])

    def test_ambiguous_session_is_not_assigned_to_a_scenario(self) -> None:
        other = portal_status.scenario_state(self.root, "other-scenario")
        portal_status.write_json(other / "chat-sessions.json", {
            "sessions": {"scenario": {"sdkSessionId": self.session}},
        })
        with self.assertRaisesRegex(ValueError, "more than one"):
            portal_progress_hook.handle(self.root, self.event, "prompt")

    def test_unlinked_original_handoff_is_recognized_without_creating_a_chat_link(self) -> None:
        (self.folder / "chat-sessions.json").unlink()
        trace = "a" * 32
        portal_status.write_json(self.folder / "scenario-chat-started.json", {
            "phase": "scenario", "traceId": trace,
        })
        self.report("blocked")
        with patch.object(portal_progress_hook, "original_handoff", return_value=(self.slug, trace)):
            self.assertIn("deployment", portal_progress_hook.handle(
                self.root, self.event, "tool",
            )["additionalContext"])
        self.assertFalse((self.folder / "chat-sessions.json").exists())

    def test_unlinked_handoff_must_match_current_trace_and_not_replace_existing_link(self) -> None:
        trace = "a" * 32
        portal_status.write_json(self.folder / "scenario-chat-started.json", {
            "phase": "scenario", "traceId": trace,
        })
        self.report("blocked")
        other_session = str(uuid.uuid4())
        with patch.object(portal_progress_hook, "original_handoff", return_value=(self.slug, trace)):
            self.assertEqual({}, portal_progress_hook.handle(
                self.root, {**self.event, "sessionId": other_session}, "tool",
            ))
        (self.folder / "chat-sessions.json").unlink()
        with patch.object(portal_progress_hook, "original_handoff", return_value=(self.slug, "b" * 32)):
            self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "tool"))

    def test_handoff_history_checks_session_and_first_user_message(self) -> None:
        (self.folder / "chat-sessions.json").unlink()
        portal_status.write_json(self.folder / "scenario-chat-started.json", {
            "phase": "scenario", "traceId": "a" * 32,
        })
        self.report("blocked")
        history = self.root / ".copilot" / "session-state" / self.session / "events.jsonl"
        history.parent.mkdir(parents=True)
        prompt = (
            f"Follow the attached scenario handoff for {self.slug}. Report progress to portal_status.py. "
            f"FBC Builder chat trace: {'a' * 32}."
        )
        events = [
            {"type": "session.start", "data": {"sessionId": self.session}},
            {"type": "user.message", "data": {"content": prompt}},
        ]
        history.write_text(
            "".join(json.dumps(event) + "\n" for event in events) + "unread later content\n", encoding="utf-8",
        )
        with patch.object(portal_progress_hook.Path, "home", return_value=self.root):
            self.assertEqual((self.slug, "a" * 32), portal_progress_hook.original_handoff(self.session))
            self.assertIn("deployment", portal_progress_hook.handle(
                self.root, self.event, "tool",
            )["additionalContext"])
            events[0]["data"]["sessionId"] = str(uuid.uuid4())
            history.write_text("".join(json.dumps(event) + "\n" for event in events), encoding="utf-8")
            self.assertIsNone(portal_progress_hook.original_handoff(self.session))


if __name__ == "__main__":
    unittest.main()
