"""Check source-bound remote build consent and failure handling without Azure calls."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agent_workflow
import remote_container_build as remote


class RemoteBuildTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.scenario = Path(self.temporary.name)
        for name in ("Dockerfile", ".dockerignore", "NuGet.Config"):
            (self.scenario / name).write_text("Synthetic input", encoding="utf-8")
        self.review = {
            "fingerprint": "reviewed-source-fingerprint",
            "details": {
                "subscriptionId": "synthetic-subscription", "resourceGroup": "synthetic-group",
                "remoteBuild": {
                    "registry": "syntheticregistry", "image": "example:reviewed", "cost": "Reviewed cost",
                    "sourceUpload": True, "testsBeforeRollout": True,
                },
            },
        }

    def test_planning_never_executes_or_requires_write_approval(self) -> None:
        with (
            patch.object(agent_workflow, "current_review", return_value=self.review),
            patch.object(agent_workflow, "folder", return_value=self.scenario),
            patch.object(remote.shutil, "which", return_value="az"),
            patch.object(agent_workflow, "check_decision") as approval,
            patch.object(remote.subprocess, "run") as run,
        ):
            result = remote.build(self.scenario, "synthetic")
        self.assertEqual("planned", result["status"])
        self.assertIsNone(result["exitCode"])
        approval.assert_not_called()
        run.assert_not_called()

    def test_denied_approval_never_uploads_source(self) -> None:
        with (
            patch.object(agent_workflow, "check_decision", side_effect=ValueError("Not approved")),
            patch.object(remote.subprocess, "run") as run,
        ):
            with self.assertRaisesRegex(ValueError, "Not approved"):
                remote.build(self.scenario, "synthetic", True)
        run.assert_not_called()

    def test_reuse_only_review_never_plans_or_submits_another_build(self) -> None:
        for execute in (False, True):
            for field in ("reusedBuild", "continuedBuild"):
                for reuse in ({"runId": "retained-run"}, None):
                    review = {**self.review, "details": {**self.review["details"], field: reuse}}
                    with (
                        self.subTest(execute=execute, field=field, reuse=reuse),
                        patch.object(agent_workflow, "current_review", return_value=review),
                        patch.object(agent_workflow, "check_decision", return_value=review),
                        patch.object(agent_workflow, "folder", return_value=self.scenario),
                        patch.object(remote.shutil, "which", return_value="az"),
                        patch.object(remote.subprocess, "run") as run,
                    ):
                        with self.assertRaisesRegex(ValueError, "reuse-only"):
                            remote.build(self.scenario, "synthetic", execute)
                    run.assert_not_called()

    def test_execution_is_target_scoped_and_failure_never_returns_success(self) -> None:
        for code in (0, 7):
            with (
                self.subTest(exit_code=code),
                patch.object(agent_workflow, "check_decision", return_value=self.review),
                patch.object(agent_workflow, "folder", return_value=self.scenario),
                patch.object(remote.shutil, "which", return_value="az"),
                patch.object(remote.subprocess, "run", return_value=
                             remote.subprocess.CompletedProcess([], code)) as run,
            ):
                if code:
                    with self.assertRaisesRegex(ValueError, "do not roll out"):
                        remote.build(self.scenario, "synthetic", True)
                else:
                    result = remote.build(self.scenario, "synthetic", True)
                    self.assertEqual(("passed", 0), (result["status"], result["exitCode"]))
                    self.assertEqual(self.review["fingerprint"], result["reviewFingerprint"])
                command = run.call_args.args[0]
                self.assertEqual("synthetic-subscription", command[command.index("--subscription") + 1])
                self.assertEqual("synthetic-group", command[command.index("--resource-group") + 1])
                self.assertEqual("runtime", command[command.index("--target") + 1])

    def test_external_version_review_never_plans_or_submits_a_build_even_with_remote_scope(self) -> None:
        for execute in (False, True):
            for field in ("externalAgentVersionUpdate", "retainedImage"):
                review = {**self.review, "details": {**self.review["details"], field: None}}
                with (
                    self.subTest(execute=execute, field=field),
                    patch.object(agent_workflow, "current_review", return_value=review),
                    patch.object(agent_workflow, "check_decision", return_value=review),
                    patch.object(remote.subprocess, "run") as run,
                ):
                    with self.assertRaisesRegex(ValueError, "cannot plan or submit"):
                        remote.build(self.scenario, "synthetic", execute)
                run.assert_not_called()

    def test_changed_source_during_build_cannot_produce_a_passed_result(self) -> None:
        def mutate_source(*args, **kwargs):
            source.write_text("Changed while uploading", encoding="utf-8")
            return remote.subprocess.CompletedProcess([], 0)

        for name in ("Dockerfile", "client/fluent.js"):
            source = self.scenario / name
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text("Original source", encoding="utf-8")
            with (
                self.subTest(source=name),
                patch.object(agent_workflow, "check_decision", return_value=self.review),
                patch.object(agent_workflow, "folder", return_value=self.scenario),
                patch.object(remote.shutil, "which", return_value="az"),
                patch.object(remote.subprocess, "run", side_effect=mutate_source),
            ):
                with self.assertRaisesRegex(ValueError, "Source changed during"):
                    remote.build(self.scenario, "synthetic", True)

    def test_deferred_tests_are_not_treated_as_passed_or_an_unreviewed_build(self) -> None:
        path = self.scenario / "local-validation.json"
        path.write_text(json.dumps({
            "applicationTests": {"status": "deferred", "executionLocation": "acr", "reason": "Selected remote build"},
        }), encoding="utf-8")
        self.assertTrue(agent_workflow.deferred_remote_tests(self.scenario))
        with self.assertRaisesRegex(ValueError, "Review remoteBuild"):
            agent_workflow.remote_build_scope({})
        for key in ("sourceUpload", "testsBeforeRollout"):
            with self.subTest(field=key), self.assertRaisesRegex(ValueError, "source upload"):
                agent_workflow.remote_build_scope({
                    "remoteBuild": {**self.review["details"]["remoteBuild"], key: False},
                })

    def test_image_build_deferral_needs_upload_and_build_consent_not_mock_tests(self) -> None:
        path = self.scenario / "local-validation.json"
        path.write_text(json.dumps({
            "applicationBuild": {"status": "deferred", "executionLocation": "acr", "reason": "Cloud packaging"},
        }), encoding="utf-8")
        self.assertTrue(agent_workflow.deferred_remote_build(self.scenario))
        scope = {"registry": "syntheticregistry", "image": "example:reviewed", "cost": "Reviewed cost",
                 "sourceUpload": True, "buildBeforeRollout": True}
        self.assertEqual(scope, agent_workflow.remote_build_scope({"remoteBuild": scope}))
        with self.assertRaisesRegex(ValueError, "successful build"):
            agent_workflow.remote_build_scope({"remoteBuild": {**scope, "buildBeforeRollout": False}})
        path.write_text(json.dumps({
            "applicationBuild": {"status": "deferred", "reason": "No selected build host"},
        }), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "selected ACR build"):
            agent_workflow.deferred_remote_build(self.scenario)


if __name__ == "__main__":
    unittest.main()
