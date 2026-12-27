"""Focused integration tests for the Copilot-first M365 delivery."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPTS = ROOT / ".github" / "skills" / "copilot-agent-challenge-builder" / "scripts"


def sample_spec():
    personas = [
        {"key": f"p{i}", "label": f"Role {i}", "initials": f"R{i}", "color": "#123456",
         "mission": "Help the team.", "owns": "The work.", "can": "Review work.", "cannot": "Skip checks.",
         "short": ["Check work."] * 5}
        for i in range(5)
    ]
    challenges = [
        {
            "n": i, "icon": "book", "title": f"Work {i + 1}", "desc": "Do the work.",
            "minutes": 30, "goal": "Help the team.", "outcomes": ["The team has a result."],
            "requirements": [["Check", "Check the facts."]], "doneWhen": ["The result is checked."],
            "explain": [{"term": "Review", "what": "A review checks work.", "why": "It finds errors."}],
            "work": [{"persona": "p0", "work": "Check the facts.", "evidence": "Show the result."}],
            "hints": [["Hint 1", "Check the facts."], ["Hint 2", "Review the record."],
                      ["Hint 3", "Compare the result."]], "coach": {
                "objective": "Check the result.", "evidence": ["The team shows the result."],
            },
        }
        for i in range(5)
    ]
    return {
        "experience": {"name": "Example", "slug": "example", "brand": "Example", "org": "Example",
                       "footer": "Illustrative data.", "session_minutes": 180, "mode": "copilot"},
        "story": {"headline": "Help the team", "hero": "Help the team.", "lede": "Do the work.",
                  "scenario": "The team needs help."},
        "personas": personas, "challenges": challenges, "agent": None, "skills": [],
        "coach": {"title": "Coach"}, "finish": {"summary": "The work is done.", "regression": ["Check the result."],
                                                   "debrief": ["What worked?"]},
        "data": {"files": [], "docs": [], "packets": []},
        "diagram": {"nodes": [
            {"id": "c", "kind": "copilot", "title": "Copilot", "ch": 0},
            {"id": "l", "kind": "library", "title": "Files", "ch": 0},
            {"id": "r", "kind": "review", "title": "Review", "ch": 1},
            {"id": "o", "kind": "output", "title": "Result", "ch": 2},
            {"id": "s1", "kind": "source", "title": "Extra input", "ch": 3},
            {"id": "s2", "kind": "source", "title": "More input", "ch": 4},
        ], "edges": []},
        "features": [{"name": "Copilot Chat", "kind": "copilot-chat", "status": "ga", "checked": date.today().isoformat(),
                      "source": "https://learn.microsoft.com/en-us/copilot/overview",
                      "license": "Eligible Microsoft 365 license", "availability": "Check tenant rollout"}],
    }


class DualDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run_dir = Path(self.temp.name)
        self.spec_dir = self.run_dir / "spec"
        (self.spec_dir / "data").mkdir(parents=True)
        self.spec = self.spec_dir / "content-spec.json"
        self.write_spec(sample_spec())

    def write_spec(self, value):
        self.spec.write_text(json.dumps(value), encoding="utf-8")

    def run_script(self, name, *args, succeeds=True):
        result = subprocess.run(
            [sys.executable, str(SCRIPTS / name), "--spec", str(self.spec), *map(str, args)],
            cwd=self.run_dir, text=True, capture_output=True, check=False,
        )
        if succeeds:
            self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        else:
            self.assertNotEqual(0, result.returncode)
        return result

    def test_feature_evidence_and_preview_request_are_required(self):
        value = sample_spec()
        value["features"][0]["status"] = "preview"
        self.write_spec(value)
        result = self.run_script("spec.py", succeeds=False)
        self.assertIn("preview requires an explicit request quote", result.stdout)
        value["features"][0]["request_quote"] = "Use this preview feature."
        self.write_spec(value)
        self.run_script("spec.py")

    def test_feature_evidence_must_be_current(self):
        value = sample_spec()
        value["features"][0]["checked"] = "2020-01-01"
        self.write_spec(value)
        result = self.run_script("spec.py", succeeds=False)
        self.assertIn("check current evidence again today", result.stdout)

    def test_copilot_default_requires_feature_evidence(self):
        value = sample_spec()
        del value["experience"]["mode"]
        del value["features"]
        self.write_spec(value)
        result = self.run_script("spec.py", succeeds=False)
        self.assertIn("record the Microsoft sources checked", result.stdout)

    def test_review_draft_marks_both_delivery_formats(self):
        value = sample_spec()
        label = "Draft – scenario not yet approved"
        value["intake"] = {"platform_fit": "direct", "review_draft": True}
        value["story"]["headline"] = f"{label}: Help the team"
        value["coach"]["title"] = f"{label}: Coach"
        self.write_spec(value)
        (self.run_dir / "intake.json").write_text("{}", encoding="utf-8")
        (self.run_dir / "mapping.md").write_text("Mapping", encoding="utf-8")
        (self.run_dir / "intake").mkdir()
        self.run_script("new_gate.py")
        self.run_script("pack.py")
        self.run_script("check_build.py", self.run_dir / "pack")
        learner = self.run_dir / "pack" / "learner"
        self.assertIn(label, (learner / "Coach Instructions" / "99-finale.md").read_text(encoding="utf-8"))
        self.assertIn(label, (learner / "CIE" / "index.html").read_text(encoding="utf-8"))

    def test_both_formats_and_private_coach_boundary(self):
        self.run_script("new_gate.py")
        self.run_script("pack.py", "--zips", self.run_dir / "zips")
        learner = self.run_dir / "pack" / "learner"
        coach = self.run_dir / "pack" / "coach"
        self.assertTrue((learner / "CIE" / "index.html").is_file())
        self.assertEqual(5, len(list((learner / "Challenger Instructions").glob("*.md"))))
        page = (learner / "Challenger Instructions" / "01-challenge-2.md").read_text(encoding="utf-8")
        self.assertIn("Check the facts.", page)
        self.assertNotIn("Agent Builder", page)
        first_page = (learner / "Challenger Instructions" / "00-challenge-1.md").read_text(encoding="utf-8")
        first_cie = (learner / "CIE" / "challenge-1.html").read_text(encoding="utf-8")
        self.assertIn("Check the facts.", first_page)
        self.assertIn("Check the facts.", first_cie)
        self.assertTrue((coach / "build" / "spec" / "gate.json").is_file())
        self.assertFalse(any(learner.rglob("gate.json")))
        self.run_script("check_build.py", self.run_dir / "pack", "--zips", self.run_dir / "zips")
        result = subprocess.run(
            ["node", str(SCRIPTS / "test_unlock.js"), str(learner / "CIE"),
             str(self.spec_dir / "gate.json"), str(self.spec_dir / "deliveries.json")],
            cwd=self.run_dir, text=True, capture_output=True, check=False,
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        environment = os.environ.copy()
        environment["PATH"] = ""
        result = subprocess.run(
            [sys.executable, "-S", str(SCRIPTS / "render_png.py"), str(self.run_dir / "diagrams"),
             "--spec", str(self.spec)], cwd=self.run_dir, env=environment, text=True, capture_output=True, check=False,
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertIn("checked on SVG, not rendered", result.stdout)
        (learner / "CIE" / "gate.json").write_text("{}", encoding="utf-8")
        result = self.run_script("check_build.py", self.run_dir / "pack", succeeds=False)
        self.assertIn("gate secret file in the learner pack", result.stdout)

    def test_agent_and_unrequested_optional_tools_are_rejected_in_default_mode(self):
        value = sample_spec()
        value["challenges"][0]["goal"] = "Build an agent."
        value["features"].append({
            "name": "Cowork", "kind": "other", "status": "ga", "checked": date.today().isoformat(),
            "source": "https://learn.microsoft.com/en-us/copilot/overview",
            "license": "Eligible license", "availability": "Check tenant",
        })
        self.write_spec(value)
        result = self.run_script("spec.py", succeeds=False)
        self.assertIn("cannot require building or using an agent", result.stdout)
        self.assertIn("optional tools require an explicit request quote", result.stdout)

    def test_explicit_cowork_and_preview_can_be_recorded(self):
        value = sample_spec()
        value["features"].append({
            "name": "Cowork", "kind": "other", "status": "preview", "checked": date.today().isoformat(),
            "source": "https://learn.microsoft.com/en-us/copilot/overview", "license": "Eligible license",
            "availability": "Check tenant", "request_quote": "Include the Cowork preview.",
        })
        value["included_tools"] = [{"tool": "Cowork", "quote": "Include the Cowork preview."}]
        self.write_spec(value)
        self.run_script("spec.py")

    def test_existing_agent_spec_can_still_build(self):
        value = sample_spec()
        del value["experience"]["mode"]
        del value["features"]
        value["agent"] = {
            "name": "Helper", "cannot": "Approve work.", "instructions_v1": "Read the team files.",
            "instructions_v3": "Use the records and review each named item in the private guide.",
        }
        value["skills"] = [{
            "name": "FactCheckTool", "challenge": 1, "purpose": "Check the facts.",
            "validation": "Check inputs.", "output": "A checked result.",
            "tests": {"should": "A record.", "should_not": "An unrelated task.", "must_fail": "Missing data."},
            "paste": "VALIDATION: FAIL when the record is missing. Otherwise check the team records carefully.",
        }]
        value["diagram"]["nodes"][0]["kind"] = "agent"
        value["architecture"] = {}
        value["components"] = []
        value["finish"]["demo"] = []
        for challenge in value["challenges"]:
            challenge.update({"diff": "easy", "outcome": "The team has a result.",
                              "schedule_outcome": "The team has a result.", "start": "The team has a file.",
                              "increment": "Check the facts.", "keep": "Keep the file."})
        self.write_spec(value)
        self.run_script("new_gate.py")
        self.run_script("pack.py")
        self.run_script("check_build.py", self.run_dir / "pack")
        self.assertTrue((self.run_dir / "pack" / "coach" / "reference-agent-instructions.txt").is_file())


if __name__ == "__main__":
    unittest.main()
