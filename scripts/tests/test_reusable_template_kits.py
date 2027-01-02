"""Functional checks for optional reusable components; no Azure calls."""

import contextlib
import importlib.util
import io
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from types import ModuleType
from unittest.mock import patch
from urllib.error import HTTPError
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "reusable templates"


def load_script(name: str, relative: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, TEMPLATES / relative)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Template module not found: {relative}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


loader = load_script("fixture_template", "synthetic-data-loader/prepare_data.py")
smoke = load_script("smoke_template", "azure-smoke-tests/smoke.py")
shells = load_script("office_template", "m365-document-shells/build_shells.py")
foundation = load_script("foundation_export", "azure-foundation/export.py")


class FoundationExportTests(unittest.TestCase):
    def test_delivery_is_derived_without_mutating_reference_or_completing_learner_exercises(self):
        source = {
            "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
            "variables": {"tags": {"SecurityControl": "Ignore", "purpose": "viewer"}},
            "metadata": {"_generator": {"templateHash": "source-only-hash"}},
            "parameters": {
                "foundryProjectEndpoint": {"type": "string", "defaultValue": ""},
                "foundryAgentName": {"type": "string", "defaultValue": ""},
                "imageDigest": {"type": "string"},
            },
            "resources": [{"tags": "[variables('tags')]"}],
        }
        reference = foundation.select_audience(source, "reference", "viewer")
        learner = foundation.select_audience(source, "learner", "viewer")
        self.assertEqual("Ignore", source["variables"]["tags"]["SecurityControl"])
        self.assertEqual("Ignore", reference["variables"]["tags"]["SecurityControl"])
        self.assertEqual({"purpose": "viewer"}, learner["variables"]["tags"])
        self.assertEqual([""], learner["parameters"]["foundryAgentName"]["allowedValues"])
        self.assertNotIn("_generator", learner["metadata"])
        self.assertNotIn("defaultValue", learner["parameters"]["imageDigest"])
        with self.assertRaises(ValueError):
            foundation.select_audience(source, "learner", "coach")

    def test_delivery_rejects_unproven_tags_or_linked_templates(self):
        for resource in ({"tags": "[parameters('tags')]"}, {"properties": {"templateLink": {"uri": "external"}}}):
            source = {
                "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
                "resources": [resource],
            }
            with self.assertRaises(ValueError):
                foundation.select_audience(source, "coach", "foundation")

    def test_failed_policy_does_not_leave_a_delivery_artifact(self):
        source = {
            "$schema": "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#",
            "resources": [],
        }
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "delivery.json"
            with (
                patch.object(foundation.shutil, "which", return_value="az"),
                patch.object(
                    foundation.subprocess, "run",
                    side_effect=[
                        subprocess.CompletedProcess(["az"], 0, json.dumps(source), ""),
                        subprocess.CalledProcessError(1, ["resource_policy.py"]),
                    ],
                ),
                self.assertRaises(subprocess.CalledProcessError),
            ):
                foundation.export_template("coach", "foundation", output, ROOT / "scripts" / "resource_policy.py")
            self.assertFalse(output.exists())


class FixtureTemplateTests(unittest.TestCase):
    def test_csv_keeps_ids_and_source_values(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "data.json"
            count = loader.prepare(TEMPLATES / "synthetic-data-loader" / "records.example.csv", output, ["workItemId"])
            self.assertEqual(2, count)
            self.assertEqual(
                {"workItemId": "0001", "status": "Needs review", "quantity": "12"},
                json.loads(output.read_text(encoding="utf-8"))[0],
            )

    def test_json_preserves_complete_envelope_and_numeric_text(self):
        text = '{"source":"intake","records":[{"id":"0001","amount":12.1234567890123456789}]}'
        with tempfile.TemporaryDirectory() as directory:
            source, output = Path(directory) / "source.json", Path(directory) / "data.json"
            source.write_text(text, encoding="utf-8")
            self.assertEqual(1, loader.prepare(source, output, ["id"], "records"))
            self.assertEqual(text, output.read_text(encoding="utf-8"))

    def test_rejects_malformed_or_ambiguous_data_before_creating_output(self):
        examples = (
            ("bad.csv", "id,id\n1,2\n"),
            ("bad.csv", "id,status\n1,Ready,extra\n"),
            ("bad.csv", "id,status\n1\n"),
            ("bad.json", '[{"id":null}]'),
            ("bad.json", '[{"id":"1","id":"2"}]'),
            ("bad.json", '[{"id":NaN}]'),
            ("bad.json", "[]"),
        )
        with tempfile.TemporaryDirectory() as directory:
            for name, text in examples:
                with self.subTest(text=text):
                    source, output = Path(directory) / name, Path(directory) / "out.json"
                    source.write_text(text, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        loader.prepare(source, output, ["id"])
                    self.assertFalse(output.exists())

    def test_does_not_replace_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "out.json"
            output.write_text("existing work", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                loader.prepare(TEMPLATES / "synthetic-data-loader" / "records.example.csv", output, [])
            self.assertEqual("existing work", output.read_text(encoding="utf-8"))


class AzureSmokeTemplateTests(unittest.TestCase):
    def setUp(self):
        self.config = {
            "subscription": "11111111-1111-1111-1111-111111111111",
            "resourceGroup": "rg-synthetic-test",
            "storageAccount": "stsynthetictest",
            "container": "scenario-data",
            "blob": "scenario-data.json",
            "protectedUrl": "https://app.example.invalid/scenario-data",
        }

    def test_default_is_a_plan_without_cli_or_http(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps(self.config), encoding="utf-8")
            with (
                patch.object(sys, "argv", ["smoke.py", "--config", str(path)]),
                patch.object(smoke, "run_checks") as execute,
                contextlib.redirect_stdout(io.StringIO()) as output,
            ):
                self.assertEqual(0, smoke.main())
            execute.assert_not_called()
            self.assertEqual("planned-not-run", json.loads(output.getvalue())["status"])

    def test_checks_only_explicit_targets_and_authenticates_data_reads(self):
        observations = [
            {"anonymous": False, "sharedKey": False, "tls": "TLS1_2"},
            {"publicAccess": None},
            42,
        ]
        with (
            patch.object(smoke, "az_json", side_effect=observations) as cli,
            patch.object(smoke, "anonymous_status", return_value=401),
        ):
            results = smoke.run_checks(self.config)
        self.assertTrue(all(result["passed"] for result in results.values()))
        self.assertEqual(3, cli.call_count)
        for call in cli.call_args_list:
            command = call.args[0]
            self.assertEqual(self.config["subscription"], command[command.index("--subscription") + 1])
        for call in cli.call_args_list[1:]:
            self.assertIn("--auth-mode", call.args[0])
            self.assertEqual("login", call.args[0][call.args[0].index("--auth-mode") + 1])

    def test_failed_checks_remain_failed_without_abandoning_independent_checks(self):
        with (
            patch.object(
                smoke,
                "az_json",
                side_effect=[
                    ValueError("Access denied"),
                    {},
                    0,
                ],
            ),
            patch.object(smoke, "anonymous_status", return_value=200),
        ):
            results = smoke.run_checks(self.config)
        self.assertEqual(4, len(results))
        self.assertTrue(all(not result["passed"] for result in results.values()))
        self.assertIn("Access denied", results["storage-configuration"]["detail"])

    def test_execute_returns_failure_if_any_check_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.json"
            path.write_text(json.dumps(self.config), encoding="utf-8")
            with (
                patch.object(sys, "argv", ["smoke.py", "--config", str(path), "--execute"]),
                patch.object(smoke, "run_checks", return_value={"check": {"passed": False}}),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(1, smoke.main())

    def test_does_not_follow_authentication_redirects(self):
        error = HTTPError(self.config["protectedUrl"], 302, "Sign in", {}, io.BytesIO())
        with patch.object(smoke, "build_opener") as opener:
            opener.return_value.open.side_effect = error
            self.assertEqual(302, smoke.anonymous_status(self.config["protectedUrl"]))
        self.assertIsNone(smoke.NoRedirect().redirect_request(None, None, 302, "", None, "https://other.invalid"))

    def test_command_error_is_not_an_empty_passing_observation(self):
        with (
            patch.object(smoke.shutil, "which", return_value="az"),
            patch.object(
                smoke.subprocess, "run", return_value=subprocess.CompletedProcess(["az"], 1, "", "Authorization failed")
            ),
            self.assertRaisesRegex(ValueError, "Authorization failed"),
        ):
            smoke.az_json(["storage", "account", "show"])


class OfficeShellTemplateTests(unittest.TestCase):
    def test_generated_word_and_excel_keep_the_source_structure_and_types(self):
        from openpyxl import load_workbook

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "shells"
            shells.build(output)
            self.assertEqual({"business-brief.docx", "work-items.xlsx"}, {file.name for file in output.iterdir()})
            workbook = load_workbook(output / "work-items.xlsx")
            try:
                sheet = workbook["Work items"]
                self.assertEqual("0001", sheet["A2"].value)
                self.assertEqual("s", sheet["A2"].data_type)
                self.assertEqual(12, sheet["C2"].value)
                self.assertEqual("A2", sheet.freeze_panes)
                self.assertIn("WorkItems", sheet.tables)
                self.assertIn("leading zeroes", sheet["A1"].comment.text)
                self.assertEqual("Whole number", workbook["Data dictionary"]["C4"].value)
            finally:
                workbook.close()
            with zipfile.ZipFile(output / "business-brief.docx") as document:
                root = ElementTree.fromstring(document.read("word/document.xml"))
                text = " ".join(root.itertext())
                self.assertIn("Source facts", text)
                self.assertIn("Human review", text)
                self.assertIn("Template only", text)

    def test_existing_shell_folder_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "shells"
            output.mkdir()
            marker = output / "existing.txt"
            marker.write_text("keep", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                shells.build(output)
            self.assertEqual(["existing.txt"], [file.name for file in output.iterdir()])
            self.assertEqual("keep", marker.read_text(encoding="utf-8"))

    def test_text_identifiers_are_not_executable_excel_formulas(self):
        from openpyxl import load_workbook

        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory)
            (source / "business-brief.template.md").write_text("# Cost & review\n", encoding="utf-8")
            (source / "work-items.template.csv").write_text(
                "Work item ID,Status,Quantity\n=1+1,Needs review,12\n", encoding="utf-8"
            )
            with patch.object(shells, "HERE", source):
                shells.build(source / "output")
            workbook = load_workbook(source / "output" / "work-items.xlsx")
            try:
                self.assertEqual("=1+1", workbook["Work items"]["A2"].value)
                self.assertEqual("s", workbook["Work items"]["A2"].data_type)
            finally:
                workbook.close()


if __name__ == "__main__":
    unittest.main()
