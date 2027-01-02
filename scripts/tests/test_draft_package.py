from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))
sys.path.insert(0, str(SCRIPTS.parent / "reusable templates" / "azure-foundation" / "deploy"))

import build_starter
import draft_package
import hack_spec
import hack_workflow
import skillable_delivery as delivery

HAS_BICEP = bool(shutil.which("bicep")) or (Path.home() / ".azure" / "bin" / "bicep.exe").is_file()


@unittest.skipUnless(HAS_BICEP, "Needs the installed Bicep compiler")
class DraftPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.scenario = Path(cls.temporary.name) / "draft-hack"
        (cls.scenario / "input").mkdir(parents=True)
        (cls.scenario / "input" / "brief.md").write_text("A hotel chain loses time with room repairs.\n", encoding="utf-8")
        build_starter.build(cls.scenario, "app", False, {"hackType": "fbc"}, resolve_model=False)
        cls.manifest = draft_package.start(cls.scenario)

    @classmethod
    def tearDownClass(cls) -> None:
        cls.temporary.cleanup()

    def test_every_lane_has_drafts_that_are_labelled_unvalidated(self) -> None:
        draft = self.scenario / draft_package.DRAFT
        names = {part["name"] for part in self.manifest["parts"]}
        self.assertEqual(set(draft_package.part_names()), names)
        self.assertEqual("draft", self.manifest["status"])
        self.assertFalse(self.manifest["validated"])
        for folder in ("Challenger Assets/azuredeploy.json", "Coach Assets/azuredeploy.json", "repository/upload-list.txt",
                       "hack/README.md", "coach-guide/README.md"):
            self.assertTrue((draft / folder).is_file(), folder)
        self.assertIn("DRAFT", (draft / "repository" / "README.md").read_text(encoding="utf-8"))
        self.assertFalse((self.scenario / "packages").exists())

    def test_learner_pages_start_with_what_the_build_sheet_already_answers(self) -> None:
        page = self.scenario / draft_package.DRAFT / "hack" / "Instructions" / "hospitality-travel" / "01-build-the-agent.md"
        text = page.read_text(encoding="utf-8")
        sheet = json.loads((self.scenario / "build-sheet.json").read_text(encoding="utf-8"))
        self.assertIn(sheet["challenges"][1]["goal"], text)
        self.assertNotIn("<ONE_SENTENCE_OBSERVABLE_GOAL>", text)
        self.assertIn("<HIGH_LEVEL_STEP_ONE>", text)
        self.assertEqual("current", draft_package.status(self.scenario)["parts"]["learner-pages"])

    def test_drafts_never_change_the_scenario_fingerprint(self) -> None:
        before = hack_workflow.reference_fingerprint(self.scenario)
        (self.scenario / draft_package.DRAFT / "hack" / "extra.md").write_text("draft text", encoding="utf-8")
        self.assertEqual(before, hack_workflow.reference_fingerprint(self.scenario))

    def test_a_data_change_rebuilds_only_the_data_parts_and_flags_the_coach_steps(self) -> None:
        draft = self.scenario / draft_package.DRAFT
        template = (draft / "Coach Assets" / "azuredeploy.json").stat().st_mtime_ns
        row = next((self.scenario / "data" / "participant").glob("*.json"))
        row.write_text(row.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        self.assertEqual("outdated", draft_package.status(self.scenario)["parts"]["challenger-data"])
        rebuilt, authored = draft_package.refresh(self.scenario)
        self.assertEqual({"challenger-data", "coach-data"}, set(rebuilt))
        self.assertEqual(["coach-guide"], authored)
        self.assertEqual(template, (draft / "Coach Assets" / "azuredeploy.json").stat().st_mtime_ns)
        draft_package.mark(self.scenario, "coach-guide")
        self.assertEqual("current", draft_package.status(self.scenario)["parts"]["coach-guide"])

    def test_a_leak_in_a_draft_is_found_and_promotion_needs_the_scenario_approval(self) -> None:
        spec = hack_spec.load(self.scenario)
        page = self.scenario / draft_package.DRAFT / "hack" / "leak.md"
        page.write_text(spec["tests"][0]["prompt"], encoding="utf-8")
        try:
            self.assertTrue(any("coach test prompt" in problem for problem in draft_package.status(self.scenario)["leaks"]))
            with self.assertRaises(ValueError):
                draft_package.promote(self.scenario)
        finally:
            page.unlink()


if __name__ == "__main__":
    unittest.main()
