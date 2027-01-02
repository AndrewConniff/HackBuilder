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
            if name == "requirements-record.json":
                self.write(name, json.dumps({"schemaVersion": 1, "entries": [{
                    "id": "R1", "kind": "requirement", "source": "user", "statement": "Use the imported scenario.",
                    "evidence": {"file": "input/demo-deploy-intake/01-requirements.md",
                                 "quote": "Imported synthetic scenario"}}]}))
            if name == "lifecycle.json":
                self.write(name, json.dumps({"schemaVersion": 1, "steps": [
                    {"id": "provision", "owner": "az-07-deployment", "needs": [], "produces": ["app"]}]}))
            if name == "scenario-validation.json":
                self.write(name, '{"deferredChecks": []}')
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

    def deployment_review(self, retry: dict | None = None, remote_build: dict | None = None,
                          continued_build: dict | None = None, external: dict | None = None) -> dict:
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
                **({"continuedBuild": continued_build} if continued_build is not None else {}),
                **(external or {}),
            }, "artifacts": ["deployment-review.md"],
        })

    def pending_log(self) -> dict:
        return {
            "name": "consoleLogs", "kind": "platform-logs", "status": "pending",
            "resource": "scenario-environment",
            "evidence": "Maintenance fixture: successful configured resource; no live observation.",
            "expectedWait": "Up to 90 minutes", "retryAfterUtc": "2026-12-30T18:00:00Z",
            "manualValidation": "Query ContainerAppConsoleLogs for a fresh app marker.",
            "owner": "az-08-validation",
            "source": "https://learn.microsoft.com/azure/container-apps/migrate-logs-azure-monitor",
        }

    def test_pending_observation_does_not_block_completed_deployment_or_next_stage(self) -> None:
        self.local()
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve scoped deployment.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        result["deferredChecks"] = [self.pending_log()]
        completed = workflow.finish(self.root, self.slug, "deployment", result)
        self.assertEqual("completed", completed["status"])
        self.assertEqual("pending", completed["deferredChecks"][0]["status"])
        self.assertIn("90 minutes", completed["userMessages"][0])
        self.assertIn("Manual validation:", completed["userMessages"][0])
        self.assertIn("has not passed", completed["userMessages"][0])
        plan = workflow.overview(self.root, self.slug)
        self.assertTrue(next(item for item in plan["tasks"] if item["id"] == "live-validation")["ready"])
        self.assertEqual(completed["userMessages"], plan["userMessages"])

    def test_failed_acceptance_returns_to_its_owner_with_the_repair_context(self) -> None:
        self.complete("requirements")
        workflow.start(self.root, self.slug, "architecture")
        result = self.result("architecture")
        result["checks"][0]["exitCode"] = 1
        returned = workflow.accept(self.root, self.slug, "architecture", result)
        self.assertEqual("failed", returned["status"])
        self.assertEqual("az-03-architecture", returned["routedTo"])
        self.assertIn("successful command checks", returned["repair"]["reason"])
        self.assertIn("repairs this automatically", returned["blocker"]["userAction"])
        self.assertEqual("architecture", workflow.overview(self.root, self.slug)["repairs"][0]["stage"])
        contract = workflow.start(self.root, self.slug, "architecture")
        self.assertEqual(1, contract["repairContext"]["attempt"])
        returned = workflow.accept(self.root, self.slug, "architecture", result)
        self.assertEqual((2, True), (returned["repair"]["attempt"], returned["repair"]["unchanged"]))
        workflow.start(self.root, self.slug, "architecture")
        result["checks"][0]["exitCode"] = 0
        completed = workflow.accept(self.root, self.slug, "architecture", result)
        self.assertEqual("completed", completed["status"])
        self.assertNotIn("repair", completed)

    def test_invented_restrictions_and_first_run_cycles_are_rejected(self) -> None:
        workflow.start(self.root, self.slug, "requirements")
        result = self.result("requirements")
        record = {"schemaVersion": 1, "entries": [
            {"id": "R1", "kind": "requirement", "source": "derived",
             "statement": "Expose no public endpoint for the store application."},
        ]}
        self.write("requirements-record.json", json.dumps(record))
        with self.assertRaisesRegex(workflow.AcceptanceError, "do not invent limits"):
            workflow.finish(self.root, self.slug, "requirements", result)
        record["entries"][0].update(source="user", evidence={
            "file": "input/demo-deploy-intake/01-requirements.md", "quote": "no public endpoints"})
        self.write("requirements-record.json", json.dumps(record))
        with self.assertRaisesRegex(workflow.AcceptanceError, "quote is not in"):
            workflow.finish(self.root, self.slug, "requirements", result)
        record["entries"][0] = {"id": "R1", "kind": "default", "source": "builder-default",
                                "statement": "Use the shared public viewer with sign-in."}
        self.write("requirements-record.json", json.dumps(record))
        workflow.finish(self.root, self.slug, "requirements", result)
        for stage in ("architecture", "bicep", "application"):
            self.complete(stage)
        workflow.start(self.root, self.slug, "local-validation")
        result = self.result("local-validation")
        self.write("lifecycle.json", json.dumps({"schemaVersion": 1, "steps": [
            {"id": "deploy-app", "owner": "az-07-deployment", "needs": ["agent-name"], "produces": ["app-url"]},
            {"id": "create-agent", "owner": "az-07-deployment", "needs": ["app-url"], "produces": ["agent-name"]},
        ]}))
        with self.assertRaisesRegex(workflow.AcceptanceError, "First-run dependency cycle"):
            workflow.finish(self.root, self.slug, "local-validation", result)

    def test_missing_mandatory_checks_invalidate_readiness_and_blockers_name_the_action(self) -> None:
        self.local()
        readiness = workflow.overview(self.root, self.slug)["readiness"]
        self.assertTrue(readiness["deployment"]["ready"])
        self.assertFalse(readiness["completion"]["ready"])
        self.assertIn("live-validation", readiness["completion"]["missing"])
        (self.scenario / "lifecycle.json").unlink()
        readiness = workflow.overview(self.root, self.slug)["readiness"]
        self.assertFalse(readiness["deployment"]["ready"])
        self.assertIn("Lifecycle order", readiness["deployment"]["missing"])
        workflow.reopen(self.root, self.slug, "architecture", "Region evidence is unavailable")
        workflow.start(self.root, self.slug, "architecture")
        workflow.finish(self.root, self.slug, "architecture", {
            "status": "blocked", "summary": "Regional quota is zero", "nextAction": "Request quota",
            "blocker": {"evidence": "az quota show returned 0", "owner": "subscription owner",
                        "userAction": "Request 10K TPM quota in westus3."},
        })
        blockers = workflow.overview(self.root, self.slug)["readiness"]["blockers"]
        self.assertIn({"check": "architecture", "evidence": "az quota show returned 0",
                       "owner": "subscription owner", "userAction": "Request 10K TPM quota in westus3."}, blockers)

    def test_one_deployment_decision_states_the_routine_work_it_covers(self) -> None:
        self.local()
        details = self.deployment_review()["details"]
        self.assertTrue(any("Retry" in item for item in details["coveredRoutineOperations"]))
        self.assertIn("publication", details["notCovered"])

    def test_brief_only_intake_routes_pack_authoring_to_builder_without_replacing_imports(self) -> None:
        supplied = self.scenario / "input/demo-deploy-intake/data.json"
        supplied.unlink()
        contract = workflow.start(self.root, self.slug, "requirements")
        rule = next(rule for rule in contract["stopRules"] if "'Supplied data pack'" in rule)
        self.assertIn("FBC Builder supplies it", rule)
        self.assertIn("Requirements specifies the pack; application", rule)
        self.assertIn("not a user-upload blocker", rule)
        self.assertFalse(supplied.exists())
        self.assertEqual("Imported synthetic scenario",
                         (self.scenario / "input/demo-deploy-intake/01-requirements.md").read_text())
        workflow.finish(self.root, self.slug, "requirements", self.result("requirements"))
        self.complete("architecture")
        application = workflow.start(self.root, self.slug, "application")
        self.assertIn(rule, application["stopRules"])
        self.assertIn("data", application["writablePaths"])
        self.assertNotIn("input", application["writablePaths"])

    def test_pending_observation_cannot_hide_failed_deployment_or_omit_manual_action(self) -> None:
        self.local()
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve scoped deployment.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        result["deferredChecks"] = [self.pending_log()]
        result["checks"][0]["exitCode"] = 1
        with self.assertRaisesRegex(ValueError, "successful command checks"):
            workflow.finish(self.root, self.slug, "deployment", result)
        result["checks"][0]["exitCode"] = 0
        del result["deferredChecks"][0]["manualValidation"]
        with self.assertRaisesRegex(ValueError, "manualValidation"):
            workflow.finish(self.root, self.slug, "deployment", result)

    def test_pending_observations_require_valid_status_kind_time_and_guidance(self) -> None:
        self.local()
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve scoped deployment.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        for field, value in (("status", "passed"), ("kind", []), ("kind", "unclassified"),
                             ("retryAfterUtc", "2026-12-30T18:00:00"), ("source", "not-a-source")):
            with self.subTest(field=field, value=value):
                result["deferredChecks"] = [{**self.pending_log(), field: value}]
                with self.assertRaises(ValueError):
                    workflow.finish(self.root, self.slug, "deployment", result)

    def test_live_observation_warnings_must_match_the_runtime_index(self) -> None:
        self.local()
        for name in workflow.hack_workflow.REQUIRED_FILES:
            if not (self.scenario / name).exists():
                self.write(name)
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve scoped deployment.")
        self.complete("deployment")
        workflow.start(self.root, self.slug, "live-validation")
        result = self.result("live-validation")
        self.write("scenario-validation.json", json.dumps({
            "status": "passed", "checkedAtUtc": "2026-12-30T17:00:00Z",
            "applicationUrl": "https://example.invalid",
            "checks": dict.fromkeys(workflow.hack_workflow.REQUIRED_CHECKS, True),
            "deferredChecks": [self.pending_log()],
        }))
        with self.assertRaisesRegex(ValueError, "must match scenario-validation.json"):
            workflow.finish(self.root, self.slug, "live-validation", result)
        result["deferredChecks"] = [self.pending_log()]
        completed = workflow.finish(self.root, self.slug, "live-validation", result)
        self.assertIn("90 minutes", completed["userMessages"][0])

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

    def test_remote_deployment_cannot_complete_without_current_build_evidence(self) -> None:
        self.local(remote_tests=True)
        scope = {"registry": "syntheticregistry", "image": "example:test", "cost": "Reviewed cost",
                 "sourceUpload": True, "testsBeforeRollout": True}
        review = self.deployment_review(remote_build=scope)
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve scoped upload/build.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        self.write("deployment-result.json", "{}")
        with self.assertRaisesRegex(ValueError, "successful reviewed remote build"):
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
        with self.assertRaisesRegex(ValueError, "successful reviewed remote build"):
            workflow.finish(self.root, self.slug, "deployment", result)

    def test_continuation_completion_requires_current_authority_and_strict_verification(self) -> None:
        self.local()
        scope = {"registry": "syntheticregistry", "image": "example:test", "cost": "Reviewed cost",
                 "sourceUpload": True, "buildBeforeRollout": True}
        review = self.deployment_review(remote_build=scope, continued_build={"buildResult": "original.json"})
        with patch.object(workflow, "verify_continued_build") as verify:
            with self.assertRaisesRegex(ValueError, "approval"):
                workflow.start(self.root, self.slug, "deployment")
            verify.assert_not_called()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve no-build update.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        evidence = {"remoteBuild": {"sourceFingerprint": "original"}, "support": {}, "image": {}}
        self.write("deployment-result.json", json.dumps(evidence))
        with patch.object(workflow, "verify_continued_build", side_effect=ValueError("Original proof changed")):
            with self.assertRaisesRegex(ValueError, "Original proof changed"):
                workflow.finish(self.root, self.slug, "deployment", result)
        with patch.object(workflow, "verify_continued_build") as verify:
            value = workflow.finish(self.root, self.slug, "deployment", result)
            self.assertEqual("completed", value["status"])
            verify.assert_called_once_with(self.scenario, workflow.check_decision(self.root, self.slug, "deployment"),
                                           evidence)

    def test_continuation_verifier_uses_owned_controls_and_restores_imports_on_rejection(self) -> None:
        self.write("scripts/infrastructure/phase_controls.py", 'MARKER = "owned"\n')
        self.write("scripts/infrastructure/phase_primitives.py", "")
        self.write("scripts/infrastructure/phase_steps.py", '''
import phase_controls
def shared_build_scope(build, support, reviewed, workflow, source, definition, **kwargs):
    assert phase_controls.MARKER == "owned"
    if build["sourceFingerprint"] != "original":
        raise ValueError("Original build changed")
    assert source == workflow.hashes(kwargs["build_path"].parent, workflow.REMOTE_BUILD_INPUTS)
def image_build_review(image, support, reviewed, workflow, source, definition):
    if image["currentSourceFingerprint"] != workflow.digest(source):
        raise ValueError("Current source changed")
''')
        self.write("src/app.cs", "unchanged uploaded input")
        review = {"details": {"continuedBuild": {"buildResult": "original.json"}}}
        evidence = {"remoteBuild": {"sourceFingerprint": "original"}, "support": {},
                    "image": {"currentSourceFingerprint": workflow.digest(
                        workflow.hashes(self.scenario, workflow.REMOTE_BUILD_INPUTS))}}
        stale = object()
        with patch.dict(sys.modules, {"phase_controls": stale, "phase_steps": stale, "phase_primitives": stale}):
            previous_path = sys.path[:]
            workflow.verify_continued_build(self.scenario, review, evidence)
            for changed in (
                {**evidence, "remoteBuild": {"sourceFingerprint": "relabeled"}},
                {**evidence, "image": {"currentSourceFingerprint": "stale"}},
                {**evidence, "support": None},
            ):
                with self.subTest(evidence=changed), self.assertRaises(ValueError):
                    workflow.verify_continued_build(self.scenario, review, changed)
                self.assertEqual(previous_path, sys.path)
                self.assertIs(stale, sys.modules["phase_steps"])
                self.assertIs(stale, sys.modules["phase_controls"])

    def test_continuation_cannot_skip_verification_by_omitting_remote_scope(self) -> None:
        self.local()
        review = self.deployment_review(continued_build={"buildResult": "original.json"})
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve no-build update.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        self.write("deployment-result.json", json.dumps({"remoteBuild": {}, "support": {}, "image": {}}))
        with patch.object(workflow, "verify_continued_build", side_effect=ValueError("Missing remote scope")) as verify:
            with self.assertRaisesRegex(ValueError, "Missing remote scope"):
                workflow.finish(self.root, self.slug, "deployment", result)
            verify.assert_called_once()

    def test_observation_is_read_only_and_uninitialized_state_not_inferred(self) -> None:
        path = portal_status.scenario_state(self.root, self.slug) / workflow.FILE
        path.unlink()
        overview = workflow.overview(self.root, self.slug)
        self.assertFalse(overview["initialized"])
        self.assertFalse(path.exists())

    def external_scope(self) -> dict:
        self.write("src/agents/definition.json", '{"definition": {"instructions": "qualitative"}}')
        self.write("scripts/application/version.json", '{"definition": {"instructions": "qualitative"}}')
        self.write("scripts/infrastructure/phase_controls.py", 'MARKER = "owned"\n')
        self.write("scripts/infrastructure/phase_primitives.py", "")
        self.write("scripts/infrastructure/phase_steps.py", '''
import phase_controls
def verify_external_agent_update(scenario, reviewed, evidence, workflow):
    assert phase_controls.MARKER == "owned"
    if reviewed["details"]["retainedImage"]["originSourceFingerprint"] != "original":
        raise ValueError("Original image proof changed")
    if evidence is not None and evidence.get("externalBinding") != {"definitionSha256": "corrected"}:
        raise ValueError("External binding changed")
''')
        values = workflow.hashes(self.scenario, ["src/agents/definition.json", "scripts/application/version.json"])
        return {
            "externalAgentVersionUpdate": {
                "maxBuilds": 0, "maxSourceUploads": 0, "maxVersionCreates": 1,
                "definitionSource": "src/agents/definition.json",
                "definitionSourceSha256": values["src/agents/definition.json"],
                "bodyFile": "scripts/application/version.json",
                "bodySha256": values["scripts/application/version.json"],
            },
            "retainedImage": {"originSourceFingerprint": "original"},
        }

    def test_external_version_review_rechecks_body_and_requires_new_bound_completion(self) -> None:
        self.local()
        external = self.external_scope()
        self.write("local-validation.json", json.dumps({
            "applicationBuild": {"status": "deferred", "executionLocation": "acr", "reason": "Historical build"},
        }))
        workflow.reopen(self.root, self.slug, "local-validation", "Refresh fixture Creation")
        workflow.start(self.root, self.slug, "local-validation")
        workflow.finish(self.root, self.slug, "local-validation", {
            "status": "completed", "summary": "Fixture Creation",
            "artifacts": ["local-validation.json", "lifecycle.json"],
            "assessments": [{"name": "Creation", "status": "passed", "summary": "Fixture only"}],
        })
        review = self.deployment_review(external=external)
        with self.assertRaisesRegex(ValueError, "approval"):
            workflow.start(self.root, self.slug, "deployment")
        body = self.scenario / "scripts/application/version.json"
        original = body.read_bytes()
        body.write_text('{"definition": {"instructions": "unreviewed"}}')
        with self.assertRaisesRegex(ValueError, "bodyFile changed"):
            workflow.current_review(self.root, self.slug, "deployment")
        body.write_bytes(original)
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Approve version only.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        evidence = {
            "status": "completed", "reviewFingerprint": "historical",
            "remoteBuild": {"sourceFingerprint": "original"},
            "externalBinding": {"definitionSha256": "incorrect"},
        }
        self.write("deployment-result.json", json.dumps(evidence))
        with self.assertRaisesRegex(ValueError, "new current-reviewed"):
            workflow.finish(self.root, self.slug, "deployment", result)
        evidence["reviewFingerprint"] = review["fingerprint"]
        self.write("deployment-result.json", json.dumps(evidence))
        with self.assertRaisesRegex(ValueError, "External binding changed"):
            workflow.finish(self.root, self.slug, "deployment", result)
        evidence["externalBinding"] = {"definitionSha256": "corrected"}
        self.write("deployment-result.json", json.dumps(evidence))
        self.assertEqual("completed", workflow.finish(self.root, self.slug, "deployment", result)["status"])

    def test_external_scope_rejects_build_modes_and_restores_owned_imports_on_failure(self) -> None:
        external = self.external_scope()
        for mode in ("remoteBuild", "reusedBuild", "continuedBuild"):
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, "no build/reuse mode"):
                workflow.verify_external_agent_update(self.scenario, {"details": {**external, mode: None}})
        for key, value in (("maxBuilds", 1), ("maxSourceUploads", False), ("maxVersionCreates", 2)):
            details = {**external, "externalAgentVersionUpdate": {
                **external["externalAgentVersionUpdate"], key: value,
            }}
            with self.subTest(bound=key), self.assertRaisesRegex(ValueError, key):
                workflow.verify_external_agent_update(self.scenario, {"details": details})
        with self.assertRaisesRegex(ValueError, "requires retained-image proof"):
            workflow.verify_external_agent_update(self.scenario, {"details": {"retainedImage": {}}})
        stale = object()
        previous_path = sys.path[:]
        with patch.dict(sys.modules, {"phase_controls": stale, "phase_steps": stale, "phase_primitives": stale}):
            details = {**external, "retainedImage": {"originSourceFingerprint": "relabeled"}}
            with self.assertRaisesRegex(ValueError, "Original image proof changed"):
                workflow.verify_external_agent_update(self.scenario, {"details": details})
            self.assertEqual(previous_path, sys.path)
            self.assertIs(stale, sys.modules["phase_steps"])
            self.assertIs(stale, sys.modules["phase_controls"])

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

    def test_creation_review_needs_no_diagram_render_or_mock_tests(self) -> None:
        for stage in ("requirements", "architecture", "bicep", "application"):
            self.complete(stage)
        contract = workflow.start(self.root, self.slug, "local-validation")
        self.assertEqual("conductor", contract["executionOwner"])
        self.assertFalse(contract["checksRequired"])
        result = self.result("local-validation")
        result["checks"] = []
        result["assessments"] = [{
            "name": "creation-contract", "status": "passed",
            "summary": "Inspected compiled policy result, architecture and producer-consumer wiring.",
        }]
        workflow.finish(self.root, self.slug, "local-validation", result)
        self.assertEqual("pending", workflow.read_state(self.root, self.slug)["tasks"]["diagrams"]["status"])
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Deploy reviewed scope.")
        workflow.start(self.root, self.slug, "deployment")
        workflow.finish(self.root, self.slug, "deployment", self.result("deployment"))
        with self.assertRaisesRegex(ValueError, "diagrams"):
            workflow.start(self.root, self.slug, "live-validation")
        self.complete("diagrams")
        self.assertEqual(review["fingerprint"],
                         workflow.check_decision(self.root, self.slug, "deployment")["fingerprint"])

    def test_assessments_cannot_replace_deployment_commands(self) -> None:
        self.local()
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Deploy reviewed scope.")
        workflow.start(self.root, self.slug, "deployment")
        result = self.result("deployment")
        result["checks"] = []
        result["assessments"] = [{"name": "deployment", "status": "passed", "summary": "Not executed."}]
        with self.assertRaisesRegex(ValueError, "executed command checks"):
            workflow.finish(self.root, self.slug, "deployment", result)

    def test_completion_rejects_missing_artifacts_empty_checks_and_command_failure(self) -> None:
        workflow.start(self.root, self.slug, "requirements")
        result = self.result("requirements")
        for invalid in (
            {**result, "artifacts": []}, {**result, "checks": []},
            {**result, "checks": [{"name": "build", "command": "build", "exitCode": 1}]},
            {**result, "checks": [{"name": "build", "command": "build", "exitCode": True}]},
            {**result, "checks": [], "assessments": [{"name": "scope", "status": "failed", "summary": "Unresolved"}]},
            {**result, "checks": [], "assessments": [{"name": "scope", "status": "passed", "summary": ""}]},
            {**result, "checks": [{"name": "build", "command": "build", "exitCode": 1}],
             "assessments": [{"name": "scope", "status": "passed", "summary": "Reviewed source"}]},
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

    def test_returned_failure_retains_current_consent_but_changed_review_requires_decision(self) -> None:
        self.local()
        first = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", first["fingerprint"], "Deploy reviewed scope.")
        workflow.start(self.root, self.slug, "deployment")
        workflow.finish(self.root, self.slug, "deployment", {
            "status": "failed", "summary": "Image publication failed.",
            "checks": [{"name": "deployment", "command": "azd up --no-prompt", "exitCode": 1}],
            "nextAction": "Application owner repairs image wiring and revalidates.",
        })
        self.assertEqual(first["fingerprint"], self.deployment_review()["fingerprint"])
        self.assertEqual("approved", workflow.check_decision(self.root, self.slug, "deployment")["status"])
        retry = {"failure": "Image publication failed.", "repair": "Image wiring corrected.",
                 "validation": "Focused app and local validation passed."}
        self.write("src/Sample.csproj", "Repaired image wiring")
        with self.assertRaisesRegex(ValueError, "local-validation"):
            self.deployment_review(retry)
        workflow.reopen(self.root, self.slug, "application", "Repair image wiring")
        self.complete("application")
        self.complete("local-validation")
        self.assertEqual(first["fingerprint"], self.deployment_review()["fingerprint"])
        contract = workflow.start(self.root, self.slug, "deployment")
        self.assertEqual(first["fingerprint"], contract["reviewedAuthority"]["fingerprint"])
        workflow.finish(self.root, self.slug, "deployment", {
            "status": "failed", "summary": "Transient publication failure.",
            "nextAction": "Deployment owner inspects settled state.",
        })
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
        self.assertEqual("approved", next_review["status"])
        self.assertEqual(review["fingerprint"], next_review["fingerprint"])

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

    def test_final_inventory_updates_preserve_content_and_bind_package_completion(self) -> None:
        self.local()
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Deploy fixture scope.")
        self.complete("deployment")
        with patch.object(workflow.hack_workflow, "validate_reference"):
            self.complete("live-validation")
        with (
            patch.object(workflow.hack_workflow, "check_approval", return_value={"fixture": True}),
            patch.object(workflow.hack_workflow, "current_packages", return_value={"fixture": True}),
        ):
            workflow.start(self.root, self.slug, "hack-content")
            result = self.result("hack-content")
            self.write("nextsteps.MD", "Created inputs; later destinations planned")
            result["artifacts"].append("nextsteps.MD")
            workflow.finish(self.root, self.slug, "hack-content", result)
            self.complete("hack-starter")
            self.complete("hack-coach")
            contract = workflow.start(self.root, self.slug, "hack-validation")
            self.assertIn("nextsteps.MD", contract["writablePaths"])
            result = self.result("hack-validation")
            self.write("nextsteps.MD", "Actual destination files packaged")
            workflow.finish(self.root, self.slug, "hack-validation", result)

        state = workflow.read_state(self.root, self.slug)
        for stage in ("hack-content", "hack-starter", "hack-coach", "hack-validation"):
            self.assertTrue(workflow.is_current(self.scenario, stage, state), stage)
        self.write("nextsteps.MD", "Inventory changed after package acceptance")
        self.assertTrue(workflow.is_current(self.scenario, "hack-content", state))
        self.assertFalse(workflow.is_current(self.scenario, "hack-validation", state))
        self.write("packages/hack/README.md", "Changed challenge content")
        self.assertFalse(workflow.is_current(self.scenario, "hack-content", state))
        self.assertFalse(workflow.is_current(self.scenario, "hack-starter", state))

    def test_starter_and_coach_run_together_and_validation_needs_both(self) -> None:
        self.local()
        review = self.deployment_review()
        workflow.decision(self.root, self.slug, "deployment", review["fingerprint"], "Deploy fixture scope.")
        self.complete("deployment")
        with patch.object(workflow.hack_workflow, "validate_reference"):
            self.complete("live-validation")
        with (
            patch.object(workflow.hack_workflow, "check_approval", return_value={"fixture": True}),
            patch.object(workflow.hack_workflow, "current_packages", return_value={"fixture": True}),
        ):
            self.complete("hack-content")
            workflow.start(self.root, self.slug, "hack-starter")
            workflow.start(self.root, self.slug, "hack-coach")
            with self.assertRaisesRegex(ValueError, "requires current completed prerequisites"):
                workflow.start(self.root, self.slug, "hack-validation")
            starter, coach = self.result("hack-starter"), self.result("hack-coach")
            workflow.finish(self.root, self.slug, "hack-starter", starter)
            with self.assertRaisesRegex(ValueError, "requires current completed prerequisites"):
                workflow.start(self.root, self.slug, "hack-validation")
            workflow.finish(self.root, self.slug, "hack-coach", coach)
            workflow.start(self.root, self.slug, "hack-validation")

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
