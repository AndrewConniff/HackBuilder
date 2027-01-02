"""Verify public Skillable repository assembly and audience-specific deployment guards."""

from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import skillable_delivery as delivery

COACH_PAGE = (
    "# Coach fast track\n\n## Build this\n\n1. An agent.\n\n## Sample prompts\n\n- Where is my order?\n\n"
    "## Agent instructions\n\n```text\nAnswer from the data.\n```\n\n## Done when\n\n- [ ] Agent answers\n\n"
    "## Fast track\n\n1. Create the agent.\n"
)


def delivery_content(packages: Path) -> Path:
    repository = packages / delivery.DELIVERY_FOLDER
    repository.mkdir(parents=True)
    (repository / "README.md").write_text("Public Skillable repository.\n", encoding="utf-8")
    template = {
        "$schema": delivery.TEMPLATE_SCHEMA,
        "contentVersion": "1.0.0.0",
        "parameters": {"region": {"type": "string"}},
        "resources": [{
            "type": "Microsoft.Storage/storageAccounts/queueServices/queues", "apiVersion": "2023-05-01",
            "name": "fixture/default/events",
        }],
    }
    for audience, (asset_folder, _, source_folder) in delivery.AUDIENCES.items():
        assets = repository / asset_folder
        assets.mkdir()
        (assets / delivery.TEMPLATE_NAME).write_text(json.dumps(template), encoding="utf-8")
        (assets / "README.md").write_text("Deployment instructions.\n", encoding="utf-8")
        (assets / "Deploy.ps1").write_text(delivery.render_deploy_script(template), encoding="utf-8")
        (assets / "Initialize.ps1").write_text(
            "param([Parameter(Mandatory)][guid]$SubscriptionId,"
            "[Parameter(Mandatory)][string]$ResourceGroup)\n", encoding="utf-8",
        )
        manifest = {"schemaVersion": 1, "audience": audience,
                    "requiredFiles": sorted(delivery.ASSET_FILES - {"deployment-manifest.json"})}
        (assets / "deployment-manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        source = packages / source_folder
        names = delivery.INSTRUCTION_ROOT_FILES | {
            f"Instructions/retail/{name}" for name in delivery.EXPECTED_CHALLENGE_FILES
        } | {"Instructions/retail/media/diagram.svg", "Allfiles/seed.csv"}
        if audience == "coach":
            names |= delivery.COACH_GUIDE_FILES | {"Instructions/retail/99-finale.md"}
        for name in names:
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"Instruction fixture: {name}\n", encoding="utf-8")
            if audience == "coach" and path.name in delivery.EXPECTED_CHALLENGE_FILES:
                path.write_text(COACH_PAGE, encoding="utf-8")
    return repository


class SkillableDeliveryTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.packages = Path(temporary.name) / "packages"
        self.repository = delivery_content(self.packages)

    def assets(self, audience: str) -> Path:
        return self.repository / delivery.AUDIENCES[audience][0]

    def run_contents_template(self) -> subprocess.CompletedProcess[str]:
        script = Path(__file__).resolve().parents[2] / "reusable templates" / "skillable-validation" / "validate.py"
        return subprocess.run(
            [sys.executable, str(script), str(self.packages.parent)],
            capture_output=True, text=True, check=False, cwd=self.packages.parent,
        )

    def test_contents_template_checks_complete_delivery_without_changing_files(self) -> None:
        delivery.build_delivery(self.packages)
        before = {path.relative_to(self.packages): path.read_bytes()
                  for path in self.packages.rglob("*") if path.is_file()}
        result = self.run_contents_template()
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual("passed", report["status"])
        self.assertGreaterEqual(report["elapsedSeconds"], 0)
        self.assertIn("not deployment", report["scope"])
        after = {path.relative_to(self.packages): path.read_bytes()
                 for path in self.packages.rglob("*") if path.is_file()}
        self.assertEqual(before, after)

    def test_contents_template_reports_missing_assets_and_policy_failures(self) -> None:
        delivery.build_delivery(self.packages)
        initializer = self.assets("challenger") / "Initialize.ps1"
        original = initializer.read_bytes()
        initializer.unlink()
        result = self.run_contents_template()
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual("failed", report["status"])
        self.assertIn("Initialize.ps1", report["error"])
        self.assertFalse(initializer.exists())
        initializer.write_bytes(original)
        path = self.assets("coach") / delivery.TEMPLATE_NAME
        template = delivery.read_object(path)
        template["resources"].append({"type": "Microsoft.Sql/servers", "condition": False})
        path.write_text(json.dumps(template), encoding="utf-8")
        result = self.run_contents_template()
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertIn("not allowed", json.loads(result.stdout)["error"])

    def test_builds_public_repository_with_four_separate_audience_directories(self) -> None:
        repository = delivery.build_delivery(self.packages)
        self.assertEqual(repository, delivery.validate_delivery(self.packages))
        for audience, (assets, instructions, _) in delivery.AUDIENCES.items():
            with self.subTest(audience=audience):
                self.assertTrue((repository / assets / "Deploy.ps1").is_file())
                for page in delivery.EXPECTED_CHALLENGE_FILES:
                    self.assertTrue((repository / instructions / "Instructions" / "retail" / page).is_file())
        self.assertTrue((repository / "Coach Instructions" / "Instructions" / "retail" / "99-finale.md").is_file())
        self.assertFalse((repository / "Challenger Instructions" / "Instructions" / "retail" / "99-finale.md").exists())

    def test_build_checks_sources_and_each_asset_set_once_without_caching_later_validation(self) -> None:
        with (
            patch.object(delivery, "instruction_sources", wraps=delivery.instruction_sources) as sources,
            patch.object(delivery, "validate_assets", wraps=delivery.validate_assets) as assets,
        ):
            delivery.build_delivery(self.packages)
            self.assertEqual(1, sources.call_count)
            self.assertEqual(len(delivery.AUDIENCES), assets.call_count)
        path = self.assets("coach") / "Deploy.ps1"
        path.write_text("changed", encoding="utf-8")
        for action in (delivery.build_delivery, delivery.validate_delivery):
            with self.subTest(action=action), self.assertRaisesRegex(ValueError, "mandatory-target wrapper"):
                action(self.packages)

    def test_invalid_coach_assets_block_assembly_before_instruction_folders_are_created(self) -> None:
        (self.assets("coach") / "Deploy.ps1").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "mandatory-target wrapper"):
            delivery.build_delivery(self.packages)
        for _, instruction_folder, _ in delivery.AUDIENCES.values():
            self.assertFalse((self.repository / instruction_folder).exists())

    def test_rejects_missing_or_mismatched_instruction_content(self) -> None:
        path = self.packages / "hack" / "Instructions" / "retail" / delivery.EXPECTED_CHALLENGE_FILES[-1]
        original = path.read_bytes()
        path.unlink()
        with self.assertRaisesRegex(ValueError, "Missing challenger instruction"):
            delivery.build_delivery(self.packages)
        path.write_bytes(original)
        coach = self.packages / "coach-guide" / "Instructions" / "retail" / path.name
        for content, problem in (
            (path.read_text(encoding="utf-8"), "needs these filled sections"),
            (COACH_PAGE.replace("- [ ] Agent answers", "Agent answers"), "needs a checklist"),
            (COACH_PAGE + "\n<EXACT_CLICKS>\n", "unfilled template placeholders"),
        ):
            coach.write_text(content, encoding="utf-8")
            with self.subTest(problem=problem), self.assertRaisesRegex(ValueError, problem):
                delivery.build_delivery(self.packages)
        coach.write_text(COACH_PAGE, encoding="utf-8")
        shared = self.packages / "coach-guide" / "resources.md"
        shared.write_text("different", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "match the challenger"):
            delivery.build_delivery(self.packages)

    def test_changed_sources_do_not_overwrite_existing_repository_files(self) -> None:
        delivery.build_delivery(self.packages)
        source = self.packages / "hack" / "README.md"
        target = self.repository / "Challenger Instructions" / "README.md"
        original = target.read_bytes()
        source.write_text("Changed instruction source", encoding="utf-8")
        for action in (delivery.build_delivery, delivery.validate_delivery):
            with self.subTest(action=action), self.assertRaisesRegex(ValueError, "stale"):
                action(self.packages)
            self.assertEqual(original, target.read_bytes())

    def test_rejects_missing_undeclared_or_wrong_audience_assets(self) -> None:
        assets = self.assets("challenger")
        manifest_path = assets / "deployment-manifest.json"
        original = delivery.read_object(manifest_path)
        for change in ("missing", "undeclared", "wrong-audience", "traversal"):
            with self.subTest(change=change):
                manifest = copy.deepcopy(original)
                extra = assets / "extra.txt"
                if change == "missing":
                    manifest["requiredFiles"].append("missing.txt")
                elif change == "undeclared":
                    extra.write_text("extra", encoding="utf-8")
                elif change == "wrong-audience":
                    manifest["audience"] = "coach"
                else:
                    manifest["requiredFiles"].append("../coach.txt")
                manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
                with self.assertRaises(ValueError):
                    delivery.build_delivery(self.packages)
                extra.unlink(missing_ok=True)
        manifest_path.write_text(json.dumps(original), encoding="utf-8")

    def test_each_audience_must_use_guarded_deploy_wrapper_and_policy_compliant_arm(self) -> None:
        for audience in delivery.AUDIENCES:
            with self.subTest(audience=audience):
                assets = self.assets(audience)
                script = assets / "Deploy.ps1"
                script.write_text("Write-Output 'unprotected'\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "mandatory-target wrapper"):
                    delivery.build_delivery(self.packages)
                shutil.copyfile(delivery.DEPLOY_SCRIPT, script)
                path = assets / delivery.TEMPLATE_NAME
                template = delivery.read_object(path)
                template["resources"].append({"type": "Microsoft.Sql/servers", "condition": False})
                path.write_text(json.dumps(template), encoding="utf-8")
                with self.assertRaisesRegex(ValueError, "not allowed"):
                    delivery.build_delivery(self.packages)
                template["resources"].pop()
                path.write_text(json.dumps(template), encoding="utf-8")

    def test_delivery_rejects_subscription_wrappers_and_resource_group_creation(self) -> None:
        for audience in delivery.AUDIENCES:
            path = self.assets(audience) / delivery.TEMPLATE_NAME
            original = delivery.read_object(path)
            for change in ("subscription-schema", "resource-group"):
                template = copy.deepcopy(original)
                if change == "subscription-schema":
                    template["$schema"] = (
                        "https://schema.management.azure.com/schemas/2018-05-01/"
                        "subscriptionDeploymentTemplate.json#"
                    )
                else:
                    template["resources"].append({
                        "type": "Microsoft.Resources/resourceGroups", "name": "unapproved", "location": "westus3",
                    })
                path.write_text(json.dumps(template), encoding="utf-8")
                with self.subTest(audience=audience, change=change), self.assertRaises(ValueError):
                    delivery.build_delivery(self.packages)
            path.write_text(json.dumps(original), encoding="utf-8")

    def test_rejects_external_templates_and_insecure_defaults(self) -> None:
        path = self.assets("coach") / delivery.TEMPLATE_NAME
        template = delivery.read_object(path)
        template["resources"] = [{
            "type": "Microsoft.Resources/deployments", "properties": {"templateLink": {"uri": "example"}},
        }]
        path.write_text(json.dumps(template), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "templateLink"):
            delivery.build_delivery(self.packages)
        template["resources"] = []
        template["parameters"] = {"region": {"type": "string"},
                                  "password": {"type": "secureString", "defaultValue": "do-not-ship"}}
        path.write_text(json.dumps(template), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "secure parameter default"):
            delivery.build_delivery(self.packages)

    def test_required_arm_parameters_cannot_be_left_for_an_interactive_prompt(self) -> None:
        assets = self.assets("challenger")
        path = assets / delivery.TEMPLATE_NAME
        template = delivery.read_object(path)
        template["parameters"] = {"region": {"type": "string"}, "namePrefix": {"type": "string"}}
        path.write_text(json.dumps(template), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "required parameters not supplied"):
            delivery.build_delivery(self.packages)
        parameters = assets / "azuredeploy.parameters.json"
        parameters.write_text(json.dumps({"parameters": {"namePrefix": {"value": "fixture"}}}), encoding="utf-8")
        manifest_path = assets / "deployment-manifest.json"
        manifest = delivery.read_object(manifest_path)
        manifest["requiredFiles"].append(parameters.name)
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        delivery.build_delivery(self.packages)

    def test_rejects_obvious_credentials_and_unportable_files(self) -> None:
        assets = self.assets("challenger")
        initializer = assets / "Initialize.ps1"
        original = initializer.read_text(encoding="utf-8")
        initializer.write_text('client_secret = "this-is-a-fake-long-secret"\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Potential credential"):
            delivery.build_delivery(self.packages)
        initializer.write_text(original, encoding="utf-8")
        (assets / "private.pem").write_text("not deliverable", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Unsafe or non-deliverable"):
            delivery.build_delivery(self.packages)

    def test_public_coach_instructions_are_checked_for_accidental_credentials(self) -> None:
        delivery.build_delivery(self.packages)
        path = self.repository / "Coach Instructions" / "Instructions" / "retail" / "99-finale.md"
        path.write_text('client_secret = "this-is-a-fake-long-secret"\n', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Potential credential in public repository"):
            delivery.validate_delivery(self.packages)


@unittest.skipUnless(shutil.which("pwsh"), "PowerShell 7 is required to exercise the deployment wrapper")
class DeploymentWrapperTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.packages = self.root / "packages"
        self.repository = delivery_content(self.packages)
        self.trace = self.root / "trace.txt"

    def run_wrapper(self, folder: str, arguments: str, native_failure: bool = False) -> subprocess.CompletedProcess:
        script = self.repository / folder / "Deploy.ps1"
        initializer = script.parent / "Initialize.ps1"
        trace = str(self.trace).replace("'", "''")
        initializer.write_text(
            f"param([guid]$SubscriptionId,[string]$ResourceGroup)\n"
            f"Add-Content -LiteralPath '{trace}' -Value \"initialize:$SubscriptionId/$ResourceGroup\"\n",
            encoding="utf-8",
        )
        path = str(script).replace("'", "''")
        command = (
            f"function az {{ Add-Content -LiteralPath '{trace}' -Value ($args -join ' '); "
            f"$global:LASTEXITCODE = {'1' if native_failure else '0'} }}; "
            f"& '{path}' {arguments}"
        )
        return subprocess.run(
            ["pwsh", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True, text=True, timeout=30, check=False,
        )

    def test_both_audiences_use_explicit_target_and_run_initializer(self) -> None:
        subscription = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        for folder, group in (("Challenger Assets", "Starter_Group01"), ("Coach Assets", "Solution_Group")):
            with self.subTest(folder=folder):
                self.trace.unlink(missing_ok=True)
                result = self.run_wrapper(
                    folder, f"-SubscriptionId {subscription} -ResourceGroup {group} -Region 'East US 2'")
                self.assertEqual(0, result.returncode, result.stdout + result.stderr)
                trace = self.trace.read_text(encoding="utf-8")
                self.assertIn(f"--subscription {subscription}", trace)
                self.assertIn(f"--resource-group {group}", trace)
                self.assertIn("region=eastus2", trace)
                self.assertIn(f"initialize:{subscription}/{group}", trace)

    def test_blocked_region_stops_before_azure(self) -> None:
        template = delivery.read_object(self.repository / "Challenger Assets" / delivery.TEMPLATE_NAME)
        blocked = delivery.regions.blocked(template)[0]
        result = self.run_wrapper(
            "Challenger Assets",
            "-SubscriptionId aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa -ResourceGroup Starter_Group01 "
            f"-Region {blocked}",
        )
        self.assertNotEqual(0, result.returncode)
        self.assertIn("cannot be deployed", result.stdout + result.stderr)
        self.assertFalse(self.trace.exists())

    def test_missing_target_wrong_group_and_native_failure_do_not_initialize(self) -> None:
        subscription = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
        cases = (
            ("-ResourceGroup Starter_Group01 -Region eastus2", False),
            (f"-SubscriptionId {subscription} -Region eastus2", False),
            (f"-SubscriptionId {subscription} -ResourceGroup Starter_Group01", False),
            (f"-SubscriptionId {subscription} -ResourceGroup Solution_Group -Region eastus2", False),
            (f"-SubscriptionId {subscription} -ResourceGroup Starter_Group01 -Region eastus2", True),
        )
        for arguments, failure in cases:
            with self.subTest(arguments=arguments, failure=failure):
                self.trace.unlink(missing_ok=True)
                result = self.run_wrapper("Challenger Assets", arguments, failure)
                self.assertNotEqual(0, result.returncode)
                self.assertNotIn("initialize:", self.trace.read_text() if self.trace.exists() else "")

    def test_whatif_does_not_run_azure_or_initialization(self) -> None:
        result = self.run_wrapper(
            "Challenger Assets",
            "-SubscriptionId aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa -ResourceGroup Starter_Group01 -Region eastus2 -WhatIf",
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertFalse(self.trace.exists())

    def test_initializer_failure_is_not_reported_as_success(self) -> None:
        script = self.repository / "Challenger Assets" / "Deploy.ps1"
        initializer = script.parent / "Initialize.ps1"
        initializer.write_text(
            "param([guid]$SubscriptionId,[string]$ResourceGroup)\nexit 9\n", encoding="utf-8",
        )
        command = (
            "function az { $global:LASTEXITCODE = 0 }; "
            f"& '{str(script).replace(chr(39), chr(39) * 2)}' "
            "-SubscriptionId aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa -ResourceGroup Starter_Group01 -Region eastus2"
        )
        result = subprocess.run(
            ["pwsh", "-NoProfile", "-NonInteractive", "-Command", command],
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertNotEqual(0, result.returncode, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
