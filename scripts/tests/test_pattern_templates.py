from __future__ import annotations

import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SCRIPTS))

import assemble_templates
import pattern_templates as templates

HAS_BICEP = bool(shutil.which("bicep")) or (Path.home() / ".azure" / "bin" / "bicep.exe").is_file()


class PatternTemplateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.index = templates.load_index()

    def test_every_pattern_and_combination_has_a_template_and_every_named_file_exists(self) -> None:
        self.assertEqual([], templates.static_problems(self.index))
        ids = set(self.index["patterns"]) | set(self.index["combinations"])
        self.assertEqual(ids, {path.stem for path in (templates.ROOT / "reusable templates" / "pattern-deployments")
                               .glob("*.json")})
        self.assertTrue(all(item["status"] == "ready" for item in {**self.index["patterns"],
                                                                   **self.index["combinations"]}.values()))

    def test_a_missing_parameter_file_or_a_wrong_file_name_in_the_index_fails(self) -> None:
        broken = copy.deepcopy(self.index)
        broken["patterns"]["P04"]["parameterFile"] = "reusable templates/pattern-deployments/missing.json"
        broken["modules"]["state"]["file"] = "reusable templates/azure-foundation/infra/modules/nothing.bicep"
        broken["patterns"]["P02"]["page"] = "references/orchestration/nothing.md"
        problems = " ".join(templates.static_problems(broken))
        self.assertIn("P04 has no parameter file", problems)
        self.assertIn("Module state names", problems)
        self.assertIn("P02 names page", problems)

    def test_a_parameter_file_that_differs_from_the_index_is_reported(self) -> None:
        changed = copy.deepcopy(self.index)
        changed["patterns"]["P01"]["settings"] = {"includeSearch": True}
        self.assertIn("P01: the parameter file differs", " ".join(templates.static_problems(changed)))

    def test_switches_follow_the_plan_and_every_module_is_reachable(self) -> None:
        self.assertEqual({"includeEventFunction": True, "patternAccess": ["projectModelAccess"]},
                         templates.switch_values(["P14"], self.index))
        self.assertEqual({"includeSearch": True, "patternAccess": ["foundrySearchAccess", "projectModelAccess",
                                                                    "searchModelAccess"]},
                         templates.switch_values(["K2"], self.index))
        every = {}
        for identifier in self.index["patterns"]:
            every.update(templates.switch_values([identifier], self.index))
        self.assertTrue({"includeAgentState", "includeEventFunction", "includeGithubIdentity",
                         "githubMonitoringAccess", "includeSearch", "patternAccess"} <= set(every))

    @unittest.skipUnless(HAS_BICEP, "Needs the installed Bicep compiler")
    def test_switches_compile_against_both_bases_and_a_wrong_switch_does_not(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            for identifier in ("P15", "C9", "K2"):
                for base in self.index["bases"].values():
                    self.assertIsNone(templates.compile_parameters(
                        identifier, templates.switch_values([identifier], self.index), base["template"], Path(folder)))
            self.assertIn("BCP033", templates.compile_parameters(
                "bad", {"includeEventFunction": "yes"}, self.index["bases"]["app"]["template"], Path(folder)))

    def test_apply_sets_the_scenario_defaults_and_is_safe_to_repeat(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            scenario = Path(folder) / "demo"
            (scenario).mkdir()
            assemble_templates.assemble(scenario, ["foundation"])
            (scenario / "build-sheet.json").write_text(json.dumps({"deployment": {"patterns": ["C3"]}}), encoding="utf-8")
            self.assertEqual(["main.bicep", "coach.bicep"], templates.apply(scenario, self.index))
            main = (scenario / "infra" / "main.bicep").read_text(encoding="utf-8")
            self.assertIn("param includeSearch bool = true", main)
            self.assertIn("param patternAccess string[] = ['agentPublisher', 'foundrySearchAccess', "
                          "'projectModelAccess', 'searchModelAccess']", main)
            self.assertEqual([], templates.apply(scenario, self.index))

    def test_agent_only_workspaces_receive_the_modules(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            scenario = Path(folder) / "agents"
            scenario.mkdir()
            assemble_templates.assemble(scenario, ["agent-foundation"])
            for name in ("patterns", "pattern-access", "agent-state", "event-function", "github-identity"):
                self.assertTrue((scenario / "infra" / "modules" / f"{name}.bicep").is_file(), name)


if __name__ == "__main__":
    unittest.main()
