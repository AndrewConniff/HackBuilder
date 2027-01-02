"""Tests for the pre-review deployment defect sentinels."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import predeploy_check


class StaticFindingTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def write(self, name: str, text: str) -> None:
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def test_azd_folder_with_a_direct_template_deployment_hook_is_flagged(self) -> None:
        self.write("azure.yaml", "name: x\n")
        self.write("deploy/deploy_hack.py", 'az("deployment", "group", "create", "-g", group)\n')
        self.assertEqual(1, len(predeploy_check.static_findings(self.root)))

    def test_delivered_package_may_deploy_its_arm_template(self) -> None:
        self.write("azure.yaml", "name: x\n")
        self.write("azuredeploy.json", "{}")
        self.write("deploy/deploy_hack.py", 'az("deployment", "group", "create", "-g", group, "azuredeploy.json")\n')
        self.assertEqual([], predeploy_check.static_findings(self.root))

    def test_acr_hostile_dockerfile_and_windows_ownership_calls_are_flagged(self) -> None:
        self.write("Dockerfile", "FROM --platform=$BUILDPLATFORM node:22 AS build\n")
        self.write("src/App/PrivateFiles.cs", "security.SetOwner(owner);\n")
        self.assertEqual(2, len(predeploy_check.static_findings(self.root)))

    def test_clean_scenario_has_no_static_findings(self) -> None:
        self.write("Dockerfile", "FROM node:22 AS build\n")
        self.assertEqual([], predeploy_check.static_findings(self.root))


class CompiledFindingTests(unittest.TestCase):
    def template(self, *, network: bool, role: bool) -> dict:
        properties = {"allowProjectManagement": True}
        if network:
            properties["publicNetworkAccess"] = "Enabled"
        resources = [
            {"type": "Microsoft.CognitiveServices/accounts", "name": "a", "kind": "AIServices",
             "properties": properties},
            {"type": "Microsoft.CognitiveServices/accounts/projects", "name": "a/p", "properties": {}},
        ]
        if role:
            resources.append({"type": "Microsoft.Authorization/roleAssignments", "name": "r", "properties": {
                "roleDefinitionId": predeploy_check.BLOB_CONTRIBUTOR}})
        return {"resources": resources}

    def test_missing_network_access_and_project_storage_role_are_flagged(self) -> None:
        self.assertEqual(2, len(predeploy_check.compiled_findings(self.template(network=False, role=False))))

    def test_complete_foundry_declaration_is_clean(self) -> None:
        self.assertEqual([], predeploy_check.compiled_findings(self.template(network=True, role=True)))


if __name__ == "__main__":
    unittest.main()
