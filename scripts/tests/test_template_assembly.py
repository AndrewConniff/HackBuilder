"""Functional tests for opt-in source assembly; no Azure or package installation."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import assemble_templates as assembly


class TemplateAssemblyTests(unittest.TestCase):
    def test_selected_sources_exclude_builds_and_prepare_without_cloud_success(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            result = assembly.assemble(target, [name for name in assembly.COMPONENTS if name != "agent-foundation"])
            self.assertTrue(result["preparedOnly"])
            self.assertEqual(len(result["missingHostedSettings"]), 5)
            self.assertTrue((target / "package-lock.json").is_file())
            self.assertTrue((target / "src/FbcHackApp.Web/Services/FoundryAgentClient.cs").is_file())
            self.assertTrue((target / "infra/main.bicep").is_file())
            self.assertTrue((target / "diagram-source/render.py").is_file())
            self.assertFalse((target / "node_modules").exists())
            self.assertFalse((target / "src/FbcHackApp.Web/wwwroot/lib/fluentui").exists())
            self.assertFalse((target / "src/FbcHackApp.Web/.private").exists())
            self.assertFalse(any(path.name in ("bin", "obj") for path in target.rglob("*")))

    def test_agent_only_foundation_becomes_the_azd_entry_point_without_the_app(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary)
            assembly.assemble(target, ["agent-foundation"])
            self.assertIn("Agent-only hacks", (target / "infra/main.bicep").read_text(encoding="utf-8"))
            self.assertTrue((target / "azure.yaml").is_file())
            self.assertFalse((target / "src").exists())
            with self.assertRaisesRegex(ValueError, "conflicting"):
                assembly.assemble(Path(temporary) / "both", ["foundation", "agent-foundation"], plan=True)

    def test_plan_and_conflict_do_not_write_or_replace_any_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            target = Path(temporary) / "not-created"
            assembly.assemble(target, ["app"], plan=True)
            self.assertFalse(target.exists())
            target.mkdir()
            (target / "README.md").write_text("existing work", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                assembly.assemble(target, ["app"])
            self.assertEqual([path.name for path in target.iterdir()], ["README.md"])
            self.assertEqual((target / "README.md").read_text(), "existing work")
            blocked = Path(temporary) / "blocked"
            blocked.mkdir()
            (blocked / "src").write_text("not a folder", encoding="utf-8")
            with self.assertRaises(NotADirectoryError):
                assembly.assemble(blocked, ["app"])
            self.assertEqual([path.name for path in blocked.iterdir()], ["src"])

    def test_saved_outputs_map_only_allowlisted_settings_outside_private_access_folder(
        self,
    ):
        with tempfile.TemporaryDirectory() as temporary:
            parent = Path(temporary)
            target = parent / "workspace"
            target.mkdir()
            outputs = parent / "outputs.json"
            outputs.write_text(
                json.dumps(
                    {
                        "properties": {
                            "outputs": {
                                "AZURE_STORAGE_BLOB_ENDPOINT": {"value": "https://example.blob.core.windows.net/"},
                                "AZURE_CLIENT_ID": {"value": "00000000-0000-0000-0000-000000000001"},
                                "APP_FOUNDRY_PROJECT_ENDPOINT": {
                                    "value": "https://example.services.ai.azure.com/api/projects/example"
                                },
                                "APP_FOUNDRY_AGENT_NAME": {"value": "example-agent"},
                                "APPLICATIONINSIGHTS_CONNECTION_STRING": {
                                    "value": "InstrumentationKey=00000000-0000-0000-0000-000000000002;"
                                    "IngestionEndpoint=https://westus3-1.in.applicationinsights.azure.com/"
                                },
                                "password": {"value": "must-not-be-copied"},
                            }
                        }
                    }
                ),
                encoding="utf-8",
            )
            result = assembly.assemble(target, ["app"], outputs)
            settings = json.loads((target / result["localSettings"]).read_text())
            self.assertEqual(result["missingHostedSettings"], [])
            self.assertEqual(
                settings["APP_DATA_CONTAINER_URI"],
                "https://example.blob.core.windows.net/scenario-data",
            )
            self.assertNotIn("password", settings)
            self.assertIn("APPLICATIONINSIGHTS_CONNECTION_STRING", settings)
            self.assertFalse((target / "src/FbcHackApp.Web/.private").exists())
            self.assertNotIn("must-not-be-copied", (target / "template-assembly.json").read_text())

    def test_partial_or_credential_bearing_outputs_are_rejected_before_copy(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for value in [
                {"APP_FOUNDRY_AGENT_NAME": "agent"},
                {"AZURE_STORAGE_BLOB_ENDPOINT": "https://example.blob.core.windows.net/?sig=secret"},
                {"APP_DATA_CONTAINER_URI": "https://user:password@example.invalid/data"},
                {"AZURE_CLIENT_ID": 12},
                {"APPLICATIONINSIGHTS_CONNECTION_STRING": "InstrumentationKey=invalid"},
                {
                    "APPLICATIONINSIGHTS_CONNECTION_STRING":
                        "InstrumentationKey=00000000-0000-0000-0000-000000000002;"
                        "IngestionEndpoint=https://user:password@example.invalid/"
                },
                {
                    "APPLICATIONINSIGHTS_CONNECTION_STRING":
                        "InstrumentationKey=00000000-0000-0000-0000-000000000002;"
                        "IngestionEndpoint=https://example.invalid/;AccountKey=secret"
                },
            ]:
                outputs = root / "outputs.json"
                outputs.write_text(json.dumps(value), encoding="utf-8")
                with self.assertRaises(ValueError):
                    assembly.assemble(root, ["app"], outputs)
                self.assertEqual([path.name for path in root.iterdir()], ["outputs.json"])

    def test_destination_link_cannot_write_outside_workspace(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.txt"
            source.write_text("public template", encoding="utf-8")
            workspace = root / "workspace"
            workspace.mkdir()
            with (
                patch.object(
                    assembly,
                    "selected_files",
                    return_value=[(source, Path("../outside.txt"))],
                ),
                self.assertRaises(ValueError),
            ):
                assembly.assemble(workspace, ["app"])
            self.assertFalse((root / "outside.txt").exists())

    def test_workspace_whatif_assembles_only_a_plan(self):
        with tempfile.TemporaryDirectory() as temporary:
            name = "fbc-assembly-whatif"
            result = subprocess.run(
                [
                    "pwsh",
                    "-NoProfile",
                    "-File",
                    str(assembly.ROOT / "scripts/New-AzdScenarioWorkspace.ps1"),
                    "-ProjectName",
                    name,
                    "-ExternalRoot",
                    temporary,
                    "-TemplateComponents",
                    "app",
                    "-WhatIf",
                ],
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('"preparedOnly": true', result.stdout)
            self.assertFalse((Path(temporary) / name).exists())
            self.assertFalse((assembly.ROOT / "generated-scenarios" / name).exists())


if __name__ == "__main__":
    unittest.main()
