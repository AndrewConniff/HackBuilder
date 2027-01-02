"""Tests for the industry library. No Azure and no internet.

    python test_library.py
"""

import csv
import io
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT.parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
import add_photo  # noqa: E402
import apply_images  # noqa: E402
import find  # noqa: E402

LIB = find.load()
IMAGES = json.loads((ROOT / "assets" / "images.json").read_text(encoding="utf-8"))
PATTERNS = ROOT.parent / "foundry-agent-patterns"
BRIEFS = {
    "A hotel chain loses time with room repairs": "BP06", "city council permits": "BP17",
    "Room repairs take too long in our hotels": "BP06", "Airports must answer more passenger complaints": "BP01",
    "Our bakery types every order by hand": "BP07", "Students apply for grants at our university": "BP17",
    "A museum needs better labels for its online shop": "BP20", "Wind farm alarms come in at night": "BP15",
    "Doctors write long reports after each visit": "BP09", "A charity looks for new funding proposals": "BP24",
    "A bank must prove its controls to the auditor": "BP12", "Truck drivers hand over notes at shift change": "BP28",
    "Farm wants to diagnose crop disease from photos": "BP27",
    "An insurance company wants to speed up car damage claims": "BP03", "university student tutor": "BP16",
    "Our HR team answers the same questions": "BP26", "electric utility outage alarms": "BP15",
    "airline maintenance technicians troubleshoot faults": "BP05",
    "compare supplier contracts for a construction company": "BP19",
    "Nurses lose details at shift handover in our hospital": "BP28",
    "A bank gets too many calls about cards and loans": "BP01", "Fill open nursing shifts": "BP14",
    "Supermarket shoppers cannot find the right wine": "BP08", "Process invoices for a wholesaler": "BP04",
    "drug maker batch deviations": "BP25", "Find new suppliers for a car maker": "BP22",
    "telecom call transcripts quality review": "BP11", "software company writes proposals": "BP24",
    "Retail managers ask about sales figures": "BP21", "online shop product descriptions": "BP20",
}


class Data(unittest.TestCase):
    def test_industries_match_the_repository_list(self):
        path = REPO / "microsoft_industry_verticals.csv"
        if not path.is_file():
            self.skipTest("Not inside the HackBuilder repository")
        rows = {(row["Industry"], row["Vertical"]) for row in csv.DictReader(io.StringIO(path.read_text("utf-8-sig")))}
        self.assertEqual(rows, {(item["industry"], name) for name, item in LIB["verticals"].items()})

    def test_services_are_allowed(self):
        path = REPO / ".github/skills/hack-builder-workflow/assets/allowed-azure-resources.json"
        if not path.is_file():
            self.skipTest("Not inside the HackBuilder repository")
        allowed = set(json.loads(path.read_text("utf-8"))["serviceIds"])
        for item in LIB["patterns"].values():
            self.assertLessEqual(set(item["services"]), allowed, item["id"])

    def test_references_are_complete(self):
        for item in [*LIB["verticals"].values(), *LIB["businessTypes"].values(), *LIB["stories"]]:
            self.assertLessEqual(set(item["patterns"]), set(LIB["patterns"]))
        for name, item in LIB["businessTypes"].items():
            self.assertTrue(item["vertical"] is None or item["vertical"] in LIB["verticals"], name)
        for key in LIB["patterns"]:
            self.assertTrue(any(key in story["patterns"] for story in LIB["stories"]), key)

    def test_design_patterns_exist(self):
        if not PATTERNS.is_dir():
            self.skipTest("foundry-agent-patterns is not installed")
        index = json.loads((PATTERNS / "references/deployment-index.json").read_text("utf-8"))
        for item in [*LIB["patterns"].values(), *LIB["workloads"].values()]:
            self.assertLessEqual(set(item["patterns"]), set(index["patterns"]), item["id"])
            self.assertIn(item["combination"], index["combinations"])

    def test_links(self):
        for story in LIB["stories"]:
            self.assertRegex(story["url"], r"^https://www\.microsoft\.com/[a-z-]+/customers/story/\d+")
        for item in LIB["workloads"].values():
            self.assertTrue(item["url"].startswith("https://learn.microsoft.com/"))

    def test_page_links_open(self):
        for page in ROOT.rglob("*.md"):
            text = page.read_text(encoding="utf-8")
            for target in re.findall(r"\]\((?!https?:)([^)#]+)(?:#[^)]*)?\)", text):
                self.assertTrue((page.parent / target).resolve().exists(), f"{page.name}: {target}")


class Pictures(unittest.TestCase):
    def test_every_key_has_both_files(self):
        for key, item in IMAGES["images"].items():
            for size in ("hero", "card"):
                data = (ROOT / item[size]).read_bytes()
                self.assertEqual((data[:4], data[8:12]), (b"RIFF", b"WEBP"), key)

    def test_every_entry_has_a_picture(self):
        for group in ("industries", "verticals", "businessTypes", "patterns"):
            for name, item in LIB[group].items():
                self.assertIn(item["image"], IMAGES["images"], name)

    def test_no_loose_files(self):
        listed = {Path(item[size]).name for item in IMAGES["images"].values() for size in ("hero", "card")}
        self.assertEqual(listed, {path.name for path in (ROOT / "assets/images").iterdir()})
        self.assertIn("Microsoft Corporation", (ROOT / "assets" / apply_images.LICENCE).read_text("utf-8"))


class Lookup(unittest.TestCase):
    def test_sample_briefs(self):
        for text, expected in BRIEFS.items():
            self.assertEqual(find.build_sheet(text)["story"]["id"], expected, text)

    def test_every_name_finds_itself(self):
        for name, item in LIB["businessTypes"].items():
            result, _ = find.choose_business(name, None)
            if item["vertical"]:
                self.assertEqual(result["industry"], LIB["verticals"][item["vertical"]]["industry"], name)
                self.assertEqual(result["businessType"], name)

    def test_default_without_industry(self):
        sheet = find.build_sheet("Answer questions faster")
        self.assertTrue(sheet["business"]["isDefault"])
        self.assertEqual(sheet["pictures"]["hero"], "photo-people-generic-business")

    def test_given_industry_wins(self):
        sheet = find.build_sheet("bakery orders", "Energy & Resources")
        self.assertEqual(sheet["business"]["industry"], "Energy & Resources")
        self.assertTrue(any("Bakery" in note for note in sheet["askTheUser"]))

    def test_questions_for_the_user(self):
        self.assertTrue(any("nearest match" in note for note in find.build_sheet("farm")["askTheUser"]))
        self.assertTrue(any("Skillable" in note for note in find.build_sheet("university")["askTheUser"]))

    def test_unknown_pattern_stops(self):
        with self.assertRaises(ValueError):
            find.build_sheet("bank", pattern="BP99")

    def test_deployment_plan_is_included(self):
        if not PATTERNS.is_dir():
            self.skipTest("foundry-agent-patterns is not installed")
        for key in LIB["patterns"]:
            self.assertTrue(find.build_sheet("bank", pattern=key)["deployment"]["template"].endswith(".bicep"))


class Apply(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.scenario = Path(folder.name)
        (self.scenario / apply_images.WEB).mkdir(parents=True)

    def files(self):
        return {path.name: path.read_bytes() for path in (self.scenario / apply_images.FOLDER).iterdir()}

    def test_fills_the_slots_and_is_repeatable(self):
        result = apply_images.apply(self.scenario, "A hotel chain loses time with room repairs")
        first = self.files()
        self.assertEqual(set(first), {"hero.webp", "story.webp", "signin.webp", "agent.webp", "story.txt",
                                      apply_images.AI_NOTICE})
        self.assertTrue(result["aiGenerated"])
        self.assertIn("AI-generated", first[apply_images.AI_NOTICE].decode("utf-8"))
        self.assertEqual(result["pictures"]["hero"], "photo-hotel-room")
        apply_images.apply(self.scenario, "A hotel chain loses time with room repairs")
        self.assertEqual(first, self.files())
        apply_images.apply(self.scenario, "a bank")
        self.assertNotEqual(first["hero.webp"], self.files()["hero.webp"])

    def test_the_declaration_follows_what_is_used(self):
        target = self.scenario / apply_images.FOLDER
        target.mkdir(parents=True)
        self.assertTrue(apply_images.declare(target, ["photo-hotel-room"]))
        self.assertFalse(apply_images.declare(target, ["industry-healthcare-life-sciences"]))
        self.assertFalse((target / apply_images.AI_NOTICE).exists())
        self.assertTrue((target / apply_images.LICENCE).is_file())
        self.assertTrue(apply_images.declare(target, ["industry-healthcare-life-sciences", "photo-hotel-room"]))
        self.assertTrue((target / apply_images.AI_NOTICE).is_file() and (target / apply_images.LICENCE).is_file())

    def test_agent_only_hack_is_refused(self):
        with tempfile.TemporaryDirectory() as folder, self.assertRaises(ValueError):
            apply_images.apply(Path(folder), "bank")


class Photos(unittest.TestCase):
    def test_sources_that_are_not_allowed(self):
        for source in ("Microsoft 365 stock images", "PowerPoint stock", "Premium creative content",
                       "https://www.microsoft.com/en/customers/story/1", "customer story", "Getty Images"):
            with self.assertRaises(ValueError, msg=source):
                add_photo.add("industry-government", Path("none.jpg"), source, "terms", "name")

    def test_approved_photo_replaces_the_artwork(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow is not installed")
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "assets/photos").mkdir(parents=True)
            (root / "assets/images.json").write_text(json.dumps(IMAGES), encoding="utf-8")
            Image.new("RGB", (2400, 1600), "navy").save(root / "photo.jpg")
            Image.new("RGB", (300, 200), "navy").save(root / "small.jpg")
            entry = add_photo.add("industry-government", root / "photo.jpg", "Brand Central, asset 1", "terms", "name", root)
            with Image.open(root / entry["hero"]) as image:
                self.assertEqual(image.size, (1600, 480))
            with self.assertRaises(ValueError):
                add_photo.add("industry-government", root / "small.jpg", "Brand Central, asset 1", "terms", "name", root)

    def test_bad_input_gives_a_message(self):
        with redirect_stderr(io.StringIO()) as shown:
            self.assertEqual(find.main(["bank", "--pattern", "BP99"]), 1)
        self.assertIn("BP99", shown.getvalue())


if __name__ == "__main__":
    unittest.main()
