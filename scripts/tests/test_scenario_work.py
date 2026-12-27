"""Verify scenario work reports and dependency tracking stay advisory."""

import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import portal_status
import scenario_work


class ScenarioWorkTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.slug = "test-scenario"
        self.folder = portal_status.scenario_state(self.root, self.slug)

    def put(self, item_id: str, **kwargs: object) -> dict:
        arguments = {
            "stage": "application", "state": "pending", "scope": "local",
            "summary": item_id, "dependencies": [],
        }
        arguments.update(kwargs)
        return scenario_work.put(self.root, self.slug, item_id, **arguments)

    def ready(self) -> list[str]:
        value = scenario_work.read(self.folder, self.slug)
        return [item["id"] for item in scenario_work.ready_items(value)]

    def test_dependencies_block_reported_readiness_and_reopened_ancestors_invalidate_it(self) -> None:
        self.put("design", state="completed", evidence="Reviewed design")
        self.put("code", state="completed", dependencies=["design"], evidence="Tests passed")
        self.put("validate", dependencies=["code"])
        self.assertEqual(["validate"], self.ready())
        self.put("design", state="in_progress")
        self.assertEqual(["design"], self.ready())
        with self.assertRaisesRegex(ValueError, "reported dependencies"):
            self.put("validate", state="completed", dependencies=["code"], evidence="Passed")
        self.assertEqual("pending", scenario_work.read(self.folder, self.slug)["items"]["validate"]["state"])

    def test_blocked_and_decision_items_are_not_ready(self) -> None:
        self.put("decision", scope="user-decision")
        self.put("permissions", state="blocked", scope="azure-read", next_action="User: authorize specific reads.")
        self.put("superseded", state="cancelled")
        self.put("dependent", dependencies=["superseded"])
        self.put("local-tests")
        self.assertEqual(["local-tests"], self.ready())
        with self.assertRaisesRegex(ValueError, "Next action"):
            self.put("permissions", state="blocked")
        with self.assertRaisesRegex(ValueError, "Evidence"):
            self.put("local-tests", state="completed")

    def test_summary_reconciles_reopened_dependencies_without_claiming_authority(self) -> None:
        self.put("design", state="completed", evidence="Reviewed design")
        self.put("code", state="completed", dependencies=["design"], evidence="Tests passed")
        self.put("validate", dependencies=["code"])
        self.put("cloud-write", scope="azure-write")
        self.put("decision", scope="user-decision")
        self.put("superseded", state="cancelled")
        self.put("dependent", dependencies=["superseded"])
        description = scenario_work.describe(scenario_work.read(self.folder, self.slug))
        self.assertEqual({"completed": 2, "remaining": 4, "readyLocal": 1, "blocked": 1},
                         description["summary"])
        self.put("design", state="pending")
        path = self.folder / scenario_work.FILE
        before = path.read_bytes()
        description = scenario_work.describe(scenario_work.read(self.folder, self.slug))
        self.assertEqual({"completed": 0, "remaining": 6, "readyLocal": 1, "blocked": 3},
                         description["summary"])
        code = next(item for item in description["items"] if item["id"] == "code")
        self.assertEqual("completed", code["state"])
        self.assertFalse(code["reportedCompleted"])
        self.assertEqual(["design"], code["blockedBy"])
        self.assertEqual(before, path.read_bytes())

    def test_missing_dependencies_and_cycles_fail_without_replacing_saved_state(self) -> None:
        self.put("first")
        self.put("second", dependencies=["first"])
        before = (self.folder / scenario_work.FILE).read_bytes()
        with self.assertRaisesRegex(ValueError, "cycles"):
            self.put("first", dependencies=["second"])
        with self.assertRaisesRegex(ValueError, "dependencies"):
            self.put("first", dependencies=["missing"])
        self.assertEqual(before, (self.folder / scenario_work.FILE).read_bytes())

    def test_scenario_isolation_invalid_content_and_cli(self) -> None:
        self.put("first")
        other = portal_status.scenario_state(self.root, "other")
        self.assertEqual([], scenario_work.ready_items(scenario_work.read(other, "other")))
        out = io.StringIO()
        with (patch.object(scenario_work, "ROOT", self.root),
              patch.object(sys, "argv", ["scenario_work.py", self.slug, "list"]),
              patch.object(sys, "stdout", out)):
            self.assertEqual(0, scenario_work.main())
        self.assertEqual(["first"], json.loads(out.getvalue())["reportedReady"])
        portal_status.write_json(self.folder / scenario_work.FILE,
                                 {"schemaVersion": 1, "projectSlug": "other", "items": {}})
        with self.assertRaisesRegex(ValueError, "scenario"):
            scenario_work.read(self.folder, self.slug)
        value = {"schemaVersion": 1, "projectSlug": self.slug, "items": {
            "first": {
                "stage": "application", "state": "pending", "scope": "local", "summary": "First",
                "dependsOn": [], "updatedAtUtc": "now", "id": "misleading",
            },
        }}
        with self.assertRaisesRegex(ValueError, "unsupported fields"):
            scenario_work.validate(value, self.slug)


if __name__ == "__main__":
    unittest.main()
