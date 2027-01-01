import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import coach_fast_track
import skillable_delivery as delivery

LEARNER = """---
lab:
  title: "Ground it"
  module: "Retail agents"
  duration: "40 minutes"
---

# Challenge 2 \u2014 Ground it

## High-level lab steps

1. Upload the catalog.
1. Turn on file search.

## Choose your path

### Step 1 \u2014 Upload the catalog

Text.

## Done when

- [ ] Answers cite the catalog

## Stuck?

<details><summary>Hint 3 \u2014 answer</summary>Add the file search tool.</details>
"""


class CoachFastTrackTests(unittest.TestCase):
    def test_draft_carries_learner_content_and_needs_the_rest_filled(self) -> None:
        page = coach_fast_track.draft("02-ground-it.md", LEARNER)
        for text in ("# Coach fast track, Challenge 2 \u2014 Ground it", "1. Turn on file search.",
                     "- [ ] Answers cite the catalog", "1. Upload the catalog: <EXACT_CLICKS_AND_VALUES_1>",
                     "If still blocked: Add the file search tool."):
            self.assertIn(text, page)
        with self.assertRaisesRegex(ValueError, "unfilled template placeholders"):
            delivery.check_coach_page("02-ground-it.md", LEARNER, page)
        filled = delivery.PLACEHOLDER.sub("Use the catalog.", page)
        delivery.check_coach_page("02-ground-it.md", LEARNER, filled)


if __name__ == "__main__":
    unittest.main()
