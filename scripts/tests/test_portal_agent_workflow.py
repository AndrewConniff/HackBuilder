"""Verify multi-agent reviews are read-only reports and explicit existing-chat relays."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import time
import unittest
from email.message import Message
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import portal_status
import portal_visualizer as portal


class PortalAgentWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="portal-workflow-test-", dir=Path.cwd())
        self.addCleanup(self.cleanup_root)
        self.root = Path(self.temp.name)
        self.slug = "test-scenario"
        self.studio = portal.Studio(self.root)
        native_uri = patch.object(self.studio, "open_chat_uri", side_effect=AssertionError("Native URI calls are mocked"))
        native_uri.start()
        self.addCleanup(native_uri.stop)
        self.saved = portal_status.scenario_state(self.root, self.slug)
        portal_status.write_json(self.saved / "request.json", {"projectSlug": self.slug})
        self.resource = "agent-host-session://copilot/existing-conductor"
        portal_status.write_json(self.saved / "chat-sessions.json", {
            "schemaVersion": 1, "sessions": {"scenario": {"resource": self.resource}},
        })
        self.review = {
            "kind": "deployment", "title": "Azure scope", "summary": "Review the exact target.",
            "details": {"target": {"tenant": "synthetic-tenant", "resourceGroup": "rg-test"},
                        "checks": [{"name": "what-if", "status": "pending", "reason": "Group not created"}],
                        "limitations": ["No runtime success yet."]},
            "artifacts": ["06-deployment-summary.md"], "artifactHashes": {"06-deployment-summary.md": "c" * 64},
            "fingerprint": "a" * 64, "scopeFingerprint": "b" * 64, "status": "waiting_for_user",
            "updatedAtUtc": "2026-12-27T20:00:00Z",
        }
        self.workflow = {"schemaVersion": 1, "initialized": True, "tasks": [], "reviews": [self.review],
                         "limitations": ["Native activity is unknown."]}
        overview = patch.object(portal.agent_workflow, "overview", return_value=self.workflow)
        self.overview = overview.start()
        self.addCleanup(overview.stop)
        self.data = {"projectSlug": self.slug, "kind": "deployment", "fingerprint": "a" * 64,
                     "confirmed": True, "requestId": "d" * 32}

    def cleanup_root(self) -> None:
        for attempt in range(10):
            try:
                self.temp.cleanup()
                return
            except PermissionError:
                if attempt == 9:
                    raise
                time.sleep(0.2)

    def bridge(self, slug: str, phase: str, action: str, request: str) -> dict:
        self.assertEqual(self.slug, slug)
        self.assertEqual("scenario", phase)
        return {"status": "ready", "version": "0.4.3"} if action == "ping" else {"status": "dispatched"}

    def test_overview_and_hack_reports_stay_read_only_in_the_scenario_conversation(self) -> None:
        portal_status.report(self.root, self.slug, "hack-content", "running", "Authoring challenges.")
        with patch.object(self.studio, "chat_bridge") as bridge, patch.object(portal.agent_workflow, "decision") as approve:
            item = self.studio.scenario(self.slug)
            scenario = self.studio.conversation(self.slug, "scenario")
            legacy = self.studio.conversation(self.slug, "composition")
        self.assertEqual(self.workflow, item["workflow"])
        self.assertFalse(item["actions"]["canCompose"])
        self.assertEqual("Authoring challenges.", scenario["messages"][0]["text"])
        self.assertTrue(scenario["canSend"])
        self.assertEqual("Authoring challenges.", legacy["messages"][0]["text"])
        bridge.assert_not_called()
        approve.assert_not_called()
        self.assertFalse((self.saved / "agent-workflow.json").exists())
        self.workflow["initialized"] = False
        self.assertEqual([], self.studio.conversation(self.slug, "scenario")["messages"])

    def test_unreadable_workflow_is_visible_and_cannot_unlock_legacy_composition(self) -> None:
        self.overview.side_effect = ValueError("Unreadable agent-workflow.json")
        item = self.studio.scenario(self.slug)
        self.assertIsNone(item["workflow"]["initialized"])
        self.assertIn("Unreadable agent-workflow.json", item["workflow"]["error"])
        self.assertFalse(item["actions"]["canCompose"])

    def test_three_explicit_decisions_relay_full_scope_once_without_recording_approval(self) -> None:
        for index, kind in enumerate(("deployment", "suitability", "publication")):
            with self.subTest(kind=kind):
                review = {**self.review, "kind": kind}
                data = {**self.data, "kind": kind, "requestId": str(index + 1) * 32}
                with (
                    patch.object(portal.agent_workflow, "current_review", return_value=review) as current,
                    patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
                    patch.object(self.studio, "chat_bridge", side_effect=self.bridge) as bridge,
                    patch.object(portal.agent_workflow, "decision") as approve,
                    patch.object(portal.hack_workflow, "record_decision") as suitability,
                    patch.object(portal.subprocess, "run") as launch,
                ):
                    result = self.studio.workflow_decision(data)
                    self.assertEqual(result, self.studio.workflow_decision(data))
                self.assertEqual("dispatched", result["status"])
                self.assertEqual(review, result["reviewContext"])
                self.assertEqual(self.resource, result["resource"])
                self.assertIn(f"--fingerprint {review['fingerprint']}", result["text"])
                self.assertIn(json.dumps(review, ensure_ascii=False, sort_keys=True, indent=2), result["text"])
                self.assertEqual(2, bridge.call_count)
                self.assertTrue(all(call.args == (self.root, self.slug, kind) for call in current.call_args_list))
                approve.assert_not_called()
                suitability.assert_not_called()
                launch.assert_not_called()
                restored = portal.Studio(self.root).conversation(self.slug, "scenario")["messages"]
                self.assertEqual(kind, next(value for value in restored if value["id"] == data["requestId"])
                                 ["workflowReviewKind"])

    def test_stale_cross_scenario_and_nonwaiting_reviews_never_dispatch(self) -> None:
        for change in (
            {"fingerprint": "e" * 64}, {"status": "stale"}, {"status": "approved"},
            {"projectSlug": "other-scenario"},
        ):
            with self.subTest(change=change):
                data = {**self.data, **({"projectSlug": change["projectSlug"]} if "projectSlug" in change else {})}
                review = {**self.review, **change}
                if "projectSlug" in change:
                    review["fingerprint"] = "e" * 64
                with (patch.object(portal.agent_workflow, "current_review", return_value=review),
                      patch.object(self.studio, "chat_bridge") as bridge):
                    with self.assertRaises(ValueError):
                        self.studio.workflow_decision(data)
                    bridge.assert_not_called()
        with (patch.object(portal.agent_workflow, "current_review", side_effect=ValueError("Scope changed")),
              patch.object(self.studio, "chat_bridge") as bridge):
            with self.assertRaisesRegex(ValueError, "Scope changed"):
                self.studio.workflow_decision(self.data)
            bridge.assert_not_called()

    def test_explicit_approval_resolves_existing_chat_without_cached_send_capability(self) -> None:
        with (
            patch.object(self.studio, "chat_sessions", return_value={}),
            patch.object(portal.agent_workflow, "current_review", return_value=self.review),
            patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}) as resolve,
            patch.object(self.studio, "chat_bridge", side_effect=self.bridge),
            patch.object(portal.agent_workflow, "decision") as approve,
        ):
            self.assertFalse(self.studio.conversation(self.slug, "scenario")["canSend"])
            result = self.studio.workflow_decision(self.data)
        resolve.assert_called_once_with(self.root, self.slug, "scenario")
        self.assertEqual("dispatched", result["status"])
        self.assertEqual(self.resource, result["resource"])
        approve.assert_not_called()

    def test_missing_existing_chat_fails_before_any_message_is_submitted(self) -> None:
        with (
            patch.object(portal.agent_workflow, "current_review", return_value=self.review),
            patch.object(portal.scenario_chat, "resolve", side_effect=ValueError("Existing chat unavailable")),
            patch.object(self.studio, "chat_bridge") as bridge,
            patch.object(portal.agent_workflow, "decision") as approve,
        ):
            with self.assertRaisesRegex(ValueError, "Existing chat unavailable"):
                self.studio.workflow_decision(self.data)
        bridge.assert_not_called()
        approve.assert_not_called()
        self.assertFalse((self.saved / "messages" / "scenario" / f"{self.data['requestId']}.json").exists())

    def test_review_is_rechecked_after_bridge_connection_before_dispatch(self) -> None:
        with (
            patch.object(portal.agent_workflow, "current_review",
                         side_effect=[self.review, self.review, {**self.review, "scopeFingerprint": "e" * 64}]),
            patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
            patch.object(self.studio, "chat_bridge", side_effect=self.bridge) as bridge,
        ):
            with self.assertRaisesRegex(ValueError, "changed while connecting"):
                self.studio.workflow_decision(self.data)
            self.assertEqual(["ping"], [call.args[2] for call in bridge.call_args_list])
            self.assertFalse((self.saved / "messages" / "scenario" / f"{self.data['requestId']}.json").exists())

    def test_full_large_review_is_relayed_but_oversized_scope_is_never_truncated(self) -> None:
        review = {**self.review, "details": {"fullScope": "x" * 9000}}
        with (
            patch.object(portal.agent_workflow, "current_review", return_value=review),
            patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
            patch.object(self.studio, "chat_bridge", side_effect=self.bridge),
        ):
            result = self.studio.workflow_decision(self.data)
        self.assertGreater(len(result["text"]), 8000)
        self.assertEqual(review, result["reviewContext"])
        self.assertIn("x" * 9000, result["text"])
        review["details"]["fullScope"] = "x" * portal.WORKFLOW_MESSAGE_LIMIT
        with (patch.object(portal.agent_workflow, "current_review", return_value=review),
              patch.object(self.studio, "chat_bridge") as bridge):
            with self.assertRaisesRegex(ValueError, "Oversized reviews"):
                self.studio.workflow_decision({**self.data, "requestId": "e" * 32})
            bridge.assert_not_called()

    def test_unknown_delivery_never_retries_but_a_proven_failure_reuses_its_request_id(self) -> None:
        for status in ("unknown", "failed"):
            with self.subTest(status=status):
                def delivery(slug: str, phase: str, action: str, request: str) -> dict:
                    if action == "ping":
                        return self.bridge(slug, phase, action, request)
                    return {"status": status, "error": "Check the existing chat."}

                data = {**self.data, "requestId": ("e" if status == "unknown" else "f") * 32}
                with (
                    patch.object(portal.agent_workflow, "current_review", return_value=self.review),
                    patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
                    patch.object(self.studio, "chat_bridge", side_effect=delivery) as bridge,
                ):
                    self.assertEqual(status, self.studio.workflow_decision(data)["status"])
                    self.assertEqual(status, self.studio.workflow_decision(data)["status"])
                    messages = [call.args[3] for call in bridge.call_args_list if call.args[2] == "message"]
                    self.assertEqual([data["requestId"]] * (1 if status == "unknown" else 2), messages)

    def test_already_approved_known_delivery_returns_receipt_without_reapproval(self) -> None:
        with (patch.object(portal.agent_workflow, "current_review", return_value=self.review),
              patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
              patch.object(self.studio, "chat_bridge", side_effect=self.bridge)):
            result = self.studio.workflow_decision(self.data)
        with (patch.object(portal.agent_workflow, "current_review", return_value={**self.review, "status": "approved"}),
              patch.object(self.studio, "chat_bridge") as bridge):
            self.assertEqual(result, self.studio.workflow_decision(self.data))
            with self.assertRaisesRegex(ValueError, "already approved"):
                self.studio.workflow_decision({**self.data, "requestId": "e" * 32})
            bridge.assert_not_called()

    def test_decision_input_and_direct_message_metadata_are_validated_before_delivery(self) -> None:
        for change in (
            {"confirmed": False}, {"confirmed": "true"}, {"kind": "architecture"}, {"kind": []},
            {"fingerprint": "bad"}, {"requestId": "../other"}, {"projectSlug": "../other"},
        ):
            with self.subTest(change=change), patch.object(self.studio, "chat_bridge") as bridge:
                with self.assertRaises((ValueError, TypeError)):
                    self.studio.workflow_decision({**self.data, **change})
                bridge.assert_not_called()
        with patch.object(self.studio, "chat_bridge") as bridge:
            with self.assertRaisesRegex(ValueError, "existing scenario conversation"):
                self.studio.send_message({
                    "projectSlug": self.slug, "phase": "composition", "requestId": "a" * 32, "text": "Approve.",
                    "workflowReviewKind": "deployment", "workflowReviewFingerprint": self.review["fingerprint"],
                })
            bridge.assert_not_called()

    def test_endpoint_validates_and_relays_only_small_explicit_decision_input(self) -> None:
        handler = object.__new__(portal.Handler)
        handler.path = "/api/workflow/decision"
        handler.server = SimpleNamespace(app=self.studio, server_port=8765)
        handler.headers = Message()
        handler.headers["Host"] = "127.0.0.1:8765"
        handler.headers["Content-Type"] = "application/json"
        body = json.dumps(self.data).encode()
        handler.headers["Content-Length"] = str(len(body))
        handler.rfile = io.BytesIO(body)
        with patch.object(handler, "send") as send, patch.object(self.studio, "workflow_decision",
                                                               return_value={"status": "dispatched"}) as relay:
            handler.do_POST()
        relay.assert_called_once_with(self.data)
        send.assert_called_once_with(200, {"status": "dispatched"})

    def test_complete_import_handoff_requests_automatic_three_gate_workflow_without_execution(self) -> None:
        portal_status.write_json(self.saved / "request.json", {
            "projectSlug": self.slug, "inputPath": "input", "intakeMode": "build", "agenticPattern": "ai-decides",
        })
        (self.studio.folder(self.slug) / "input").mkdir(parents=True)
        with (
            patch.object(self.studio, "catalog", return_value={
                "agenticPatterns": [{"id": "ai-decides", "name": "Let AI decide"}],
            }),
            patch.object(portal.scenario_match, "recommend", return_value={"matches": [], "errors": []}),
            patch.object(portal.shutil, "which", return_value="code"),
            patch.object(portal.subprocess, "run", return_value=Mock(returncode=0)) as launch,
            patch.object(portal.agent_workflow, "decision") as approve,
        ):
            self.studio.handoff(self.slug, "scenario", new_chat=True)
        text = (self.saved / "scenario-handoff.txt").read_text(encoding="utf-8")
        self.assertIn("THREE normal user approvals", text)
        self.assertIn("Do not assume a fixed requirements filename or path", text)
        self.assertIn("intakeWarnings", text)
        self.assertIn("ONE az-01-conductor native conversation", text)
        self.assertIn("automatically delegate HackCreator", text)
        self.assertNotIn("stop for brief confirmation", text.lower())
        self.assertNotIn("do not start hack composition", text.lower())
        self.assertEqual(2, launch.call_count)
        approve.assert_not_called()


if __name__ == "__main__":
    unittest.main()
