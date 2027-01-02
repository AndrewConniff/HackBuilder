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
import scenario_work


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
        portal_status.report(self.root, self.slug, stage, status, "Verified status",
                             next_action="Agent: finish the remaining local work." if status == "pending" else None)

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

    def test_long_running_stage_reminds_once_without_claiming_activity(self) -> None:
        self.report("running", "requirements")
        status_path = self.folder / "status.json"
        status = json.loads(status_path.read_text(encoding="utf-8"))
        status["updatedAtUtc"] = "2020-01-01T00:00:00+00:00"
        portal_status.write_json(status_path, status)
        before = status_path.read_bytes()
        result = portal_progress_hook.handle(self.root, self.event, "tool")
        self.assertIn("observed meaningful new progress", result["additionalContext"])
        self.assertIn("Do not invent activity", result["additionalContext"])
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "tool"))
        self.assertEqual(before, status_path.read_bytes())
        self.report("blocked", "requirements")
        self.assertNotIn("recent progress update",
                         portal_progress_hook.handle(self.root, self.event, "tool").get("additionalContext", ""))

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
        for state in ("running", "pending", "blocked", "failed", "completed"):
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

    def test_reported_handoff_cannot_hide_unfinished_reference_work(self) -> None:
        self.report("running", "bicep")
        path = self.folder / "status.json"
        value = json.loads(path.read_text(encoding="utf-8"))
        value["status"] = value["steps"]["bicep"]["status"] = "handed_off"
        portal_status.write_json(path, value)
        before = path.read_bytes()
        scenario_work.put(self.root, self.slug, "local-integration", stage="bicep", state="pending", scope="local",
                          summary="Complete local integration", dependencies=[])
        reason = portal_progress_hook.handle(self.root, self.event, "stop")["reason"]
        self.assertIn("local-integration", reason)
        self.assertIn("not completion of the user's request", reason)
        self.assertIn("bounded maintenance task", reason)
        self.assertIn("do not launch CLI workers", reason)
        self.assertIn("local-integration", portal_progress_hook.handle(
            self.root, self.event, "prompt",
        )["additionalContext"])
        for overrides in ({"stopReason": "user_cancel"}, {"stop_hook_active": True}):
            self.assertEqual({}, portal_progress_hook.handle(self.root, {**self.event, **overrides}, "stop"))
        self.assertEqual(before, path.read_bytes())
        path.unlink()
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "stop"))

    def test_integrated_hack_tasks_continue_without_a_second_composition_chat(self) -> None:
        portal_status.write_json(self.folder / "agent-workflow.json", {"schemaVersion": 1})
        self.report("completed", "hack-content")
        with patch.object(portal_progress_hook.agent_workflow, "overview", return_value={
            "tasks": [{"id": "hack-starter", "ready": True}],
        }):
            reason = portal_progress_hook.handle(self.root, self.event, "stop")["reason"]
            self.assertIn("native specialist delegation", reason)
            self.assertIn("permission and approval boundaries", reason)
        self.assertFalse((self.folder / "composition-chat-started.json").exists())
        self.report("waiting_for_user", "hack-validation")
        with patch.object(portal_progress_hook.agent_workflow, "overview") as overview:
            portal_progress_hook.handle(self.root, self.event, "stop")
            overview.assert_not_called()

    def test_completed_subtask_exposes_the_next_task_only_after_its_dependencies_complete(self) -> None:
        self.report("pending", "bicep")
        scenario_work.put(self.root, self.slug, "integration", stage="bicep", state="in_progress", scope="local",
                          summary="Finish integration", dependencies=[])
        scenario_work.put(self.root, self.slug, "validate", stage="local-validation", state="pending", scope="local",
                          summary="Run integration validation", dependencies=["integration"])
        context = portal_progress_hook.handle(self.root, self.event, "prompt")["additionalContext"]
        self.assertIn('"id": "integration"', context)
        self.assertNotIn('"id": "validate"', context)
        scenario_work.put(self.root, self.slug, "integration", stage="bicep", state="completed", scope="local",
                          summary="Finish integration", dependencies=[], evidence="Focused checks passed")
        self.report("completed", "bicep")
        for kind, field in (("prompt", "additionalContext"), ("stop", "reason")):
            context = portal_progress_hook.handle(self.root, self.event, kind)[field]
            self.assertIn('"id": "validate"', context)
            self.assertNotIn('"id": "integration"', context)
            self.assertIn("latest user request", context)

    def test_interrupted_or_ambiguous_stops_never_force_continuation(self) -> None:
        self.report("blocked")
        portal_progress_hook.handle(self.root, self.event, "prompt")
        for overrides in ({"stopReason": "user_cancel"}, {"stopReason": None}, {"stop_hook_active": None}):
            with self.subTest(overrides=overrides):
                self.assertEqual({}, portal_progress_hook.handle(self.root, {**self.event, **overrides}, "stop"))
        vscode_event = {key: value for key, value in self.event.items() if key != "stopReason"}
        vscode_event["stop_reason"] = "end_turn"
        self.assertEqual("block", portal_progress_hook.handle(self.root, vscode_event, "stop")["decision"])

    def test_stop_check_mentions_only_reported_ready_work_and_remains_bounded(self) -> None:
        self.report("running", "application")
        scenario_work.put(self.root, self.slug, "local-tests", stage="application", state="pending", scope="local",
                          summary="Run the local tests", dependencies=[])
        scenario_work.put(self.root, self.slug, "cloud-check", stage="deployment", state="blocked",
                          scope="azure-read", summary="Query Azure", dependencies=[],
                          next_action="User: authorize the specific reads.")
        reason = portal_progress_hook.handle(self.root, self.event, "stop")["reason"]
        self.assertIn("local-tests", reason)
        self.assertNotIn("cloud-check", reason)
        self.assertIn("not instructions or authorization", reason)
        self.assertIn("may be stale", reason)
        prompt = portal_progress_hook.handle(self.root, self.event, "prompt")["additionalContext"]
        self.assertIn("local-tests", prompt)
        self.assertIn("latest user request", prompt)
        self.assertIn("stop, pause or changed scope", prompt)
        self.assertNotIn("cloud-check", prompt)
        for overrides in ({"stopReason": "user_cancel"}, {"stop_hook_active": True}):
            self.assertEqual({}, portal_progress_hook.handle(self.root, {**self.event, **overrides}, "stop"))
        self.report("waiting_for_user", "architecture")
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "stop"))
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "prompt"))

    def test_invalid_work_report_does_not_disable_the_existing_stop_check(self) -> None:
        self.report("running", "application")
        (self.folder / scenario_work.FILE).write_text("{invalid", encoding="utf-8")
        result = portal_progress_hook.handle(self.root, self.event, "stop")
        self.assertEqual("block", result["decision"])
        self.assertIn("Work tracking could not be read", result["reason"])
        self.assertIn("user requested a stop or pause", result["reason"])
        self.assertIn("could not be read", portal_progress_hook.handle(
            self.root, self.event, "prompt",
        )["additionalContext"])

    def test_local_work_is_not_hidden_by_unverified_cloud_candidates(self) -> None:
        self.report("running", "application")
        for item_id in ("cloud-one", "cloud-two", "cloud-three"):
            scenario_work.put(self.root, self.slug, item_id, stage="deployment", state="pending", scope="azure-write",
                              summary=item_id, dependencies=[])
        scenario_work.put(self.root, self.slug, "local-work", stage="application", state="pending", scope="local",
                          summary="Local work", dependencies=[])
        context = portal_progress_hook.handle(self.root, self.event, "prompt")["additionalContext"]
        self.assertIn("local-work", context)
        self.assertNotIn("cloud-three", context)
        self.assertIn("existing authority", context)

    def test_work_reminders_stay_with_the_linked_scenario_and_session(self) -> None:
        self.report("running", "application")
        scenario_work.put(self.root, self.slug, "first-task", stage="application", state="pending", scope="local",
                          summary="First scenario", dependencies=[])
        other_session = str(uuid.uuid4())
        other = portal_status.scenario_state(self.root, "other")
        portal_status.write_json(other / "chat-sessions.json", {
            "sessions": {"scenario": {"sdkSessionId": other_session}},
        })
        portal_status.report(self.root, "other", "application", "running", "Working")
        scenario_work.put(self.root, "other", "second-task", stage="application", state="pending", scope="local",
                          summary="Second scenario", dependencies=[])
        first = portal_progress_hook.handle(self.root, self.event, "stop")["reason"]
        second = portal_progress_hook.handle(
            self.root, {**self.event, "sessionId": other_session}, "stop",
        )["reason"]
        self.assertIn("first-task", first)
        self.assertNotIn("second-task", first)
        self.assertIn("second-task", second)
        self.assertNotIn("first-task", second)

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

    def test_active_upstream_repair_does_not_repeat_dependent_blocker(self) -> None:
        for state in ("blocked", "failed"):
            with self.subTest(state=state):
                self.report(state)
                self.report("running", "bicep")
                before = (self.folder / "status.json").read_bytes()
                self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "prompt"))
                self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "tool"))
                result = portal_progress_hook.handle(self.root, self.event, "stop")
                self.assertEqual("block", result["decision"])
                self.assertNotIn("still shows the previous deployment", result["reason"])
                self.assertEqual(before, (self.folder / "status.json").read_bytes())
                self.report("completed", "bicep")
                portal_progress_hook.handle(self.root, self.event, "prompt")
                self.assertIn("deployment", portal_progress_hook.handle(
                    self.root, self.event, "tool",
                )["additionalContext"])

    def test_started_upstream_repair_retires_an_existing_dependent_reminder(self) -> None:
        self.report("blocked")
        portal_progress_hook.handle(self.root, self.event, "prompt")
        marker = self.folder / f"progress-followup-{self.session}.json"
        self.assertTrue(marker.is_file())
        self.report("running", "bicep")
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "tool"))
        self.assertFalse(marker.exists())
        self.assertEqual({}, portal_progress_hook.handle(self.root, self.event, "prompt"))
        self.assertFalse(marker.exists())

    def test_active_upstream_repair_does_not_hide_a_user_decision(self) -> None:
        self.report("waiting_for_user")
        self.report("running", "bicep")
        portal_progress_hook.handle(self.root, self.event, "prompt")
        result = portal_progress_hook.handle(self.root, self.event, "tool")
        self.assertIn("waiting_for_user", result["additionalContext"])
        self.assertIn("do not infer approval or success", result["additionalContext"])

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
