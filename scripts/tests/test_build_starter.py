"""The starter builder keeps answers out of participant data and drafts traceable requirements."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_starter
import scenario_contracts

PINNED = {"resolved": "2027-01-01", "default": {"name": "gpt-9-sol", "version": "1"},
          "regions": {}, "unavailable": ["atlantis"]}


class BuildStarterTests(unittest.TestCase):
    def setUp(self) -> None:
        patcher = patch.object(build_starter.default_model, "resolve", return_value=PINNED)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.scenario = Path(self.temp.name)
        for name, content in {
            "input/brief.md": "# Orders assistant\nHelp store staff find delayed orders.\n",
            "input/data/orders.csv": "orderId,status\nA-1,Open\nA-2,Late\n",
            "input/data/stores.json": '[{"storeId": 1}]',
            "input/coach/answers.csv": "orderId\nA-2\n",
            "input/request.json": "{}",
        }.items():
            path = self.scenario / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")

    def test_app_starter_uploads_only_participant_data_and_records_provenance(self) -> None:
        report = build_starter.build(self.scenario, "app", False, {})
        self.assertEqual(["data/orders.csv", "data/stores.json"], [item["path"] for item in report["data"]])
        self.assertEqual(2, report["data"][0]["rows"])
        self.assertEqual({"coach/answers.csv", "request.json"}, {item["path"] for item in report["excluded"]})
        self.assertFalse((self.scenario / "data/participant/answers.csv").exists())
        self.assertTrue((self.scenario / "src/FbcHackApp.Web/Services/DataCatalog.cs").is_file())
        self.assertEqual("deploy-viewer", scenario_contracts.validate_lifecycle(self.scenario)[-2])
        entries = scenario_contracts.validate_record(self.scenario)
        self.assertEqual("Orders assistant", entries[0]["statement"])
        with self.assertRaises(FileExistsError):
            build_starter.build(self.scenario, "app", False, {})

    def test_agent_only_and_non_fbc_requests(self) -> None:
        report = build_starter.build(self.scenario, "agents", False, {})
        self.assertFalse((self.scenario / "src").exists())
        self.assertIn("Agent-only", (self.scenario / "infra/main.bicep").read_text(encoding="utf-8"))
        self.assertEqual("agents", json.loads((self.scenario / "starter-report.json").read_text())["mode"])
        self.assertEqual([], report["problems"])
        self.assertEqual("gpt-9-sol", report["model"]["name"])
        self.assertIn("atlantis", json.loads((self.scenario / "infra/blocked-regions.json").read_text()))
        with self.assertRaisesRegex(ValueError, "m365-challenge-builder"):
            build_starter.build(self.scenario, "app", True, {"hackType": "m365-copilot"})


if __name__ == "__main__":
    unittest.main()
