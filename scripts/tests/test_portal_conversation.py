"""Verify portal messaging preserves the native agent and approval boundaries."""

from __future__ import annotations

import hashlib
import http.client
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import portal_status
import portal_visualizer as portal


class ConversationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.studio = portal.Studio(self.root)
        self.slug = "test-scenario"
        self.saved = portal_status.scenario_state(self.root, self.slug)
        portal_status.write_json(self.saved / "request.json", {"projectSlug": self.slug})
        self.resource = "agent-host-session://copilot/existing"
        portal_status.write_json(self.saved / "chat-sessions.json", {
            "schemaVersion": 1, "sessions": {"scenario": {"resource": self.resource}},
        })
        self.data = {"projectSlug": self.slug, "phase": "scenario", "text": "Use supplier data.",
                     "requestId": "a" * 32}

    def bridge(self, slug: str, phase: str, action: str, request: str) -> dict:
        return {"status": "ready", "version": "0.3.0"} if action == "ping" else {"status": "dispatched"}

    def test_sending_is_persistent_idempotent_and_does_not_create_a_chat_or_approval(self) -> None:
        with (
            patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
            patch.object(self.studio, "chat_bridge", side_effect=self.bridge) as bridge,
            patch.object(portal.subprocess, "run") as launch,
        ):
            result = self.studio.send_message(self.data)
            self.assertEqual("dispatched", result["status"])
            self.assertEqual(result, self.studio.send_message(self.data))
        self.assertEqual(2, bridge.call_count)
        launch.assert_not_called()
        restored = portal.Studio(self.root).conversation(self.slug, "scenario")
        self.assertEqual("Use supplier data.", restored["messages"][0]["text"])
        self.assertNotIn("resource", restored["messages"][0])
        self.assertFalse((self.saved / "scoping-response.json").exists())
        self.assertFalse(self.studio.folder(self.slug).exists())
        self.assertEqual([], self.studio.conversation(self.slug, "composition")["messages"])

    def test_unknown_delivery_is_explicit_and_never_automatically_retried(self) -> None:
        def disconnected(slug: str, phase: str, action: str, request: str) -> dict:
            if action == "ping":
                return self.bridge(slug, phase, action, request)
            raise ValueError("No editor acknowledgement.")

        with (
            patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
            patch.object(self.studio, "chat_bridge", side_effect=disconnected) as bridge,
        ):
            result = self.studio.send_message(self.data)
            self.assertEqual("unknown", result["status"])
            self.assertIn("Check the existing VS Code chat", result["error"])
            self.assertEqual(result, self.studio.send_message(self.data))
        self.assertEqual(2, bridge.call_count)

    def test_suitability_message_checks_snapshot_before_dispatch_without_recording_approval(self) -> None:
        data = {**self.data, "suitabilityFingerprint": "reviewed"}
        with (
            patch.object(self.studio, "suitability_review", return_value={"available": True, "fingerprint": "new"}),
            patch.object(self.studio, "chat_bridge") as bridge,
        ):
            with self.assertRaisesRegex(ValueError, "review changed"):
                self.studio.send_message(data)
            bridge.assert_not_called()
        with (
            patch.object(self.studio, "suitability_review", return_value={"available": True, "fingerprint": "reviewed"}),
            patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
            patch.object(self.studio, "chat_bridge", side_effect=self.bridge),
            patch.object(portal.hack_workflow, "record_decision") as approve,
        ):
            self.assertEqual("dispatched", self.studio.send_message(data)["status"])
            approve.assert_not_called()

    def test_deployment_summary_message_requires_current_waiting_review_before_dispatch(self) -> None:
        folder = self.studio.folder(self.slug)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "06-deployment-summary.md"
        path.write_text("# What-if\n25 creates.\n", encoding="utf-8")
        portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Review what-if")
        fingerprint = self.studio.deployment_summary(self.slug)["fingerprint"]
        data = {**self.data, "deploymentSummaryFingerprint": fingerprint}
        path.write_text("# What-if\nChanged.\n", encoding="utf-8")
        with patch.object(self.studio, "chat_bridge") as bridge:
            with self.assertRaisesRegex(ValueError, "summary or pending decision changed"):
                self.studio.send_message(data)
            bridge.assert_not_called()
        data["deploymentSummaryFingerprint"] = self.studio.deployment_summary(self.slug)["fingerprint"]
        portal_status.report(self.root, self.slug, "deployment", "running", "Continuing")
        with patch.object(self.studio, "chat_bridge") as bridge:
            with self.assertRaisesRegex(ValueError, "summary or pending decision changed"):
                self.studio.send_message(data)
            bridge.assert_not_called()
        portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Review updated what-if")
        data["deploymentSummaryFingerprint"] = self.studio.deployment_summary(self.slug)["fingerprint"]
        with (
            patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
            patch.object(self.studio, "chat_bridge", side_effect=self.bridge),
            patch.object(portal.hack_workflow, "record_decision") as approve,
        ):
            self.assertEqual("dispatched", self.studio.send_message(data)["status"])
            approve.assert_not_called()

    def test_readiness_request_cannot_use_an_old_deployment_approval(self) -> None:
        folder = self.studio.folder(self.slug)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "deployment-review.md").write_text("# Reviewed deployment\n", encoding="utf-8")
        (folder / "06-deployment-summary.md").write_text("# Summary\n", encoding="utf-8")
        portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Review deployment")
        review = self.studio.deployment_review(self.slug)["fingerprint"]
        summary = self.studio.deployment_summary(self.slug)["fingerprint"]
        portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Authorize readiness",
                             decision="readiness-authorization")
        self.assertFalse(self.studio.deployment_review(self.slug)["canApprove"])
        self.assertFalse(self.studio.deployment_summary(self.slug)["canRespond"])
        with patch.object(self.studio, "chat_bridge") as bridge:
            for key, fingerprint in (
                ("deploymentReviewFingerprint", review),
                ("deploymentReviewFingerprint", self.studio.deployment_review(self.slug)["fingerprint"]),
                ("deploymentSummaryFingerprint", summary),
                ("deploymentSummaryFingerprint", self.studio.deployment_summary(self.slug)["fingerprint"]),
            ):
                with self.subTest(key=key), self.assertRaisesRegex(ValueError, "pending decision changed"):
                    self.studio.send_message({**self.data, key: fingerprint})
            bridge.assert_not_called()

    def test_current_deployment_review_can_be_sent_without_recording_approval(self) -> None:
        folder = self.studio.folder(self.slug)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "deployment-review.md").write_text("# Reviewed deployment\n", encoding="utf-8")
        portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Review deployment",
                             decision="deployment-ready-authorization",
                             completed_stages={stage: "Verified" for stage in (
                                 "requirements", "architecture", "diagrams", "bicep", "application",
                                 "local-validation")})
        data = {**self.data, "deploymentReviewFingerprint": self.studio.deployment_review(self.slug)["fingerprint"]}
        with (patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
              patch.object(self.studio, "chat_bridge", side_effect=self.bridge),
              patch.object(portal.hack_workflow, "record_decision") as approve):
            self.assertEqual("dispatched", self.studio.send_message(data)["status"])
            approve.assert_not_called()

    def test_untyped_review_cannot_be_sent_as_deployment_authorization(self) -> None:
        folder = self.studio.folder(self.slug)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "deployment-review.md").write_text("# Reviewed deployment\n", encoding="utf-8")
        portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Review proposal")
        review = self.studio.deployment_review(self.slug)
        self.assertFalse(review["canApprove"])
        with patch.object(self.studio, "chat_bridge") as bridge:
            with self.assertRaisesRegex(ValueError, "pending decision changed"):
                self.studio.send_message({**self.data, "deploymentReviewFingerprint": review["fingerprint"]})
            bridge.assert_not_called()

    def test_deployment_requires_ready_report_and_completed_local_milestones(self) -> None:
        folder = self.studio.folder(self.slug)
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "deployment-review.md").write_text("# Reviewed deployment\n", encoding="utf-8")
        (folder / "06-deployment-summary.md").write_text("# Existing notes\n", encoding="utf-8")
        portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Legacy decision",
                             decision="deployment-authorization",
                             completed_stages={stage: "Verified" for stage in (
                                 "bicep", "application", "local-validation")})
        review = self.studio.deployment_review(self.slug)
        self.assertFalse(review["canApprove"])
        self.assertFalse(self.studio.deployment_summary(self.slug)["canRespond"])
        with patch.object(self.studio, "chat_bridge") as bridge:
            with self.assertRaisesRegex(ValueError, "pending decision changed"):
                self.studio.send_message({**self.data, "deploymentReviewFingerprint": review["fingerprint"]})
            bridge.assert_not_called()

        portal_status.report(self.root, self.slug, "application", "failed", "Build failed", preserve_current=True)
        portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Ready report",
                             decision="deployment-ready-authorization")
        self.assertFalse(self.studio.deployment_review(self.slug)["canApprove"])
        portal_status.report(self.root, self.slug, "application", "completed", "Build verified", preserve_current=True)
        self.assertFalse(self.studio.deployment_review(self.slug)["canApprove"])
        for stage in ("requirements", "architecture", "diagrams"):
            portal_status.report(self.root, self.slug, stage, "completed", "Verified", preserve_current=True)
        self.assertTrue(self.studio.deployment_review(self.slug)["canApprove"])
        portal_status.report(self.root, self.slug, "architecture", "running", "Design updated", preserve_current=True)
        self.assertFalse(self.studio.deployment_review(self.slug)["canApprove"])
        portal_status.report(self.root, self.slug, "architecture", "completed", "Verified", preserve_current=True)
        portal_status.report(self.root, self.slug, "requirements", "blocked", "Resolve blocker", preserve_current=True)
        self.assertFalse(self.studio.deployment_review(self.slug)["canApprove"])

    def test_review_hash_is_file_verifiable_and_survives_display_only_reports(self) -> None:
        folder = self.studio.folder(self.slug)
        folder.mkdir(parents=True, exist_ok=True)
        content = b"\xef\xbb\xbf# Review\r\n\r\n## Read-only readiness authorization\r\nRead selected target quota.\r\n"
        (folder / "deployment-review.md").write_bytes(content)
        (folder / "06-deployment-summary.md").write_bytes(content)
        for key, kind, read_review in (
            ("readinessReviewFingerprint", "readiness", self.studio.deployment_review),
            ("deploymentReviewFingerprint", "deployment", self.studio.deployment_review),
            ("deploymentSummaryFingerprint", "deployment-summary", self.studio.deployment_summary),
        ):
            with self.subTest(kind=kind):
                decision = {"readiness": "readiness-authorization",
                            "deployment": "deployment-ready-authorization"}.get(kind)
                portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Review target",
                                     decision=decision, completed_stages=(
                                         {stage: "Verified" for stage in (
                                             "requirements", "architecture", "diagrams", "bicep",
                                             "application", "local-validation")}
                                         if kind == "deployment" else None))
                review = read_review(self.slug)
                self.assertEqual(hashlib.sha256(content).hexdigest(), review["fingerprint"])
                portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Still awaiting response",
                                     decision=decision)
                self.assertEqual(review["fingerprint"], read_review(self.slug)["fingerprint"])
                data = {**self.data, key: review["fingerprint"], "requestId": {"readiness": "b", "deployment": "c",
                                                                            "deployment-summary": "d"}[kind] * 32}
                with (patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
                      patch.object(self.studio, "chat_bridge", side_effect=self.bridge)):
                    result = self.studio.send_message(data)
                self.assertEqual("dispatched", result["status"])
                self.assertEqual({"kind": kind, **{field: review[field] for field in ("path", "fingerprint", "text")}},
                                 result["reviewContext"])
                saved = portal.scenario_catalog.read_json(
                    self.saved / "messages" / "scenario" / f"{data['requestId']}.json")
                self.assertEqual(result["reviewContext"], saved["reviewContext"])

    def test_readiness_requires_a_current_detailed_review_and_never_approves_deployment(self) -> None:
        folder = self.studio.folder(self.slug)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "deployment-review.md"
        path.write_text("# Deployment\n", encoding="utf-8")
        portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Authorize readiness",
                             decision="readiness-authorization")
        self.assertFalse(self.studio.deployment_review(self.slug)["canAuthorizeReadiness"])
        path.write_text("# Review\n\n## Read-only readiness authorization\nRead quota for the selected target.\n",
                        encoding="utf-8")
        review = self.studio.deployment_review(self.slug)
        self.assertTrue(review["canAuthorizeReadiness"])
        self.assertFalse(review["canApprove"])
        data = {**self.data, "readinessReviewFingerprint": review["fingerprint"]}
        path.write_text(path.read_text(encoding="utf-8") + "Changed.\n", encoding="utf-8")
        with patch.object(self.studio, "chat_bridge") as bridge:
            with self.assertRaisesRegex(ValueError, "readiness review or pending decision changed"):
                self.studio.send_message(data)
            bridge.assert_not_called()
        data["readinessReviewFingerprint"] = self.studio.deployment_review(self.slug)["fingerprint"]
        with (patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
              patch.object(self.studio, "chat_bridge", side_effect=self.bridge),
              patch.object(portal.hack_workflow, "record_decision") as approve):
            self.assertEqual("dispatched", self.studio.send_message(data)["status"])
            approve.assert_not_called()
        portal_status.report(self.root, self.slug, "deployment", "waiting_for_user", "Review deployment")
        with patch.object(self.studio, "chat_bridge") as bridge:
            with self.assertRaisesRegex(ValueError, "readiness review or pending decision changed"):
                self.studio.send_message({**data, "requestId": "b" * 32})
            bridge.assert_not_called()

    def test_readiness_scope_allows_nested_headings_but_not_empty_sections(self) -> None:
        folder = self.studio.folder(self.slug)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "deployment-review.md"
        portal_status.report(self.root, self.slug, "architecture", "waiting_for_user", "Authorize readiness",
                             decision="readiness-authorization")
        for content in (
            "## Read-only readiness authorization\n### Scope\nRead selected-target quota.\n## Deployment\n",
            "## Read-only readiness authorization\r\n### Scope\r\nRead selected-target quota.\r\n## Deployment\r\n",
        ):
            path.write_bytes(content.encode("utf-8"))
            self.assertTrue(self.studio.deployment_review(self.slug)["canAuthorizeReadiness"])
        for content in (
            "## Read-only readiness authorization\n### Scope\n## Deployment\nRead quota.\n",
            "## Read-only readiness authorization\n## Deployment\nRead quota.\n",
        ):
            path.write_text(content, encoding="utf-8")
            self.assertFalse(self.studio.deployment_review(self.slug)["canAuthorizeReadiness"])

    def test_pending_continuation_rejects_changed_stage_or_phase(self) -> None:
        portal_status.report(self.root, self.slug, "architecture", "waiting_for_user", "Continue?")
        fingerprint = self.studio.scenario(self.slug)["pendingFingerprint"]
        data = {**self.data, "pendingStageFingerprint": fingerprint, "pendingStage": "architecture"}
        with patch.object(self.studio, "chat_bridge") as bridge:
            with self.assertRaisesRegex(ValueError, "pending stage changed"):
                self.studio.send_message({**data, "pendingStage": "deployment"})
            portal_status.report(self.root, self.slug, "architecture", "waiting_for_user", "Different decision")
            with self.assertRaisesRegex(ValueError, "pending stage changed"):
                self.studio.send_message(data)
            bridge.assert_not_called()
        data["pendingStageFingerprint"] = self.studio.scenario(self.slug)["pendingFingerprint"]
        with (patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
              patch.object(self.studio, "chat_bridge", side_effect=self.bridge)):
            self.assertEqual("dispatched", self.studio.send_message(data)["status"])

    def test_only_proven_predispatch_failure_can_be_explicitly_retried(self) -> None:
        with (
            patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
            patch.object(self.studio, "chat_bridge", side_effect=[
                {"status": "ready", "version": "0.3.0"}, {"status": "failed", "error": "Native opener unavailable."},
                {"status": "ready", "version": "0.3.0"}, {"status": "dispatched"},
            ]),
        ):
            self.assertEqual("failed", self.studio.send_message(self.data)["status"])
            self.assertEqual("dispatched", self.studio.send_message(self.data)["status"])
        with self.assertRaisesRegex(ValueError, "another message"):
            self.studio.send_message({**self.data, "text": "Different"})

    def test_old_bridge_and_missing_session_fail_before_submission(self) -> None:
        with (
            patch.object(portal.scenario_chat, "resolve", return_value={"resource": self.resource}),
            patch.object(self.studio, "chat_bridge", return_value={"status": "ready", "version": "0.2.3"}) as bridge,
        ):
            with self.assertRaisesRegex(ValueError, "0.3.0"):
                self.studio.send_message(self.data)
        self.assertEqual(1, bridge.call_count)
        self.assertFalse((self.saved / "messages").exists())
        with patch.object(portal.scenario_chat, "resolve", side_effect=ValueError("No matching existing conversation")):
            with self.assertRaisesRegex(ValueError, "existing conversation"):
                self.studio.send_message(self.data)

    def test_invalid_input_and_legacy_worker_cannot_send(self) -> None:
        with patch.object(self.studio, "chat_bridge") as bridge:
            for change in ({"phase": "other"}, {"projectSlug": "../elsewhere"}, {"text": ""},
                           {"text": "x" * 8001}, {"requestId": "../bad"}, {"requestId": None}):
                with self.subTest(change=change), self.assertRaises(ValueError):
                    self.studio.send_message({**self.data, **change})
            portal_status.write_json(self.studio.state / "projects" / f"{self.slug}.json", {"writer": "old-worker"})
            with self.assertRaisesRegex(ValueError, "legacy worker"):
                self.studio.send_message(self.data)
        bridge.assert_not_called()

    def test_reports_keep_bounded_history_and_separate_composition_from_reference(self) -> None:
        for index in range(105):
            portal_status.report(self.root, self.slug, "requirements", "running", f"Report {index}")
        portal_status.report(self.root, self.slug, "hack-content", "waiting_for_user", "Choose challenge emphasis.")
        stored = json.loads((self.saved / "status.json").read_text())
        self.assertEqual(100, len(stored["events"]))
        reference = self.studio.conversation(self.slug, "scenario")["messages"]
        self.assertEqual(99, len(reference))
        self.assertEqual("Report 104", reference[-1]["text"])
        self.assertEqual("Choose challenge emphasis.",
                         self.studio.conversation(self.slug, "composition")["messages"][0]["text"])
        self.assertEqual("Report 104", stored["steps"]["requirements"]["summary"])

    def test_legacy_reports_are_visible_without_rewriting_them_or_resolving_sessions(self) -> None:
        path = self.saved / "status.json"
        portal_status.write_json(path, {"steps": {
            "requirements": {"status": "waiting_for_user", "summary": "Which audience?"},
        }})
        before = path.read_bytes()
        with patch.object(portal.scenario_chat, "resolve") as resolve:
            self.assertEqual("Which audience?", self.studio.conversation(self.slug, "scenario")["messages"][0]["text"])
        resolve.assert_not_called()
        self.assertEqual(before, path.read_bytes())
        portal_status.report(self.root, self.slug, "requirements", "running", "Applying the audience answer.")
        history = self.studio.conversation(self.slug, "scenario")["messages"]
        self.assertEqual(["Which audience?", "Applying the audience answer."], [item["text"] for item in history])

    def test_http_conversation_reads_do_not_dispatch_and_cross_origin_posts_are_blocked(self) -> None:
        server = portal.make_server(self.root, 0)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        self.addCleanup(connection.close)
        with patch.object(server.app, "chat_bridge") as bridge:
            connection.request("GET", f"/api/conversation?project={self.slug}&phase=scenario")
            response = connection.getresponse()
            self.assertEqual(200, response.status)
            self.assertTrue(json.loads(response.read())["canSend"])
            connection.request("POST", "/api/conversation/send", json.dumps(self.data),
                               {"Content-Type": "application/json", "Origin": "https://unrelated.test"})
            response = connection.getresponse()
            self.assertEqual(403, response.status)
            response.read()
        bridge.assert_not_called()
