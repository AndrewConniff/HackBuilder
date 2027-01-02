"""Regression checks for scenario approval and canonical customization routing."""

from __future__ import annotations

import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
SPEC = importlib.util.spec_from_file_location("hack_workflow", ROOT / "scripts" / "hack_workflow.py")
assert SPEC is not None and SPEC.loader is not None
workflow = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(workflow)


class ApprovalTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="fbc-workflow-test-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for name in workflow.REQUIRED_FILES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("reference artifact\n", encoding="utf-8")
        (self.root / "src").mkdir()
        (self.root / "src" / "Reference.csproj").write_text("<Project />", encoding="utf-8")
        self.evidence = {
            "status": "passed",
            "checkedAtUtc": "2026-10-22T12:00:00Z",
            "applicationUrl": "https://example.invalid",
            "checks": dict.fromkeys(workflow.REQUIRED_CHECKS, True),
        }
        self.write_evidence()

    def write_evidence(self) -> None:
        (self.root / "scenario-validation.json").write_text(json.dumps(self.evidence), encoding="utf-8")

    def test_only_noncritical_observations_can_remain_pending_at_suitability(self) -> None:
        pending = {
            "name": "consoleLogs", "kind": "platform-logs", "status": "pending",
            "resource": "fixture-environment", "evidence": "Fixture observation; not an actual deployment.",
            "expectedWait": "Up to 90 minutes", "retryAfterUtc": "2026-12-30T18:00:00Z",
            "manualValidation": "Query a fresh console marker.", "owner": "az-08-validation",
            "source": "https://learn.microsoft.com/azure/container-apps/migrate-logs-azure-monitor",
        }
        self.evidence["deferredChecks"] = [pending]
        self.write_evidence()
        workflow.validate_reference(self.root)
        self.evidence["checks"]["consoleLogs"] = True
        self.write_evidence()
        with self.assertRaisesRegex(ValueError, "must not also be reported"):
            workflow.validate_reference(self.root)
        del self.evidence["checks"]["consoleLogs"]
        for kind in ("rbac-propagation", "identity-replication", "service-readiness",
                     "grounding-indexing", "dns-propagation"):
            pending["kind"] = kind
            self.write_evidence()
            with self.subTest(kind=kind), self.assertRaisesRegex(ValueError, "dependent acceptance"):
                workflow.validate_reference(self.root)

    def approve(self) -> None:
        workflow.snapshot(self.root)
        workflow.record_decision(self.root, "Yes, this working scenario is usable for the hack.", "approved")

    def arm_reference(self) -> tuple[Path, Path]:
        (self.root / "azure.yaml").unlink()
        (self.root / "infra" / "main.bicep").unlink()
        template = self.root / "arm-draft" / "azuredeploy.json"
        template.parent.mkdir()
        template.write_text(json.dumps({
            "$schema": workflow.skillable_delivery.TEMPLATE_SCHEMA,
            "contentVersion": "1.0.0.0",
            "resources": [{
                "type": "Microsoft.Storage/storageAccounts/queueServices/queues",
                "apiVersion": "2023-05-01",
                "name": "fixture/default/events",
            }],
        }), encoding="utf-8")
        descriptor = self.root / workflow.ARM_REFERENCE_FILE
        descriptor.write_text(json.dumps({
            "schemaVersion": 1, "kind": "arm-template", "template": "arm-draft/azuredeploy.json",
        }), encoding="utf-8")
        return descriptor, template

    def test_arm_reference_requires_separate_approval_and_invalidates_changes(self) -> None:
        descriptor, template = self.arm_reference()
        workflow.snapshot(self.root)
        with self.assertRaisesRegex(ValueError, "Explicit user approval"):
            workflow.check_approval(self.root)
        workflow.record_decision(self.root, "Approved for authoring.", "approved")
        workflow.check_approval(self.root)
        original = template.read_text(encoding="utf-8")
        template.write_text(original + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Reference changed"):
            workflow.check_approval(self.root)
        template.write_text(original, encoding="utf-8")
        descriptor.write_text(descriptor.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Reference changed"):
            workflow.check_approval(self.root)

    def test_arm_reference_rejects_bad_templates_and_preserves_evidence_gate(self) -> None:
        _, template = self.arm_reference()
        content = json.loads(template.read_text(encoding="utf-8"))
        for resources, expected in (
            ([], "at least one resource"),
            ([{"type": "Microsoft.Example/forbidden"}], "not allowed"),
            ([{"type": "Microsoft.Resources/deployments", "properties": {
                "templateLink": {"uri": "https://example.invalid/template.json"},
            }}], "templateLink"),
        ):
            with self.subTest(resources=resources):
                content["resources"] = resources
                template.write_text(json.dumps(content), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, expected):
                    workflow.snapshot(self.root)
        content["resources"] = [{
            "type": "Microsoft.Storage/storageAccounts/queueServices/queues", "name": "fixture/default/events",
        }]
        template.write_text(json.dumps(content), encoding="utf-8")
        self.evidence["checks"]["agentInvocation"] = False
        self.write_evidence()
        with self.assertRaisesRegex(ValueError, "Every supplied live acceptance"):
            workflow.snapshot(self.root)

    def test_arm_descriptor_fails_closed_even_when_azd_files_exist(self) -> None:
        descriptor, _ = self.arm_reference()
        (self.root / "azure.yaml").write_text("name: example", encoding="utf-8")
        (self.root / "infra" / "main.bicep").write_text("param name string", encoding="utf-8")
        for name in ("../outside.json", "packages/template.json", ".private/template.json",
                     "arm-draft\\azuredeploy.json", "C:/outside.json", "arm-draft/missing.json"):
            with self.subTest(name=name):
                descriptor.write_text(json.dumps({
                    "schemaVersion": 1, "kind": "arm-template", "template": name,
                }), encoding="utf-8")
                with self.assertRaises(ValueError):
                    workflow.snapshot(self.root)
        descriptor.write_text("{", encoding="utf-8")
        with self.assertRaises(ValueError):
            workflow.snapshot(self.root)
        descriptor.write_text(json.dumps({
            "schemaVersion": True, "kind": "arm-template", "template": "arm-draft/azuredeploy.json",
        }), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unsupported format"):
            workflow.snapshot(self.root)

    def test_arm_reference_historical_attestation_still_requires_approval(self) -> None:
        self.arm_reference()
        self.historical_attestation()
        self.assertEqual(workflow.HISTORICAL_ATTESTATION, workflow.snapshot(self.root)["evidenceType"])
        with self.assertRaisesRegex(ValueError, "Explicit user approval"):
            workflow.check_approval(self.root)

    def test_reference_without_descriptor_still_requires_azd_artifacts(self) -> None:
        (self.root / "azure.yaml").unlink()
        with self.assertRaisesRegex(ValueError, "azure.yaml"):
            workflow.snapshot(self.root)

    def test_legacy_packages_do_not_authorize_authoring(self) -> None:
        (self.root / "packages").mkdir()
        with self.assertRaises(OSError):
            workflow.check_approval(self.root)

    def test_snapshot_is_not_approval(self) -> None:
        workflow.snapshot(self.root)
        with self.assertRaisesRegex(ValueError, "Explicit user approval"):
            workflow.check_approval(self.root)

    def test_explicit_approval_is_persisted(self) -> None:
        self.approve()
        state = workflow.check_approval(self.root)
        self.assertEqual("hack-authoring", state["phase"])
        self.assertEqual("approved", state["approval"]["decision"])
        self.assertTrue(state["approval"]["recordedAtUtc"])

    def historical_attestation(self) -> None:
        (self.root / "scenario-validation.json").unlink()
        workflow.attest_history(
            self.root,
            "The full scenario worked as expected; deployment was successful and resources were deleted.",
            "One-off hosted lab subscription is no longer accessible; URL and test logs unavailable.",
        )

    def test_historical_attestation_requires_separate_approval_and_preserves_unknowns(self) -> None:
        self.historical_attestation()
        evidence = workflow.read_object(self.root / "scenario-validation.json")
        self.assertEqual("user-attested", evidence["status"])
        self.assertEqual({}, evidence["checks"])
        self.assertIsNone(evidence["applicationUrl"])
        self.assertIsNone(evidence["checkedAtUtc"])
        state = workflow.snapshot(self.root)
        self.assertEqual(workflow.HISTORICAL_ATTESTATION, state["evidenceType"])
        with self.assertRaisesRegex(ValueError, "Explicit user approval"):
            workflow.check_approval(self.root)
        workflow.record_decision(self.root, "I approve the tested reference for this hack.", "approved")
        workflow.check_approval(self.root)
        (self.root / "infra" / "main.bicep").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Reference changed"):
            workflow.check_approval(self.root)

    def test_historical_attestation_cannot_overwrite_runtime_evidence_or_invent_checks(self) -> None:
        with self.assertRaisesRegex(ValueError, "already exists"):
            workflow.attest_history(self.root, "Worked", "Unavailable")
        self.historical_attestation()
        self.evidence = workflow.read_object(self.root / "scenario-validation.json")
        for field, value in (
            ("checks", {"deployment": True}),
            ("applicationUrl", "https://invented.invalid"),
            ("checkedAtUtc", "2026-10-22T20:00:00Z"),
            ("status", "passed"),
        ):
            with self.subTest(field=field):
                original = self.evidence[field]
                self.evidence[field] = value
                self.write_evidence()
                with self.assertRaisesRegex(ValueError, "explicit, complete"):
                    workflow.snapshot(self.root)
                self.evidence[field] = original

    def test_invalid_historical_attestation_is_not_a_success_fallback(self) -> None:
        self.historical_attestation()
        self.evidence = workflow.read_object(self.root / "scenario-validation.json")
        for field, value in (
            ("statement", ""), ("unavailableReason", ""), ("recordedAtUtc", "not-a-date"),
            ("successfulDeployment", False), ("fullScenarioWorked", None),
            ("source", "agent-assumption"), ("resourceState", "unknown"),
        ):
            with self.subTest(field=field):
                original = self.evidence["attestation"][field]
                self.evidence["attestation"][field] = value
                self.write_evidence()
                with self.assertRaises(ValueError):
                    workflow.snapshot(self.root)
                self.evidence["attestation"][field] = original

    def test_unknown_evidence_type_rejected(self) -> None:
        self.evidence["evidenceType"] = "assumed-success"
        self.write_evidence()
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            workflow.snapshot(self.root)

    def package_evidence(self) -> None:
        for name in ("coach", "participant", "hack", "coach-guide", "validation"):
            (self.root / "packages" / name).mkdir(parents=True)
            (self.root / "packages" / name / "README.md").write_text("package content", encoding="utf-8")
        for name in ("08-hack-package-contract.md", "nextsteps.MD", "09-hack-event-manifest.json"):
            (self.root / name).write_text("package metadata", encoding="utf-8")
        evidence = {"allCommandsPassed": True, "checks": [
            {"name": name, "exitCode": 0, "command": ["test"]}
            for name in workflow.PACKAGE_CHECKS
        ]}
        (self.root / "packages" / "validation" / "local-checks.json").write_text(
            json.dumps(evidence), encoding="utf-8",
        )
        from scripts.tests.test_skillable_delivery import delivery_content

        delivery_content(self.root / "packages")
        workflow.skillable_delivery.build_delivery(self.root / "packages")

    def test_package_receipt_requires_approval_and_detects_changed_packages(self) -> None:
        self.package_evidence()
        workflow.snapshot(self.root)
        with self.assertRaisesRegex(ValueError, "Explicit user approval"):
            workflow.record_packages(self.root)
        workflow.record_decision(self.root, "Approved for hack authoring", "approved")
        workflow.record_packages(self.root)
        self.assertEqual("packages_validated", workflow.current_packages(self.root)["status"])
        workflow.check_approval(self.root)
        (self.root / "packages" / "hack" / "README.md").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "stale"):
            workflow.current_packages(self.root)

    def test_package_receipt_requires_complete_current_skillable_delivery(self) -> None:
        self.package_evidence()
        self.approve()
        repository = self.root / "packages" / workflow.skillable_delivery.DELIVERY_FOLDER
        readme = repository / "README.md"
        original = readme.read_bytes()
        readme.unlink()
        with self.assertRaisesRegex(ValueError, "root README"):
            workflow.record_packages(self.root)
        readme.write_bytes(original)
        receipt = workflow.record_packages(self.root)
        self.assertEqual(repository.relative_to(self.root).as_posix(), receipt["skillableRepository"])
        readme.write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "stale"):
            workflow.current_packages(self.root)

    def test_package_receipt_writes_public_validation_record_bound_to_repository(self) -> None:
        self.package_evidence()
        self.approve()
        repository = self.root / "packages" / workflow.skillable_delivery.DELIVERY_FOLDER
        record_path = repository / workflow.skillable_delivery.VALIDATION_RECORD
        self.assertFalse(record_path.exists())
        workflow.record_packages(self.root)
        record = workflow.read_object(record_path)
        self.assertEqual("fbc-skillable-local-validation", record["kind"])
        self.assertEqual(["skillable-delivery"], record["verifiedAtRecording"])
        self.assertEqual(sorted(workflow.PACKAGE_CHECKS), record["reportedPassedChecks"])
        self.assertEqual(workflow.skillable_delivery.repository_fingerprint(repository), record["repositoryFingerprint"])
        self.assertEqual(workflow.resource_policy.policy_fingerprint(), record["resourcePolicyFingerprint"])
        self.assertNotIn("command", record_path.read_text(encoding="utf-8"))
        workflow.skillable_delivery.validate_delivery(self.root / "packages")
        workflow.current_packages(self.root)
        (repository / "README.md").write_text("changed", encoding="utf-8")
        self.assertNotEqual(
            workflow.skillable_delivery.repository_fingerprint(repository), record["repositoryFingerprint"]
        )
        with self.assertRaisesRegex(ValueError, "stale"):
            workflow.current_packages(self.root)

    def test_package_receipt_detects_changes_to_public_validation_record(self) -> None:
        self.package_evidence()
        self.approve()
        workflow.record_packages(self.root)
        repository = self.root / "packages" / workflow.skillable_delivery.DELIVERY_FOLDER
        record_path = repository / workflow.skillable_delivery.VALIDATION_RECORD
        record_path.write_text(record_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "stale"):
            workflow.current_packages(self.root)

    def test_package_receipt_rejects_repository_changes_during_validation(self) -> None:
        self.package_evidence()
        self.approve()
        repository = self.root / "packages" / workflow.skillable_delivery.DELIVERY_FOLDER
        validate = workflow.skillable_delivery.validate_delivery

        def change_during_validation(packages: Path) -> Path:
            result = validate(packages)
            (repository / "README.md").write_text("changed", encoding="utf-8")
            return result

        with patch.object(workflow.skillable_delivery, "validate_delivery", side_effect=change_during_validation):
            with self.assertRaisesRegex(ValueError, "changed during validation"):
                workflow.record_packages(self.root)
        self.assertFalse((repository / workflow.skillable_delivery.VALIDATION_RECORD).exists())

    def test_package_receipt_does_not_replace_unrecognized_validation_file(self) -> None:
        self.package_evidence()
        self.approve()
        repository = self.root / "packages" / workflow.skillable_delivery.DELIVERY_FOLDER
        record_path = repository / workflow.skillable_delivery.VALIDATION_RECORD
        record_path.write_text('{"owner": "user"}\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unrecognized validation record"):
            workflow.record_packages(self.root)
        self.assertEqual('{"owner": "user"}\n', record_path.read_text(encoding="utf-8"))

    def test_policy_edits_invalidate_package_receipts_without_rewriting_reference_approval(self) -> None:
        self.package_evidence()
        self.approve()
        workflow.record_packages(self.root)
        with patch.object(workflow.resource_policy, "policy_fingerprint", return_value="changed-policy"):
            with self.assertRaisesRegex(ValueError, "stale"):
                workflow.current_packages(self.root)
            self.assertEqual("approved", workflow.check_approval(self.root)["approval"]["decision"])

    def test_delivery_cli_requires_approval_then_builds_and_validates_the_repository(self) -> None:
        self.package_evidence()
        command = [sys.executable, "-B", str(ROOT / "scripts" / "skillable_delivery.py")]
        blocked = subprocess.run(
            [*command, "build", str(self.root)], capture_output=True, text=True, timeout=15, check=False,
        )
        self.assertEqual(1, blocked.returncode)
        self.assertIn("Skillable delivery blocked", blocked.stderr)
        self.approve()
        for action in ("build", "validate"):
            result = subprocess.run(
                [*command, action, str(self.root)], capture_output=True, text=True, timeout=15, check=False,
            )
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
            self.assertIn("Skillable Repository", result.stdout)
            self.assertIn("passed", result.stdout)

    def test_package_receipt_rejects_failed_or_missing_checks(self) -> None:
        self.package_evidence()
        self.approve()
        path = self.root / "packages" / "validation" / "local-checks.json"
        evidence = workflow.read_object(path)
        evidence["checks"][0]["exitCode"] = 1
        path.write_text(json.dumps(evidence), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "required commands"):
            workflow.record_packages(self.root)
        repository = self.root / "packages" / workflow.skillable_delivery.DELIVERY_FOLDER
        self.assertFalse((repository / workflow.skillable_delivery.VALIDATION_RECORD).exists())

    def test_empty_approval_is_rejected(self) -> None:
        workflow.snapshot(self.root)
        with self.assertRaisesRegex(ValueError, "explicit user response"):
            workflow.record_decision(self.root, " ", "approved")

    def test_story_code_and_fixture_changes_invalidate_approval(self) -> None:
        self.approve()
        for name in ("01-requirements.md", "infra/main.bicep", "src/Program.cs", "data/products.json"):
            with self.subTest(name=name):
                path = self.root / name
                original = path.read_bytes() if path.exists() else None
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("changed\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "Reference changed"):
                    workflow.check_approval(self.root)
                if original is None:
                    path.unlink()
                else:
                    path.write_bytes(original)

    def test_reference_change_between_review_and_answer_blocks_approval(self) -> None:
        workflow.snapshot(self.root)
        (self.root / "azure.yaml").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Reference changed"):
            workflow.record_decision(self.root, "Approved", "approved")

    def test_new_review_clears_old_approval(self) -> None:
        self.approve()
        workflow.snapshot(self.root)
        with self.assertRaisesRegex(ValueError, "Explicit user approval"):
            workflow.check_approval(self.root)

    def test_package_generation_and_progress_do_not_invalidate_reference(self) -> None:
        self.approve()
        for name in ("packages/coach/azure.yaml", "README.md", "nextsteps.MD", "09-hack-event-manifest.json"):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("post-approval output", encoding="utf-8")
        workflow.check_approval(self.root)

    def test_missing_live_chat_or_failing_check_blocks_review(self) -> None:
        for value in (False, None, "true", 1):
            with self.subTest(value=value):
                self.evidence["checks"]["applicationChat"] = value
                self.write_evidence()
                with self.assertRaises(ValueError):
                    workflow.snapshot(self.root)

    def test_additional_capability_must_pass(self) -> None:
        self.evidence["checks"]["grounding"] = False
        self.write_evidence()
        with self.assertRaises(ValueError):
            workflow.snapshot(self.root)

    def test_agentic_coordination_failure_blocks_review(self) -> None:
        self.evidence["checks"]["agenticWorkflow"] = False
        self.write_evidence()
        with self.assertRaises(ValueError):
            workflow.snapshot(self.root)
        self.evidence["checks"]["agenticWorkflow"] = True
        self.write_evidence()
        workflow.snapshot(self.root)

    def test_missing_artifacts_block_review(self) -> None:
        (self.root / "demoguide" / "demoguide.md").unlink()
        with self.assertRaisesRegex(ValueError, "Missing or empty"):
            workflow.snapshot(self.root)

    def test_failed_validation_blocks_review(self) -> None:
        self.evidence["status"] = "failed"
        self.write_evidence()
        with self.assertRaisesRegex(ValueError, "has not passed"):
            workflow.snapshot(self.root)

    def test_missing_acceptance_check_blocks_review(self) -> None:
        del self.evidence["checks"]["agentInvocation"]
        self.write_evidence()
        with self.assertRaisesRegex(ValueError, "missing required checks"):
            workflow.snapshot(self.root)

    def test_invalid_application_url_blocks_review(self) -> None:
        self.evidence["applicationUrl"] = "not-deployed"
        self.write_evidence()
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            workflow.snapshot(self.root)

    def test_rejected_approval_does_not_authorize_authoring(self) -> None:
        self.approve()
        workflow.record_decision(self.root, "No, revise the scenario before authoring.", "rejected")
        with self.assertRaisesRegex(ValueError, "Explicit user approval"):
            workflow.check_approval(self.root)

    def test_cli_failure_is_explicit_and_nonzero(self) -> None:
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "hack_workflow.py"), "check-approval", str(self.root)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(1, result.returncode)
        self.assertIn("Workflow blocked:", result.stderr)
        self.assertNotIn("passed", result.stdout)


class CustomizationTests(unittest.TestCase):
    def test_initial_specialist_configs(self) -> None:
        agents = ROOT / ".github" / "agents"
        for name, skill in (
            ("az-02-requirements", "az-scenario-requirements"),
            ("az-03-architecture", "az-scenario-architecture"),
            ("az-04-diagrams", "az-azure-diagrams"),
        ):
            with self.subTest(agent=name):
                path = agents / f"{name}.agent.md"
                text = path.read_text(encoding="utf-8")
                frontmatter = text.split("---", 2)[1]
                self.assertIn(f"name: {name}\n", frontmatter)
                self.assertIn("user-invocable: false", frontmatter)
                self.assertNotRegex(frontmatter, r"(?m)^(?:agents|hooks|model|handoffs):")
                tools = re.search(r"(?m)^tools: \[(.+)\]$", frontmatter)
                self.assertIsNotNone(tools)
                self.assertEqual({"read", "search", "edit", "execute", "web"},
                                 {value.strip() for value in tools[1].split(",")})
                self.assertIn(f"`{skill}`", text)
                self.assertIn("`nextAction` for blocked/failed work", text)
                self.assertIn("delegation-contract.md", text)
                self.assertTrue((ROOT / ".github" / "skills" / skill / "SKILL.md").is_file())

    def test_authorization_continuity_prepares_repairs_before_requesting_new_scope(self) -> None:
        skills = ROOT / ".github" / "skills"
        contract = (skills / "hack-builder-workflow" / "SKILL.md").read_text(encoding="utf-8")
        for requirement in (
            "### Authorization continuity and consolidated review",
            "Do not ask permission merely to prepare a repair or price an unapproved addition",
            "A later read-only grant does not revoke an earlier deployment grant",
            "Agent-written summaries, status reports and derived authorization files "
            "cannot create or revoke user consent",
            "Trace a claimed restriction to its actual user response",
            "check the actual earlier question and answer in the existing\n  conversation",
            "a later grant for what-if alone does not revoke the earlier readiness grant",
            "defer only",
            "affected cloud operations",
            "Azure readiness reads and Entra ownership reads are distinct",
            "Do not require a preliminary choice",
            "Present one consolidated new-scope review",
            "incremental and total estimated cost",
            "Request only missing authority or the material change",
            "Report missing or stale evidence as unverified, denied queries as permission failures",
            "Event rollout, publication and suitability remain separate",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, contract)
        for path in (
            ROOT / ".github" / "agents" / "az-01-conductor.agent.md",
            skills / "az-scenario-architecture" / "SKILL.md",
            skills / "az-azure-deploy" / "SKILL.md",
            skills / "az-azure-validate" / "SKILL.md",
        ):
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIn("#authorization-continuity-and-consolidated-review", path.read_text(encoding="utf-8"))

    def test_validation_failures_do_not_force_routine_approval_or_offer_gate_bypass(self) -> None:
        text = (ROOT / ".github" / "skills" / "az-azure-validate" / "SKILL.md").read_text(encoding="utf-8")
        for requirement in (
            "A failed required check still blocks its dependent operation",
            "Diagnose and repair generated code/configuration within existing authority",
            "Continue independent local preparation",
            "Never offer to skip a required security or acceptance check",
            "Do not install shared tools, change shared defaults or register providers "
            "without applicable authorization",
            "defer unauthorized discovery",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, text)
        self.assertNotIn("Skip the gate (accepting risk)", text)
        self.assertNotIn("**Ask the user**", text)

    def test_missing_tool_setup_preserves_scenario_and_consent_boundaries(self) -> None:
        contract = (ROOT / ".github" / "skills" / "hack-builder-workflow" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        for requirement in (
            "explicit choice of their approved manual setup or the Windows opt-in installer",
            "do not\ninstall shared tools yourself",
            "Continue independent scenario analysis and preparation",
            "stops active work using the shared tools",
            "never kill an unverified process or clear a writer lease",
            "restarts it afterward, even on an unmet check",
            "recheck affected dependencies in the new environment",
            "installer exit is not proof",
            "grant no Azure or scenario approval",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, contract)
        agent = (ROOT / ".github" / "agents" / "az-01-conductor.agent.md").read_text(encoding="utf-8")
        self.assertIn("#service-aware-prerequisites", agent)

    def test_pre_stop_guidance_preserves_stop_and_consent_boundaries(self) -> None:
        contract = (ROOT / ".github" / "skills" / "hack-builder-workflow" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        self.assertIn("at most one continuation check", contract)
        self.assertIn("Interrupted or ambiguous stops do not force continuation", contract)
        self.assertIn("honor an explicit stop", contract)
        self.assertIn("--next-action", contract)
        self.assertIn("--independent-work", contract)
        self.assertIn("do not supply authorization or proof of completion", contract)

    def test_scenario_prerequisites_distinguish_selected_and_global_python(self) -> None:
        contract = (ROOT / ".github" / "skills" / "hack-builder-workflow" / "SKILL.md").read_text(
            encoding="utf-8"
        )
        for requirement in (
            "same FBC Builder Python environment and child PATH as System",
            "A global interpreter's missing",
            "does not mean the selected environment is absent",
            "never infer readiness from package",
            "verify the resolved CLI",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, contract)
        agent = (ROOT / ".github" / "agents" / "az-01-conductor.agent.md").read_text(encoding="utf-8")
        self.assertIn("an inactive global interpreter is not evidence", agent)

    def test_private_management_access_stays_policy_scoped_across_phases(self) -> None:
        skills = ROOT / ".github" / "skills"
        contract = (skills / "hack-builder-workflow" / "SKILL.md").read_text(encoding="utf-8")
        for requirement in (
            "### Private-workload management access",
            "Do not add management VMs, Bastion, VPNs or other unlisted infrastructure",
            "report the sourced policy conflict before implementation",
            "never a learner/coach delivery workaround",
            "Network reachability does not grant data permissions",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, contract)
        for path in (
            skills / "az-scenario-architecture" / "SKILL.md",
            skills / "az-scenario-bicep" / "SKILL.md",
            skills / "az-azure-deploy" / "SKILL.md",
            ROOT / ".github" / "agents" / "az-01-conductor.agent.md",
            skills / "az-azure-artifacts" / "templates" / "02-architecture-assessment.template.md",
        ):
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertIn("#private-workload-management-access", path.read_text(encoding="utf-8"))

    def test_container_guidance_avoids_emulated_sdk_without_changing_runtime_target(self) -> None:
        skill = (ROOT / ".github" / "skills" / "az-webapp-development" / "SKILL.md").read_text(encoding="utf-8")
        instructions = (ROOT / ".github" / "instructions" / "az-dotnet-webapp.instructions.md").read_text(encoding="utf-8")
        self.assertIn("FROM --platform=$BUILDPLATFORM mcr.microsoft.com/dotnet/sdk:10.0 AS build", skill)
        self.assertIn("FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS runtime", skill)
        self.assertIn("never drop `--locked-mode`", skill)
        self.assertIn("not a missing Docker/SDK prerequisite", skill)
        self.assertIn("--platform=$BUILDPLATFORM", instructions)

    def test_private_data_does_not_require_local_network_recreation(self) -> None:
        skills = ROOT / ".github" / "skills"
        contract = (skills / "hack-builder-workflow" / "SKILL.md").read_text(encoding="utf-8")
        section = contract.split("### Private-workload management access\n", 1)[1].split("\n### ", 1)[0]
        for requirement in (
            "Private Blob containers and authenticated data access are not private-network isolation",
            "actual human administration and automation paths",
            "preserve separate user and workload identities",
            "actual execution host after authorized deployment",
            "Do not reproduce Azure networking, Blob/Key Vault infrastructure or cloud privacy checks locally",
            "Mark cloud checks deferred, not passed",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, section)
        self.assertNotIn("Default to a management VM", section)
        for relative in (
            "az-azure-validate/SKILL.md",
            "az-azure-diagrams/SKILL.md",
            "az-azure-artifacts/templates/04-implementation-plan.template.md",
            "az-azure-artifacts/templates/06-deployment-summary.template.md",
        ):
            with self.subTest(path=relative):
                self.assertIn(
                    "#private-workload-management-access",
                    (skills / relative).read_text(encoding="utf-8"),
                )

    def test_private_management_acceptance_separates_operator_backend_and_negative_paths(self) -> None:
        skill = ROOT / ".github" / "skills"
        text = (skill / "az-azure-validate/SKILL.md").read_text(encoding="utf-8")
        section = text.split("### Private management access acceptance\n", 1)[1].split("\n### ", 1)[0]
        for requirement in (
            "not an invented management VM/Bastion topology",
            "operator's documented browser/CLI path",
            "own Azure credentials, not the workload managed identity",
            "real backend agent calls succeed",
            "negative case, not a successful allowed-path test",
            "host, principal, endpoint/operation, timestamp, result",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, section)
        architecture = (skill / "az-azure-artifacts/templates/02-architecture-assessment.template.md").read_text(
            encoding="utf-8",
        )
        for requirement in (
            "Human browser administration", "Human CLI/SDK administration", "Deployment-user access matrix",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, architecture)

    def test_setup_and_learner_architectures_preserve_management_challenge_option(self) -> None:
        skills = ROOT / ".github" / "skills"
        contract = (skills / "hack-builder-workflow" / "SKILL.md").read_text(encoding="utf-8")
        section = contract.split("### Setup architecture versus hack architecture\n", 1)[1].split("\n### ", 1)[0]
        for requirement in (
            "does not authorize hack planning before scenario approval",
            "preprovided, learner-built or coach-only",
            "Do not copy the full setup architecture into the participant starter",
            "Retain an independent coach administration path",
            "Private administration access may be a learner challenge",
            "before the first private operation",
            "tested, isolated fallback",
            "Preprovide only indispensable bootstrap access and permissions",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, section)
        for relative in (
            ".github/agents/az-01-conductor.agent.md",
            ".github/skills/az-scenario-architecture/SKILL.md",
            ".github/skills/az-azure-artifacts/templates/02-architecture-assessment.template.md",
            ".github/skills/azure-foundry-hack-builder/SKILL.md",
            ".github/instructions/hack-authoring.instructions.md",
        ):
            with self.subTest(path=relative):
                self.assertIn(
                    "#setup-architecture-versus-hack-architecture",
                    (ROOT / relative).read_text(encoding="utf-8"),
                )

    def test_provisioning_inventory_confirms_audiences_and_supplies_unassigned_support_apps(self) -> None:
        skills = ROOT / ".github" / "skills"
        contract = (skills / "hack-builder-workflow" / "SKILL.md").read_text(encoding="utf-8")
        section = contract.split("### Learner and coach provisioning inventory\n", 1)[1].split("\n### ", 1)[0]
        for requirement in (
            "For every new scenario or adaptation",
            "before reference implementation",
            "existing deployment scope review",
            "not a challenge plan or permission to create packages before suitability approval",
            "preprovided, learner-built or coach-only",
            "Default to preproviding required support applications",
            "explicit learner task with usable instructions and time allocated",
            "no learner build task is specified, the builder must supply a working",
            "starter provides the Foundry account and learners",
            "Missing instructions for policy-mandated learner work block content readiness",
            "Inventory confirmation authorizes neither cloud operations nor event deployment",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, section)
        for relative in (
            "az-scenario-requirements/SKILL.md",
            "az-scenario-architecture/SKILL.md",
            "az-azure-artifacts/templates/01-requirements.template.md",
            "az-azure-artifacts/templates/02-architecture-assessment.template.md",
            "azure-foundry-hack-builder/SKILL.md",
            "azure-foundry-hack-builder/references/composition-procedure.md",
            "skillable-lod-authoring/SKILL.md",
            "skillable-lod-authoring/references/skillable-deployment-package.md",
            "az-azure-deploy/SKILL.md",
        ):
            with self.subTest(path=relative):
                self.assertIn(
                    "#learner-and-coach-provisioning-inventory",
                    (skills / relative).read_text(encoding="utf-8"),
                )
        for relative, obsolete in (
            ("hack-builder-workflow/SKILL.md", "No prebuilt Foundry"),
            ("azure-foundry-hack-builder/SKILL.md", "Omit every Foundry resource"),
            ("azure-foundry-hack-builder/references/composition-procedure.md", "No Foundry accounts"),
            ("skillable-lod-authoring/references/skillable-deployment-package.md", "No completed agent, Foundry account"),
        ):
            with self.subTest(obsolete=obsolete):
                self.assertNotIn(obsolete, (skills / relative).read_text(encoding="utf-8"))

    def test_identity_setup_guidance_is_wired_across_scenario_procedures(self) -> None:
        skill = ROOT / ".github" / "skills"
        contract = (skill / "hack-builder-workflow" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("### Scenario-owned application identity setup", contract)
        self.assertIn("default to new dedicated scenario-owned registrations", contract)
        self.assertIn("Read-only preparation", contract)
        self.assertIn("ask the same route question again", contract)
        self.assertIn("**Deployment outputs are not user inputs.**", contract)
        self.assertIn("Do not request them in a business decision", contract)
        self.assertIn("Avoid a circular preparation gate", contract)
        for path in (
            skill / "az-scenario-architecture" / "SKILL.md",
            skill / "az-scenario-bicep" / "SKILL.md",
            skill / "az-azure-deploy" / "SKILL.md",
            ROOT / ".github" / "agents" / "az-01-conductor.agent.md",
        ):
            with self.subTest(path=path.name, parent=path.parent.name):
                self.assertIn("#scenario-owned-application-identity-setup", path.read_text(encoding="utf-8"))

    def test_sample_accounts_and_deployer_rbac_contract_is_wired(self) -> None:
        contract = (ROOT / ".github/skills/hack-builder-workflow/SKILL.md").read_text(encoding="utf-8")
        for requirement in (
            "### Sample application accounts and Azure resource access",
            "Never use Entra ID authentication for a sample app if admin consent is required",
            ".private/participant-access.json",
            ".private/coach-access.json",
            "Public/GitHub-ready guides contain placeholders",
            "Azure resource-to-resource authentication always uses managed identities",
            "Subscription ownership alone does not",
            "runtime managed-identity acceptance",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, contract)
        for relative in (
            ".github/agents/az-01-conductor.agent.md",
            ".github/agents/az-09-hackcreator.agent.md",
            ".github/skills/az-scenario-architecture/SKILL.md",
            ".github/skills/az-scenario-bicep/SKILL.md",
            ".github/skills/az-azure-deploy/SKILL.md",
            ".github/skills/az-webapp-development/SKILL.md",
            ".github/instructions/az-dotnet-webapp.instructions.md",
            ".github/instructions/hack-authoring.instructions.md",
        ):
            path = ROOT / relative
            with self.subTest(path=relative):
                text = path.read_text(encoding="utf-8")
                self.assertIn("#sample-application-accounts-and-azure-resource-access", text)
                self.assertTrue(any(word in text for word in ("private", "deploying-admin", "deploying admin")))
        webapp = (ROOT / ".github/skills/az-webapp-development/SKILL.md").read_text(encoding="utf-8")
        dotnet = (ROOT / ".github/instructions/az-dotnet-webapp.instructions.md").read_text(encoding="utf-8")
        self.assertNotIn("Add authentication to the sample app (keep it simple for demos)", webapp)
        self.assertNotIn("Do not add authentication/authorization middleware", dotnet)

    def test_full_deployment_user_access_is_a_cross_phase_completion_gate(self) -> None:
        contract = (ROOT / ".github/skills/hack-builder-workflow/SKILL.md").read_text(encoding="utf-8")
        section = contract.split("### Deployment-user full scenario access\n", 1)[1].split("\n### ", 1)[0]
        for requirement in (
            "**Hard requirement:**",
            "administer every scenario Azure resource",
            "fully access and manage its data components",
            "deployment-user access matrix",
            "IoT Hub Data Reader",
            "IoT Hub Data Contributor",
            "not sufficient for full data administration",
            "IaC or installation automation",
            "Execute grants only within authorized scope",
            "deployment user's Microsoft Entra credentials",
            "safe create/update/delete probes",
            "denied, unverified or incomplete access blocks completion",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, section)
        for relative in (
            ".github/agents/az-01-conductor.agent.md",
            ".github/skills/az-scenario-architecture/SKILL.md",
            ".github/skills/az-scenario-bicep/SKILL.md",
            ".github/skills/az-azure-validate/SKILL.md",
        ):
            with self.subTest(path=relative):
                self.assertIn(
                    "#deployment-user-full-scenario-access",
                    (ROOT / relative).read_text(encoding="utf-8"),
                )

    def test_agentic_catalog_has_all_18_patterns_and_source_pages(self) -> None:
        guide = (
            ROOT / ".github" / "skills" / "az-scenario-requirements" / "references" / "agentic-patterns.md"
        ).read_text(encoding="utf-8")
        names = re.findall(r"(?m)^### (\d{2})\. (.+)$", guide)
        self.assertEqual([
            "Single-Agent Tool Loop", "Sequential / Pipeline", "Concurrent / Fan-Out-Fan-In",
            "Routing / Triage", "Handoff / Transfer of Control", "Moderated Group Chat",
            "Magentic Dynamic Collaboration", "Supervisor / Hierarchical Delegation", "Orchestrator-Workers",
            "Planner-Executor", "Deterministic Loop", "Evaluator-Optimizer / Reflection", "Mixture of Agents",
            "Event-Driven / Reactive Agents", "Blackboard / Shared Workspace", "Swarm / Peer-to-Peer",
            "Human-in-the-Loop (HITL)", "Adaptive Hybrid / Composite Orchestration",
        ], [name for _, name in names])
        self.assertEqual([f"{number:02}" for number in range(1, 19)], [number for number, _ in names])
        for number in range(18):
            self.assertIn(f"PDF pp. {5 + number * 3}-{7 + number * 3}.", guide)
        for unit in (
            "generic", "executives", "it", "operations", "communications", "executive-assistant",
            "legal", "hr", "business-manager", "finance", "sales", "marketing",
        ):
            self.assertIn(f"| `{unit}` |", guide)
        for boundary in (
            "not 18 native Foundry features", "not permission to add Copilot agents",
            "not a separate package plan before approval", "checks.agenticWorkflow",
            "not hidden chain-of-thought", "not automatically rewritten",
        ):
            self.assertIn(boundary, guide)

    def test_agentic_contract_is_wired_through_both_phases(self) -> None:
        paths = (
            ".github/agents/az-01-conductor.agent.md",
            ".github/instructions/az-foundry.instructions.md",
            ".github/skills/hack-builder-workflow/SKILL.md",
            ".github/skills/az-scenario-requirements/SKILL.md",
            ".github/skills/az-scenario-architecture/SKILL.md",
            ".github/skills/az-webapp-development/SKILL.md",
            ".github/skills/az-webapp-development/app-creation-SKILL.md",
            ".github/skills/az-azure-validate/SKILL.md",
            ".github/skills/az-scenario-demonstration/SKILL.md",
            ".github/skills/azure-foundry-hack-builder/SKILL.md",
            ".github/skills/azure-foundry-hack-builder/references/composition-procedure.md",
            ".github/skills/az-azure-artifacts/templates/01-requirements.template.md",
            ".github/skills/az-azure-artifacts/templates/02-architecture-assessment.template.md",
        )
        for relative in paths:
            path = ROOT / relative
            with self.subTest(path=relative):
                text = path.read_text(encoding="utf-8")
                links = re.findall(r"\]\(([^)]+agentic-patterns\.md)\)", text)
                self.assertTrue(links)
                for link in links:
                    self.assertTrue((path.parent / link).resolve().is_file(), link)
        companion = (ROOT / paths[6]).read_text(encoding="utf-8")
        self.assertNotIn("specialist-agent-3.agent.md", companion)
        self.assertIn("A bounded single-agent tool loop remains valid", companion)

    def test_agentic_templates_preserve_required_h2_order(self) -> None:
        templates = ROOT / ".github" / "skills" / "az-azure-artifacts" / "templates"
        for filename, headings, new_section in (
            ("01-requirements.template.md", [
                "Project Overview", "Functional Requirements", "Non-Functional Requirements (NFRs)",
                "Summary for Architecture Assessment",
            ], "Agentic business workflow"),
            ("02-architecture-assessment.template.md", [
                "Requirements Validation", "Resource SKU Recommendations", "Architecture Decision Summary",
                "Implementation Handoff",
            ], "Agentic runtime contract"),
        ):
            with self.subTest(template=filename):
                text = (templates / filename).read_text(encoding="utf-8")
                self.assertEqual(headings, re.findall(r"(?m)^## (.+)$", text))
                self.assertIn(f"### {new_section}", text)

    def test_canonical_agent_roster_and_skill_contracts(self) -> None:
        agents = ROOT / ".github" / "agents"
        specialists = {
            "az-02-requirements": ("az-scenario-requirements", "az-scenario-adapt"),
            "az-03-architecture": ("az-scenario-architecture",),
            "az-04-diagrams": ("az-azure-diagrams",),
            "az-05-bicep": ("az-scenario-bicep",),
            "az-06-application": ("az-webapp-development",),
            "az-07-deployment": ("az-azure-deploy",),
            "az-08-validation": ("az-azure-validate", "az-scenario-demonstration"),
        }
        self.assertEqual(
            {"az-01-conductor.agent.md", "az-09-hackcreator.agent.md", "az-10-source-check.agent.md",
             "m365-challenge-builder.agent.md",
             *(f"{name}.agent.md" for name in specialists)},
            {path.name for path in agents.glob("*.agent.md")},
        )
        for name, skills in specialists.items():
            with self.subTest(agent=name):
                text = (agents / f"{name}.agent.md").read_text(encoding="utf-8")
                self.assertIn(f"name: {name}\n", text)
                for skill in skills:
                    self.assertIn(f"`{skill}`", text)
                    self.assertTrue((ROOT / ".github" / "skills" / skill / "SKILL.md").is_file())
                self.assertIn("`nextAction` for blocked/failed work", text)
                self.assertIn("stop after this bounded task", text)
                for link in re.findall(r"\]\(([^)]+\.md)\)", text):
                    self.assertTrue((agents / link).resolve().is_file(), link)

    def test_m365_builder_is_independent_and_reuses_shared_authoring_rules(self) -> None:
        agent = (ROOT / ".github/agents/m365-challenge-builder.agent.md").read_text(encoding="utf-8")
        frontmatter = agent.split("---", 2)[1]
        self.assertIn("name: m365-challenge-builder\n", frontmatter)
        self.assertIn("copilot-agent-challenge-builder/SKILL.md", agent)
        self.assertIn("Do not deploy Azure resources", agent)
        self.assertIn("private coach repo", agent)
        self.assertNotRegex(frontmatter, r"(?m)^(?:agents|hooks|model|handoffs):")
        shared = "../hack-builder-workflow/references/challenge-authoring.md"
        for skill in ("azure-foundry-hack-builder", "skillable-lod-authoring", "copilot-agent-challenge-builder"):
            with self.subTest(skill=skill):
                text = (ROOT / ".github/skills" / skill / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(shared, text)

    def test_all_agents_share_phase_persistence_without_weakening_failure_boundaries(self) -> None:
        relative = ".github/skills/hack-builder-workflow/references/delegation-contract.md"
        contract = (ROOT / relative).read_text(encoding="utf-8")
        section = contract.split("## Phase persistence and repair\n", 1)[1].split("\n## Tracking", 1)[0]
        for requirement in (
            "until the owned phase passes all required acceptance criteria",
            "rerun the exact failing command",
            "never duplicate an in-flight deployment",
            "without editing that owner's files or delegating",
            "explicit user stop/pause",
            "existing guards require it",
            "never force-push or bypass branch protection",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement.lower(), section.lower())
        for path in (ROOT / ".github" / "agents").glob("*.agent.md"):
            with self.subTest(agent=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertIn("delegation-contract.md#phase-persistence-and-repair", text)
        deployment = (ROOT / ".github/skills/az-azure-deploy/SKILL.md").read_text(encoding="utf-8")
        self.assertIn("not the number of useful repairs", deployment)
        self.assertIn("phase-persistence-and-repair", deployment)
        table = deployment.split("## 6. Common Deployment Errors", 1)[1].split("### Detailed", 1)[0]
        self.assertNotIn("**Ask the user**", table)
        self.assertNotIn("az group create", table)

    def test_adaptive_scoping_is_shared_without_routine_import_approval(self) -> None:
        requirements = (ROOT / ".github" / "skills" / "az-scenario-requirements" / "SKILL.md").read_text(
            encoding="utf-8",
        )
        for phrase in ("## Adaptive prompt scoping", "not a predefined question bank", "at most 5 at once",
                       "Ask none if it is already clear", "Do not fabricate answers", "scoping.md",
                       "not an authentication/prerequisite audit", "existing chat",
                       "neither deployment authorization nor working-scenario suitability approval"):
            self.assertIn(phrase, requirements)
        for relative in (
            ".github/agents/az-01-conductor.agent.md", ".github/skills/hack-builder-workflow/SKILL.md",
        ):
            with self.subTest(path=relative):
                text = (ROOT / relative).read_text(encoding="utf-8")
                self.assertIn("adaptive-prompt-scoping", text)
                self.assertIn("scoping.md", text)
                self.assertIn("same", text)

    def test_agent_models_are_inherited_and_visibility_is_valid(self) -> None:
        for path in (ROOT / ".github" / "agents").glob("*.agent.md"):
            with self.subTest(agent=path.name):
                frontmatter = path.read_text(encoding="utf-8").split("---", 2)[1]
                self.assertNotRegex(frontmatter, r"(?m)^model:")
                self.assertNotIn("user-invokable:", frontmatter)
                visible = path.name in {
                    "az-01-conductor.agent.md", "az-09-hackcreator.agent.md", "m365-challenge-builder.agent.md",
                }
                self.assertIn(f"user-invocable: {str(visible).lower()}", frontmatter)
                self.assertNotRegex(frontmatter, r"(?m)^(?:model|reasoning-effort|handoffs):")

    def test_skill_names_match_directories(self) -> None:
        for folder in (ROOT / ".github" / "skills", ROOT / ".agents" / "skills"):
            for path in folder.glob("*/SKILL.md"):
                with self.subTest(skill=path.parent.name):
                    frontmatter = path.read_text(encoding="utf-8").split("---", 2)[1]
                    match = re.search(r"(?m)^name: (.+)$", frontmatter)
                    self.assertIsNotNone(match)
                    self.assertEqual(path.parent.name, match[1])

    def test_compatibility_launchers_are_small_and_manual_only(self) -> None:
        for path in (ROOT / ".agents" / "skills").glob("*/SKILL.md"):
            with self.subTest(launcher=path.parent.name):
                text = path.read_text(encoding="utf-8")
                self.assertIn("disable-model-invocation: true", text)
                self.assertIn("hack-builder-workflow/SKILL.md", text)
                self.assertLess(len(text.splitlines()), 30)

    def test_hackcreator_enforces_approval_and_does_not_deploy(self) -> None:
        text = (ROOT / ".github" / "agents" / "az-09-hackcreator.agent.md").read_text(encoding="utf-8")
        self.assertIn("check-approval", text)
        self.assertIn("both modes", text)
        self.assertIn("Do not deploy resources", text)
        self.assertIn("scenario-specific minimum", text)
        self.assertIn("composition-procedure.md", text)
        self.assertIn("decision required", text)

    def test_skillable_publication_is_offered_after_validation_and_requires_consent(self) -> None:
        skills = ROOT / ".github" / "skills"
        contract = (skills / "hack-builder-workflow" / "SKILL.md").read_text(encoding="utf-8")
        phase = contract.split("## Phase B: derive the hack", 1)[1].split("## Phase C:", 1)[0]
        self.assertLess(phase.index("record the complete package receipt"), phase.index("Proactively ask"))
        self.assertIn("explicit confirmation before creating a repository or publishing", phase)
        self.assertNotIn("Package validation:\n  stop", contract)

        delivery = (skills / "skillable-lod-authoring" / "references" / "skillable-deployment-package.md").read_text(
            encoding="utf-8",
        )
        publication = " ".join(delivery.split("## GitHub destination and publication", 1)[1].split())
        for requirement in (
            "proactively ask",
            "gh auth status",
            "gh auth login",
            "confirm repository creation",
            "exact additions, replacements and deletions",
            "If the user declines or defers",
            "event rollout or Skillable Studio configuration",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, publication)

    def test_existing_repository_test_publication_preserves_authoring_and_safety_gates(self) -> None:
        skills = ROOT / ".github" / "skills"
        delivery = (skills / "skillable-lod-authoring" / "references" / "skillable-deployment-package.md").read_text(
            encoding="utf-8",
        )
        existing = " ".join(
            delivery.split("## Delivery of an existing repository", 1)[1]
            .split("## Test-only publication of an existing repository", 1)[0].split()
        )
        exception = " ".join(delivery.split("## Test-only publication of an existing repository", 1)[1].split())
        for requirement in (
            "already existing repository",
            "without a reference deployment, suitability approval, package receipt",
            "Do not create or complete hack content",
            "Follow the existing-repository delivery procedure above",
            "explicitly confirm the exact destination and reviewed scope",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, exception)
        self.assertIn("failed or unresolved resource-policy or security requirement blocks publication", existing)

        conductor = (ROOT / ".github" / "agents" / "az-01-conductor.agent.md").read_text(encoding="utf-8")
        self.assertIn("#delivery-of-an-existing-repository", conductor)
        self.assertIn("additional test-only procedure", " ".join(conductor.split()))
        contract = (skills / "hack-builder-workflow" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Only after `check-approval` passes:", contract)

    def test_reference_and_event_deployment_are_separate(self) -> None:
        text = (ROOT / ".github" / "skills" / "az-azure-deploy" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Default to **reference** scope", text)
        self.assertIn("separate explicit event-deployment request", text)
        self.assertIn("Never require a hack contract", text)
        self.assertRegex(text, r"application\s+URL only if the starter")
        self.assertIn("Approve Azure deployment scope", text)
        self.assertIn("Agent owns in-scope repairs", text)

    def test_reference_reconciliation_uses_azd_not_direct_arm_deployment(self) -> None:
        skills = ROOT / ".github" / "skills"
        contract = (skills / "hack-builder-workflow" / "SKILL.md").read_text(encoding="utf-8")
        deployment = (skills / "az-azure-deploy" / "SKILL.md").read_text(encoding="utf-8")
        section = contract.split("### Reference deployment method", 1)[1].split(
            "### Historical ARM reference evidence", 1,
        )[0]
        for requirement in (
            "FBC reference and event infrastructure from Bicep through `azd up` or `azd provision`",
            "`az deployment group create`",
            "including from hooks",
            "read-only validation or what-if",
            "do not fabricate",
            "An unresolved migration blocks that deployment",
            "not an input for FBC's actual deployments",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, section)
        for requirement in (
            "#reference-deployment-method",
            "`New-AzResourceGroupDeployment`",
            "including in hooks",
            "wait for",
            "retrying through azd",
            "Record actual commands and outcomes",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement, deployment)
        conductor = (ROOT / ".github" / "agents" / "az-01-conductor.agent.md").read_text(encoding="utf-8")
        self.assertIn("Never use direct ARM template deployment", conductor)
        event = (skills / "az-multi-team-deployment" / "SKILL.md").read_text(encoding="utf-8")
        delivery = (skills / "skillable-lod-authoring" / "references" / "skillable-deployment-package.md").read_text(
            encoding="utf-8",
        )
        self.assertIn("Do not run the Skillable ARM export or its deployment wrapper for event rollout", event)
        self.assertIn("not the exported ARM template or wrapper", delivery)

    def test_only_conductor_has_native_delegation_and_hooks(self) -> None:
        for path in (ROOT / ".github" / "agents").glob("*.agent.md"):
            with self.subTest(agent=path.name):
                frontmatter = path.read_text(encoding="utf-8").split("---", 2)[1]
                self.assertNotRegex(frontmatter, r"(?m)^agents:")
                tools = re.search(r"(?m)^tools: \[(.+)\]$", frontmatter)
                self.assertIsNotNone(tools)
                declared = {value.strip() for value in tools[1].split(",")}
                self.assertNotIn("agent", declared)
                self.assertNotIn("runSubagent", frontmatter)
                if path.name == "az-01-conductor.agent.md":
                    self.assertIn("task", declared)
                    for hook in ("sessionStart:", "userPromptSubmitted:", "postToolUse:", "agentStop:"):
                        self.assertIn(hook, frontmatter)
                else:
                    self.assertNotIn("task", declared)
                    self.assertNotIn("hooks:", frontmatter)

    def test_delegation_preserves_ownership_and_review_guards(self) -> None:
        skills = ROOT / ".github" / "skills"
        contract = (skills / "hack-builder-workflow" / "references" / "delegation-contract.md").read_text(
            encoding="utf-8",
        )
        for requirement in (
            "Bicep owns `infra\\`, `azure.yaml`", "Application owns `src\\`",
            "Application returns an `azure.yaml`", "Validation owns demo/evidence",
            "after architecture completes, with disjoint files",
            "The conductor alone calls", "not filesystem sandboxes or authenticated proof",
            'evidence-backed `assessments` with `name`, `status: "passed"` and `summary`',
            "Do not fabricate shell commands for those assessments",
            "Parent/input fingerprints are held and checked by the helper", "reopen only the affected component",
            "Exactly three normal approval gates", "No routine brief, architecture, challenge or starter approval",
            "Composition requires `hack_workflow.check_approval`", "publication requires `current_packages`",
            "verify the actual user action", "automatically delegate serial composition stages",
        ):
            with self.subTest(requirement=requirement):
                self.assertIn(requirement.lower(), contract.lower())
        conductor = (ROOT / ".github" / "agents" / "az-01-conductor.agent.md").read_text(encoding="utf-8")
        self.assertIn("start <stage>", conductor)
        self.assertIn("finish <stage> --result", conductor)
        self.assertIn("reopen <stage> --reason", conductor)
        for name in ("az-05-bicep", "az-06-application", "az-07-deployment", "az-08-validation"):
            self.assertIn(name, conductor)

    def test_procedural_sources_are_skill_references_not_agents(self) -> None:
        skills = ROOT / ".github" / "skills"
        for folder, source in (
            ("az-scenario-requirements", "historical-validation.md"),
            ("az-scenario-architecture", "historical-architecture.md"),
            ("az-scenario-bicep", "historical-bicep.md"),
            ("az-webapp-development", "historical-development.md"),
            ("az-azure-deploy", "historical-deployment.md"),
            ("az-scenario-demonstration", "historical-demoguide.md"),
            ("az-azure-diagrams", "historical-diagrammer.md"),
            ("az-scenario-contribution", "historical-contribution.md"),
        ):
            with self.subTest(skill=folder):
                entry = (skills / folder / "SKILL.md").read_text(encoding="utf-8")
                reference = skills / folder / "references" / source
                self.assertIn(f"./references/{source}", entry)
                self.assertTrue(reference.is_file())
                self.assertIn("Historical source preserved on 2026-10-22", reference.read_text(encoding="utf-8"))

    def test_active_customizations_do_not_reference_removed_agent_names(self) -> None:
        roots = (
            ROOT / ".github" / "agents",
            ROOT / ".github" / "skills",
            ROOT / ".github" / "instructions",
            ROOT / ".agents" / "skills",
        )
        for folder in roots:
            for path in folder.rglob("*.md"):
                if path.name.startswith("historical-") or path.name == "oilgas-legacy-input.md":
                    continue
                with self.subTest(file=str(path.relative_to(ROOT))):
                    references = re.findall(r"az[-:]0[2-8][-\w:]*", path.read_text(encoding="utf-8"))
                    self.assertFalse(set(references) - {
                        "az-02-requirements", "az-03-architecture", "az-04-diagrams", "az-05-bicep",
                        "az-06-application", "az-07-deployment", "az-08-validation",
                    }, references)
                    self.assertNotRegex(
                        path.read_text(encoding="utf-8"),
                        r"(?:Deploy|Development|Validation|Bicep) agent",
                    )

    def test_conductor_auto_composes_only_after_actual_suitability_approval(self) -> None:
        text = (ROOT / ".github" / "agents" / "az-01-conductor.agent.md").read_text(encoding="utf-8")
        for phrase in (
            "Copilot-native `task`",
            "portal_status.py",
            "portal relays explicit milestone decisions to this VS Code session",
            "Do not approve",
            "composition automatically",
            "projectSlug",
            "no setup-retry loop",
        ):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, text)
        contract = (ROOT / ".github" / "skills" / "hack-builder-workflow" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("starts composition automatically only after actual suitability approval", contract)
        self.assertIn("reviewed fingerprint", contract)
        self.assertIn("separate explicit event-deployment request", contract)

    def test_industry_intake_and_skillable_support_remain_distinct(self) -> None:
        catalog = ROOT / ".github" / "skills" / "skillable-lod-authoring" / "assets" / "industry-catalog.json"
        entries = json.loads(catalog.read_text(encoding="utf-8"))
        self.assertEqual(8, len(entries))
        self.assertIn(
            {"displayName": "Media & Communications", "slug": "media-communications",
             "positioning": "Campaign engagement, subscriber recovery and human-reviewed cross-unit handoffs"},
            entries,
        )
        self.assertIn(
            {"displayName": "Hospitality & Travel", "slug": "hospitality-travel",
             "positioning": "Sales-led service readiness, guest workflows and reviewed business handoffs"},
            entries,
        )
        self.assertTrue((ROOT / "microsoft_industry_verticals.csv").is_file())
        for path in (
            ROOT / ".github" / "agents" / "az-09-hackcreator.agent.md",
            ROOT / ".github" / "skills" / "skillable-lod-authoring" / "SKILL.md",
        ):
            with self.subTest(file=path.name):
                text = path.read_text(encoding="utf-8")
                self.assertIn("microsoft_industry_verticals.csv", text)
                self.assertRegex(text.lower(), r"unsupported\s+industr(?:y|ies)")
                self.assertRegex(text.lower(), r"never silently\s+map")


if __name__ == "__main__":
    unittest.main()
