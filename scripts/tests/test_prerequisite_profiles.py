"""Verify shared dependency profiles and stage-specific diagnostic results."""

from __future__ import annotations

import itertools
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_prerequisites as checker
import prerequisite_profiles as profiles

ROOT = Path(__file__).resolve().parents[2]


def report_fixture(services: list[str], failed: str | None = None) -> dict:
    profile = profiles.plan(services)
    identifiers = sorted({tool for tools in profile["stages"].values() for tool in tools})
    return {
        "profileVersion": profiles.VERSION, "services": profile["services"], "buildMode": profile["buildMode"],
        "localFunctions": False, "plan": profile,
        "checks": [{"id": key, "name": key, "ok": key != failed, "detail": "Synthetic check"} for key in identifiers],
        "ready": failed is None,
    }


class ProfileTests(unittest.TestCase):
    def test_creation_checks_require_only_schema_and_policy_tools(self) -> None:
        for failed in ("python", "azure-cli", "bicep"):
            report = report_fixture(["foundry"], failed)
            for stage in ("bicep", "local-validation"):
                with self.subTest(failed=failed, stage=stage):
                    self.assertEqual([failed], [item["id"] for item in profiles.stage_failures(report, stage)])
            self.assertEqual([], profiles.stage_failures(report, "requirements"))
        for stage in ("bicep", "local-validation"):
            self.assertEqual({"python", "azure-cli", "bicep"},
                             set(profiles.plan(["foundry"])["stages"][stage]))

    def test_nuget_metadata_probe_is_optional_full_diagnostics_not_duplicate_restore(self) -> None:
        profile = profiles.plan(["foundry"], purpose="full")
        planned = next(item for item in checker.planned_checks(profile) if item["id"] == "nuget-https")
        self.assertEqual(["local-validation"], planned["stages"])
        self.assertEqual("not-checked", planned["state"])
        self.assertNotIn("nuget-https", {
            item["id"] for item in checker.planned_checks(profiles.plan(["foundry"]))
        })

    def test_every_catalog_service_has_a_profile_and_pairwise_selection_is_a_union(self) -> None:
        catalog = json.loads((ROOT / "portal" / "catalog.json").read_text(encoding="utf-8"))
        services = [item["id"] for item in catalog["services"]]
        self.assertLessEqual(set(services), set(profiles.SERVICE_REQUIREMENTS))
        for left, right in itertools.combinations(services, 2):
            combined = profiles.plan([left, right])
            for stage, tools in combined["stages"].items():
                expected = set(profiles.plan([left])["stages"][stage]) | set(
                    profiles.plan([right])["stages"][stage],
                )
                self.assertEqual(expected, set(tools), (left, right, stage))
                self.assertEqual(len(tools), len(set(tools)))

    def test_docker_is_for_local_image_operations_not_scaffolding(self) -> None:
        profile = profiles.plan(["container-apps"])
        for stage in ("requirements", "architecture", "diagrams", "bicep", "application"):
            self.assertNotIn("docker", profile["stages"][stage])
        self.assertEqual("remote", profile["buildMode"])
        self.assertNotIn("docker", profile["stages"]["local-validation"])
        self.assertNotIn("docker", profile["stages"]["deployment"])
        self.assertNotIn("docker", profiles.plan(["app-service"])["stages"]["local-validation"])
        self.assertNotIn("docker", profiles.plan(["container-apps"], "remote")["stages"]["local-validation"])
        local = profiles.plan(["container-apps"], "local")
        self.assertNotIn("docker", local["stages"]["local-validation"])
        self.assertIn("docker", local["stages"]["deployment"])

    def test_explicit_sdk_image_build_requires_dotnet_but_not_docker(self) -> None:
        profile = profiles.plan(["container-apps"], "sdk")
        for stage in ("local-validation", "deployment"):
            self.assertNotIn("docker", profile["stages"][stage])
        self.assertNotIn("dotnet", profile["stages"]["local-validation"])
        self.assertIn("dotnet", profile["stages"]["deployment"])
        report = {
            "services": profile["services"], "buildMode": "sdk", "localFunctions": False,
            "checks": [
                {"id": tool, "ok": tool != "dotnet"}
                for tool in sorted({tool for tools in profile["stages"].values() for tool in tools})
            ],
        }
        self.assertEqual(["dotnet"], [item["id"] for item in profiles.stage_failures(report, "deployment")])
        self.assertNotIn("docker", profiles.system_plan()["stages"]["deployment"])

    def test_deployment_and_remote_profiles_do_not_require_local_authoring_stack(self) -> None:
        for purpose in ("builder", "deployment"):
            profile = profiles.plan(["container-apps"], "remote", purpose=purpose)
            required = {tool for tools in profile["stages"].values() for tool in tools}
            self.assertFalse(required & {"docker", "dotnet", "graphviz", "venv", "k6", "nuget-https"})
            self.assertTrue({"python", "azure-cli", "azd", "bicep", "powershell"} <= required)
        remote = profiles.plan(["container-apps"], "remote")
        self.assertEqual([], remote["stages"]["application"])
        self.assertNotIn("dotnet", remote["stages"]["local-validation"])

    def test_optional_functions_host_and_unknown_inputs_are_explicit(self) -> None:
        self.assertNotIn("functions-core-tools", profiles.plan(["functions"])["stages"]["local-validation"])
        self.assertIn("functions-core-tools", profiles.plan(
            ["functions"], local_functions=True,
        )["stages"]["local-validation"])
        for services in ([], ["unknown"], ["foundry", "foundry"], "foundry", [None]):
            with self.subTest(services=services), self.assertRaises(ValueError):
                profiles.plan(services)
        with self.assertRaises(ValueError):
            profiles.plan(["foundry"], local_functions=True)
        with self.assertRaises(ValueError):
            profiles.plan(["foundry"], "unknown")

    def test_missing_duplicate_and_nonboolean_results_never_pass(self) -> None:
        baseline = report_fixture(["container-apps"])
        missing = {**baseline, "checks": [item for item in baseline["checks"] if item["id"] != "graphviz"]}
        self.assertEqual(["graphviz"], [item["id"] for item in profiles.stage_failures(missing, "diagrams")])
        for checks in (
            baseline["checks"] + [baseline["checks"][0]],
            [{**item, "ok": "true"} for item in baseline["checks"]],
        ):
            with self.subTest(checks=checks), self.assertRaisesRegex(ValueError, "Invalid prerequisite"):
                profiles.stage_failures({**baseline, "checks": checks}, "diagrams")


if __name__ == "__main__":
    unittest.main()
