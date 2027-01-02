"""Tests for the photo index. Standard library only.

    python test_photos.py
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
sys.dont_write_bytecode = True
import find  # noqa: E402
import photos  # noqa: E402

INDEX = photos.load()
LIB = find.load()
SEARCHES = {"dentist": "dental-chair", "lawyer": "law-library", "data center": "server-room", "TV cameras": "tv-studio",
            "car insurance claim": "insurance-claims", "microscope": "science-lab", "pizza restaurant": "restaurant-kitchen",
            "trucks and freight": "trucks", "city council": "city-hall", "wind farm": "wind-turbines", "bakery": "bakery",
            "warehouse logistics": "warehouse", "books": "bookshelves", "nurse and patient": "hospital-room",
            "a photo of an IT help desk": "call-center-desk", "stock market": "trading-screens", "construction crane": "construction-site"}


class Photos(unittest.TestCase):
    def test_every_photo_is_described_and_present(self):
        for key, item in INDEX["photos"].items():
            self.assertGreater(len(item["shows"].split()), 7, key)
            for size in ("hero", "card"):
                data = (ROOT / "assets/images" / item[size]).read_bytes()
                self.assertEqual((data[:4], data[8:12]), (b"RIFF", b"WEBP"), key)

    def test_every_business_has_a_photo(self):
        self.assertEqual(set(INDEX["forBusinessType"]), set(LIB["businessTypes"]))
        self.assertEqual(set(INDEX["forSector"]), set(LIB["verticals"]))
        self.assertEqual(set(INDEX["forIndustry"]), set(LIB["industries"]))
        self.assertEqual(set(INDEX["forBusinessPattern"]), set(LIB["patterns"]))

    def test_four_different_photos_for_every_scenario(self):
        for name in [*LIB["businessTypes"], *LIB["verticals"], *LIB["industries"], "answer questions faster"]:
            business, _ = find.choose_business(name, None)
            for pattern in LIB["patterns"]:
                chosen = photos.choose(business, pattern)
                self.assertEqual(len(set(chosen.values())), 4, (name, pattern))

    def test_business_type_comes_first(self):
        for name, key in INDEX["forBusinessType"].items():
            if LIB["businessTypes"][name]["vertical"]:
                self.assertEqual(find.build_sheet(name)["pictures"]["hero"], f"photo-{key}", name)

    def test_default(self):
        sheet = find.build_sheet("Answer questions faster")
        self.assertEqual(sheet["pictures"]["hero"], "photo-people-generic-business")
        self.assertEqual(set(sheet["picturesShow"]), {"hero", "story", "signin", "agent"})

    def test_search(self):
        for text, expected in SEARCHES.items():
            self.assertEqual(photos.search(text)[0]["id"], expected, text)

    def test_use_one_photo(self):
        with tempfile.TemporaryDirectory() as folder:
            scenario = Path(folder)
            with self.assertRaises(ValueError):
                photos.use("dental-chair", "hero", scenario)
            (scenario / photos.WEB).mkdir(parents=True)
            written = photos.use("dental-chair", "hero", scenario)
            self.assertEqual(written.read_bytes(), (ROOT / "assets/images/photo-dental-chair-hero.webp").read_bytes())
            self.assertIn("AI-GENERATED", (written.parent / "AI-GENERATED.txt").read_text("utf-8"))
            for name in ("photo-studio", "photo-photo-studio", "photo-dental-chair"):
                self.assertTrue(photos.use(name, "story", scenario).is_file())
            with self.assertRaises(ValueError):
                photos.use("not-a-photo", "hero", scenario)

    def test_marked_as_ai_generated(self):
        self.assertIn("AI-generated", INDEX["source"])
        self.assertTrue(INDEX["approvedBy"])


if __name__ == "__main__":
    unittest.main()
