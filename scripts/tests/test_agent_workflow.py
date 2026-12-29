"""Exercise native-task contracts and decision guards without cloud or model calls."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import agent_workflow as workflow
import portal_status


class AgentWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.slug = "sample-input"
        self.scenario = self.root / "generated-scenarios" / self.slug
        self.scenario.mkdir(parents=True)
        self.write("input/demo-deploy-intake/01-requirements.md", "Imported synthetic scenario")
        self.write("input/demo-deploy-intake/data.json", '{"company": "Supplied identity"}')
        workflow.initialize(self.root, self.slug)

    def write(self, name: str, content: str = "fixture") -> None:
        path = self.scenario / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def result(self, stage: str) -> dict:
        artifacts = []
        for name in workflow.TASKS[stage].required:
            if name in {"src", "packages/hack", "packages/participant", "packages/coach", "packages/coach-guide"}:
                name += "/Sample.csproj" if name == "src" else "/README.md"
            self.write(name)
            if name == "local-validation.json":
                self.write(name, "{}")
            artifacts.append(name)
        return {
            "status": "completed", "summary": "Unit fixture validated", "artifacts": artifacts,
            "checks": [{"name": "fixture-check", "command": "unit-test fixture check", "exitCode": 0}],
            "limitations": ["Unit fixture, not actual .NET/Azure/native-agent validation."],
        }

    def complete(self, stage: str) -> None:
        workflow.start(self.root, self.slug, stage)
        result = self.result(stage)
        if stage == "diagrams":
            self.write("diagram-source/render.py", "# Shared diagram source")
            result["artifacts"].append("diagram-source/render.py")
        workflow.finish(self.root, self.slug, stage, result)

    def local(self, remote_tests: bool = False) -> None:
        for stage in ("requirements", "architecture", "diagrams", "bicep", "application", "local-validation"):
            if stage == "local-validation" and remote_tests:
                workflow.start(self.root, self.slug, stage)
                result = self.result(stage)
                self.write("local-validation.json", json.dumps({
                    "applicationTests": {
                        "status": "deferred", "executionLocation": "acr", "reason": "Selected remote tests",
                    },
                }))
                workflow.finish(self.root, self.slug, stage, result)
            else:
                self.complete(stage)

    def deployment_review(self, retry: dict | None = None, remote_build: dict | None = None) -> dict:
        self.write("deployment-review.md", "Reviewed scope and limitations")
        return workflow.create_review(self.root, self.slug, "deployment", {
            "title": "Deploy sample", "summary": "Review exact target",
            "details": {
                "account": "fixture", "tenantId": "fixture-tenant", "subscriptionId": "fixture-subscription",
                "resourceGroup": "rg-sample-input", "region": "westus3",
                "resources": [{"type": "fixture", "sku": "fixture"}], "cost": "Estimate: fixture only",
                "operations": ["Read readiness; deploy reviewed scope via azd"], "limitations": ["Unit fixture"],
                **({"retry": retry} if retry is not None else {}),
                **({"remoteBuild": remote_build} if remote_build is not None else {}),
            }, "artifacts": ["deployment-review.md"],
        })

    def test_remote_upload_source_changes_invalidate_only_its_review(self) -> None:
        self.write(".dockerignore", "**\n!src/**\n")
        self.local(remote_tests=True)
        with self.assertRaisesRegex(ValueError, "Review remoteBuild"):
            self.deployment_review()
        scope = {"registry": "syntheticregistry", "image": "example:test", "cost": "Reviewed cost",
                 "sourceUpload": True, "testsBeforeRollout": True}
        review = self.deployment_review(remote_build=scope)
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve scoped upload/build.")
        self.write(".dockerignore", "**\n!src/**\n!other/**\n")
        with self.assertRaisesRegex(ValueError, "remote build definition changed"):
            workflow.check_decision(self.root, self.slug, "deployment")

    def test_frontend_build_definition_changes_require_matching_review(self) -> None:
        self.write("package-lock.json", '{"version": 1}')
        self.local(remote_tests=True)
        scope = {"registry": "syntheticregistry", "image": "example:test", "cost": "Reviewed cost",
                 "sourceUpload": True, "testsBeforeRollout": True}
        review = self.deployment_review(remote_build=scope)
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve scoped upload/build.")
        self.write("package-lock.json", '{"version": 2}')
        with self.assertRaisesRegex(ValueError, "remote build definition changed"):
            workflow.check_decision(self.root, self.slug, "deployment")

    def test_application_task_accepts_its_frontend_sources_and_build_files(self) -> None:
        for stage in ("requirements", "architecture", "diagrams"):
            self.complete(stage)
        workflow.start(self.root, self.slug, "application")
        result = self.result("application")
        for name in ("package.json", "package-lock.json", "client/fluent.js", "scripts/build-client.mjs"):
            self.write(name)
            result["artifacts"].append(name)
        self.assertEqual("completed", workflow.finish(self.root, self.slug, "application", result)["status"])

    def test_remote_deployment_cannot_complete_without_current_build_test_evidence(self) -> None:
        self.local(remote_tests=True)
        scope = {"registry": "syntheticregistry", "image": "example:test", "cost": "Reviewed cost",
                 "sourceUpload": True, "testsBeforeRollout": True}
        review = self.deployment_review(remote_build=scope)
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve scoped upload/build.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        self.write("deployment-result.json", "{}")
        with self.assertRaisesRegex(ValueError, "successful reviewed remote build/test"):
            workflow.finish(self.root, self.slug, "deployment", result)
        self.write("deployment-result.json", json.dumps({"remoteBuild": {
            "status": "passed", "exitCode": 0, "registry": scope["registry"], "image": scope["image"],
            "reviewFingerprint": review["fingerprint"],
            "sourceFingerprint": workflow.digest(workflow.hashes(self.scenario, workflow.REMOTE_BUILD_INPUTS)),
        }}))
        value = workflow.finish(self.root, self.slug, "deployment", result)
        self.assertEqual("completed", value["status"])

    def test_selected_remote_build_still_requires_evidence_after_local_tests(self) -> None:
        self.local()
        scope = {"registry": "syntheticregistry", "image": "example:test", "cost": "Reviewed cost",
                 "sourceUpload": True, "testsBeforeRollout": True}
        review = self.deployment_review(remote_build=scope)
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve scoped upload/build.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        self.write("deployment-result.json", "{}")
        with self.assertRaisesRegex(ValueError, "successful reviewed remote build/test"):
            workflow.finish(self.root, self.slug, "deployment", result)

    def test_observation_is_read_only_and_uninitialized_state_not_inferred(self) -> None:
        path = portal_status.scenario_state(self.root, self.slug) / workflow.FILE
        path.unlink()
        overview = workflow.overview(self.root, self.slug)
        self.assertFalse(overview["initialized"])
        self.assertFalse(path.exists())

    def test_contract_consumes_immutable_input_and_first_specialists_in_order(self) -> None:
        for stage in ("requirements", "architecture", "diagrams"):
            contract = workflow.start(self.root, self.slug, stage)
            self.assertEqual(workflow.TASKS[stage].agent, contract["agent"])
            self.assertEqual(str(self.scenario / "input"), contract["intakePath"])
            self.assertNotIn("input", contract["writablePaths"])
            rules = " ".join(contract["stopRules"])
            self.assertIn("until phase acceptance passes", rules)
            self.assertIn("never duplicate an in-flight deployment", rules)
            self.assertIn("current review/approval guards", rules)
            workflow.finish(self.root, self.slug, stage, self.result(stage))
        restored = workflow.overview(self.root, self.slug)
        ready = [task["id"] for task in restored["tasks"] if task["ready"]]
        self.assertEqual(["bicep", "application"], ready)
        self.assertEqual('{"company": "Supplied identity"}',
                         (self.scenario / "input/demo-deploy-intake/data.json").read_text())

    def test_only_disjoint_bicep_and_app_tasks_can_run_in_parallel(self) -> None:
        for stage in ("requirements", "architecture", "diagrams"):
            self.complete(stage)
        workflow.start(self.root, self.slug, "bicep")
        workflow.start(self.root, self.slug, "application")
        with self.assertRaisesRegex(ValueError, "already dispatched"):
            workflow.start(self.root, self.slug, "bicep")
        with self.assertRaisesRegex(ValueError, "prerequisites"):
            workflow.start(self.root, self.slug, "local-validation")
        workflow.finish(self.root, self.slug, "application", self.result("application"))
        workflow.finish(self.root, self.slug, "bicep", self.result("bicep"))
        workflow.start(self.root, self.slug, "local-validation")

    def test_diagrams_wait_for_completed_architecture_and_have_separate_outputs(self) -> None:
        self.complete("requirements")
        architecture = workflow.start(self.root, self.slug, "architecture")
        with self.assertRaisesRegex(ValueError, "prerequisites"):
            workflow.start(self.root, self.slug, "diagrams")
        workflow.finish(self.root, self.slug, "architecture", self.result("architecture"))
        diagrams = workflow.start(self.root, self.slug, "diagrams")
        self.assertFalse(set(architecture["writablePaths"]) & set(diagrams["writablePaths"]))
        self.assertIn("02-architecture-assessment.md", diagrams["inputs"]["architecture"])

    def test_completion_rejects_missing_artifacts_empty_checks_and_command_failure(self) -> None:
        workflow.start(self.root, self.slug, "requirements")
        result = self.result("requirements")
        for invalid in (
            {**result, "artifacts": []}, {**result, "checks": []},
            {**result, "checks": [{"name": "build", "command": "build", "exitCode": 1}]},
            {**result, "checks": [{"name": "build", "command": "build", "exitCode": True}]},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                workflow.finish(self.root, self.slug, "requirements", invalid)
        self.assertEqual("running", workflow.read_state(self.root, self.slug)["tasks"]["requirements"]["status"])
        self.write("01-requirements.md", "Repaired fixture after the failed check")
        accepted = workflow.finish(self.root, self.slug, "requirements", result)
        self.assertEqual("completed", accepted["status"])

    def test_ownership_traversal_and_environment_paths_rejected(self) -> None:
        workflow.start(self.root, self.slug, "requirements")
        result = self.result("requirements")
        self.write("azure.yaml")
        for name in ("../other.txt", "C:/outside.txt", ".env", "input/demo-deploy-intake/data.json", "azure.yaml"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                workflow.finish(self.root, self.slug, "requirements", {**result, "artifacts": [name]})

    def test_unreported_out_of_scope_edits_are_not_accepted(self) -> None:
        self.write("src/Existing.csproj")
        workflow.start(self.root, self.slug, "requirements")
        result = self.result("requirements")
        self.write("src/Existing.csproj", "Unauthorized edit")
        with self.assertRaisesRegex(ValueError, "outside the task's ownership"):
            workflow.finish(self.root, self.slug, "requirements", result)

    def test_reported_artifact_directories_expand_to_downloadable_files(self) -> None:
        for stage in ("requirements", "architecture", "diagrams"):
            self.complete(stage)
        workflow.start(self.root, self.slug, "application")
        result = self.result("application")
        value = workflow.finish(self.root, self.slug, "application", {**result, "artifacts": ["src"]})
        self.assertEqual(["src/Sample.csproj"], value["artifacts"])

    def test_input_changes_reject_inflight_result_and_mark_completion_stale(self) -> None:
        self.complete("requirements")
        workflow.start(self.root, self.slug, "architecture")
        self.write("input/demo-deploy-intake/data.json", '{"changed": true}')
        with self.assertRaisesRegex(ValueError, "inputs changed"):
            workflow.finish(self.root, self.slug, "architecture", self.result("architecture"))
        self.assertEqual("stale", workflow.overview(self.root, self.slug)["tasks"][0]["status"])
        with self.assertRaisesRegex(ValueError, "prerequisites"):
            workflow.start(self.root, self.slug, "diagrams")

    def test_artifact_change_reopens_only_affected_descendants(self) -> None:
        self.local()
        self.write("src/Sample.csproj", "changed")
        statuses = {task["id"]: task["status"] for task in workflow.overview(self.root, self.slug)["tasks"]}
        self.assertEqual("completed", statuses["bicep"])
        self.assertEqual("stale", statuses["local-validation"])
        workflow.reopen(self.root, self.slug, "application", "Repair application")
        state = workflow.read_state(self.root, self.slug)
        self.assertEqual("completed", state["tasks"]["bicep"]["status"])
        self.assertEqual("pending", state["tasks"]["local-validation"]["status"])

    def test_blocked_results_require_explicit_next_action_and_can_resume(self) -> None:
        workflow.start(self.root, self.slug, "requirements")
        result = {"status": "blocked", "summary": "A required input is missing"}
        with self.assertRaisesRegex(ValueError, "Next action"):
            workflow.finish(self.root, self.slug, "requirements", result)
        workflow.finish(self.root, self.slug, "requirements", {
            **result, "nextAction": "Conductor resolves the missing input",
        })
        workflow.start(self.root, self.slug, "requirements")

    def test_reopen_refuses_to_change_running_dependent_inputs(self) -> None:
        self.complete("requirements")
        workflow.start(self.root, self.slug, "architecture")
        with self.assertRaisesRegex(ValueError, "running dependent"):
            workflow.reopen(self.root, self.slug, "requirements", "New requirements")

    def test_deployment_gate_survives_restart_but_changed_implementation_invalidates_it(self) -> None:
        self.local()
        with self.assertRaisesRegex(ValueError, "No deployment review"):
            workflow.start(self.root, self.slug, "deployment")
        review = self.deployment_review()
        with self.assertRaisesRegex(ValueError, "Explicit user approval"):
            workflow.start(self.root, self.slug, "deployment")
        with self.assertRaisesRegex(ValueError, "exact reviewed fingerprint"):
            workflow.decision(self.root, self.slug, "deployment", "stale", "Approve this target")
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve this target")
        self.assertEqual("approved", workflow.check_decision(self.root, self.slug, "deployment")["status"])
        self.write("infra/main.bicep", "changed scope")
        with self.assertRaisesRegex(ValueError, "review changed"):
            workflow.check_decision(self.root, self.slug, "deployment")

    def test_scope_changes_report_stale_review_without_mutating_it(self) -> None:
        self.local()
        self.deployment_review()
        path = portal_status.scenario_state(self.root, self.slug) / workflow.FILE
        before = path.read_bytes()
        self.write("deployment-review.md", "Changed review content")
        review = workflow.overview(self.root, self.slug)["reviews"][0]
        self.assertEqual("stale", review["status"])
        self.assertIn("artifacts changed", review["error"])
        self.assertEqual(before, path.read_bytes())

    def test_in_scope_app_repair_retains_deployment_authority_but_must_revalidate(self) -> None:
        self.local()
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Deploy reviewed scope.")
        self.write("src/Sample.csproj", "In-scope application repair")
        self.assertEqual("approved", workflow.check_decision(self.root, self.slug, "deployment")["status"])
        with self.assertRaisesRegex(ValueError, "prerequisites"):
            workflow.start(self.root, self.slug, "deployment")
        workflow.reopen(self.root, self.slug, "application", "Repair in-scope app")
        self.complete("application")
        self.complete("local-validation")
        contract = workflow.start(self.root, self.slug, "deployment")
        self.assertEqual(review["fingerprint"], contract["reviewedAuthority"]["fingerprint"])

    def test_incomplete_deployment_scope_cannot_request_approval(self) -> None:
        self.local()
        self.write("deployment-review.md")
        with self.assertRaisesRegex(ValueError, "account"):
            workflow.create_review(self.root, self.slug, "deployment", {
                "title": "Deploy", "summary": "Scope missing", "details": {"resources": []},
                "artifacts": ["deployment-review.md"],
            })

    def test_failed_deployment_retry_requires_repair_review_and_fresh_decision(self) -> None:
        self.local()
        first = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", first["fingerprint"], "Deploy reviewed scope.")
        workflow.start(self.root, self.slug, "deployment")
        workflow.finish(self.root, self.slug, "deployment", {
            "status": "failed", "summary": "Image publication failed.",
            "checks": [{"name": "deployment", "command": "azd up --no-prompt", "exitCode": 1}],
            "nextAction": "Application owner repairs image wiring and revalidates.",
        })
        with self.assertRaisesRegex(ValueError, "describe failure, repair and validation"):
            self.deployment_review()
        retry = {"failure": "Image publication failed.", "repair": "Image wiring corrected.",
                 "validation": "Focused app and local validation passed."}
        self.write("src/Sample.csproj", "Repaired image wiring")
        with self.assertRaisesRegex(ValueError, "local-validation"):
            self.deployment_review(retry)
        workflow.reopen(self.root, self.slug, "application", "Repair image wiring")
        self.complete("application")
        self.complete("local-validation")
        review = self.deployment_review(retry)
        self.assertNotEqual(first["fingerprint"], review["fingerprint"])
        self.assertEqual("waiting_for_user", review["status"])
        self.assertEqual(review["fingerprint"], self.deployment_review(retry)["fingerprint"])
        with self.assertRaisesRegex(ValueError, "Explicit user approval"):
            workflow.start(self.root, self.slug, "deployment")
        with self.assertRaisesRegex(ValueError, "exact reviewed fingerprint"):
            workflow.decision(self.root, self.slug, "deployment", first["fingerprint"], "Old decision")
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve repaired deployment.")
        workflow.start(self.root, self.slug, "deployment")
        workflow.finish(self.root, self.slug, "deployment", {
            "status": "failed", "summary": "Transient publication failure.",
            "nextAction": "Deployment agent verifies operation state before next review.",
        })
        next_review = self.deployment_review(retry)
        self.assertEqual("waiting_for_user", next_review["status"])
        self.assertNotEqual(review["fingerprint"], next_review["fingerprint"])

    def test_running_deployment_review_cannot_be_replaced(self) -> None:
        self.local()
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Deploy reviewed scope.")
        workflow.start(self.root, self.slug, "deployment")
        self.assertEqual("approved", self.deployment_review()["status"])
        with self.assertRaisesRegex(ValueError, "running deployment"):
            self.deployment_review({"failure": "Observed failure", "repair": "Proposal",
                                    "validation": "Local checks passed"})
        self.assertEqual(review["fingerprint"],
                         workflow.check_decision(self.root, self.slug, "deployment")["fingerprint"])

    def test_composition_requires_existing_suitability_guard_not_task_status(self) -> None:
        self.local()
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve target")
        self.complete("deployment")
        workflow.start(self.root, self.slug, "live-validation")
        with patch.object(workflow.hack_workflow, "validate_reference"):
            workflow.finish(self.root, self.slug, "live-validation", self.result("live-validation"))
        with patch.object(workflow.hack_workflow, "check_approval", side_effect=ValueError("Unapproved")):
            with self.assertRaisesRegex(ValueError, "Unapproved"):
                workflow.start(self.root, self.slug, "hack-content")

    def test_suitability_decision_records_exact_snapshot_response_only(self) -> None:
        self.local()
        deploy = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", deploy["fingerprint"], "Approve target")
        self.complete("deployment")
        workflow.start(self.root, self.slug, "live-validation")
        with patch.object(workflow.hack_workflow, "validate_reference"):
            workflow.finish(self.root, self.slug, "live-validation", self.result("live-validation"))
        with (
            patch.object(workflow.hack_workflow, "current_review", return_value={"referenceFingerprint": "fixture"}),
            patch.object(workflow.hack_workflow, "record_decision") as record,
        ):
            review = workflow.create_review(self.root, self.slug, "suitability", {
                "title": "Functional scenario", "summary": "Observed fixture outcome",
                "details": {"checks": "fixture"}, "artifacts": ["scenario-validation.json"],
            })
            record.assert_not_called()
            workflow.decision(self.root, self.slug, "suitability", review["fingerprint"], "The scenario works.")
            record.assert_called_once_with(self.scenario, "The scenario works.", "approved")

    def test_corrupt_workflow_is_error_not_empty_success(self) -> None:
        path = portal_status.scenario_state(self.root, self.slug) / workflow.FILE
        path.write_text(json.dumps({"schemaVersion": 1, "projectSlug": self.slug, "tasks": {}, "reviews": {}}))
        with self.assertRaisesRegex(ValueError, "incomplete"):
            workflow.overview(self.root, self.slug)

    def test_full_contract_cycle_stops_at_three_decisions_and_keeps_publication_out_of_reference(self) -> None:
        self.local()
        deployment = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", deployment["fingerprint"], "Deploy reviewed scope.")
        self.complete("deployment")
        workflow.start(self.root, self.slug, "live-validation")
        with patch.object(workflow.hack_workflow, "validate_reference"):
            workflow.finish(self.root, self.slug, "live-validation", self.result("live-validation"))
        package = {"packageFingerprint": "fixture-package", "referenceFingerprint": "fixture-reference"}

        def approved(scenario: Path) -> dict:
            review = workflow.read_state(self.root, self.slug)["reviews"].get("suitability")
            if not review or review["status"] != "approved":
                raise ValueError("Explicit scenario approval missing")
            return {"referenceFingerprint": "fixture-reference"}

        with (
            patch.object(workflow.hack_workflow, "current_review",
                         return_value={"referenceFingerprint": "fixture-reference"}),
            patch.object(workflow.hack_workflow, "check_approval", side_effect=approved),
            patch.object(workflow.hack_workflow, "record_decision"),
            patch.object(workflow.hack_workflow, "current_packages", return_value=package),
        ):
            with self.assertRaisesRegex(ValueError, "approval missing"):
                workflow.start(self.root, self.slug, "hack-content")
            suitability = workflow.create_review(self.root, self.slug, "suitability", {
                "title": "Scenario review", "summary": "Unit fixture results",
                "details": {"limitations": ["Unit fixture"]}, "artifacts": ["scenario-validation.json"],
            })
            workflow.decision(self.root, self.slug, "suitability", suitability["fingerprint"], "Scenario works.")
            for stage in ("hack-content", "hack-starter", "hack-coach", "hack-validation"):
                self.complete(stage)
            with self.assertRaisesRegex(ValueError, "No publication review"):
                workflow.start(self.root, self.slug, "publication")
            publication = workflow.create_review(self.root, self.slug, "publication", {
                "title": "Publish validated package", "summary": "Unit fixture destination",
                "details": {"owner": "example", "repository": "sample", "branch": "main", "visibility": "public",
                            "destination": "new", "scope": ["packages/Skillable Repository"],
                            "replacements": [], "limitations": ["Unit fixture"]},
                "artifacts": ["packages/validation/local-checks.json"],
            })
            workflow.decision(self.root, self.slug, "publication", publication["fingerprint"], "Push reviewed package.")
            before = workflow.hashes(self.scenario, [item.name for item in self.scenario.iterdir()])
            workflow.start(self.root, self.slug, "publication")
            result = {
                "status": "completed", "summary": "Unit fixture publication", "artifacts": [],
                "checks": [{"name": "verify-destination", "command": "unit fixture check", "exitCode": 0}],
                "publication": {"status": "published", "url": "https://github.com/example/sample", "branch": "main"},
            }
            with self.assertRaisesRegex(ValueError, "reviewed repository"):
                workflow.finish(self.root, self.slug, "publication", {
                    **result, "publication": {**result["publication"], "branch": "different"},
                })
            workflow.finish(self.root, self.slug, "publication", result)
            plan = workflow.overview(self.root, self.slug)
            self.assertTrue(all(task["status"] == "completed" for task in plan["tasks"]))
            self.assertEqual(["deployment", "suitability", "publication"],
                             [review["kind"] for review in plan["reviews"]])
            self.assertEqual(before, workflow.hashes(self.scenario, [item.name for item in self.scenario.iterdir()]))

    def test_evolving_deployment_summary_does_not_invalidate_immutable_receipt(self) -> None:
        self.local()
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Deploy reviewed scope.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        self.write("06-deployment-summary.md", "Initial deployment summary")
        result["artifacts"].append("06-deployment-summary.md")
        workflow.finish(self.root, self.slug, "deployment", result)
        self.write("06-deployment-summary.md", "Conductor integrated live validation results")
        workflow.start(self.root, self.slug, "live-validation")
        result = self.result("live-validation")
        with patch.object(workflow.hack_workflow, "validate_reference"):
            workflow.finish(self.root, self.slug, "live-validation", result)
        self.assertTrue(workflow.is_current(self.scenario, "deployment", workflow.read_state(self.root, self.slug)))


if __name__ == "__main__":
    unittest.main()
