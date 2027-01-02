"""Verify the bounded metadata-warning classification without Azure calls."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from deployment_observations import foundry_metadata_warning


class FoundryMetadataWarningTests(unittest.TestCase):
    def setUp(self) -> None:
        flags = ["Microsoft.CognitiveServices/LegalTerms.TextAnalytics.TAForHealthRAITermsAccepted"]
        before = {
            "kind": "AIServices",
            "properties": {"armFeatures": flags, "disableLocalAuth": True, "allowProjectManagement": True},
        }
        after = copy.deepcopy(before)
        del after["properties"]["armFeatures"]
        after["identity"] = {"type": "SystemAssigned"}
        self.resource = {
            "resourceId": ("/subscriptions/fixture/resourceGroups/fixture"
                           "/providers/Microsoft.CognitiveServices/accounts/ai"),
            "changeType": "Modify", "before": before, "after": after,
        }
        self.delta = {
            "path": "properties.armFeatures", "propertyChangeType": "Delete",
            "before": flags, "after": None, "children": None,
        }

    def test_known_omission_warns_without_rewriting_the_native_evidence(self) -> None:
        original = copy.deepcopy((self.resource, self.delta))
        warning = foundry_metadata_warning(self.resource, self.delta)
        self.assertIsNotNone(warning)
        self.assertIn("unverified warning", warning)
        self.assertIn("verify the parent managed identity", warning)
        self.assertIn("preservation is not proven", warning)
        self.assertEqual(original, (self.resource, self.delta))

    def test_exception_does_not_cover_deletion_unknown_flags_or_explicit_writes(self) -> None:
        cases = []
        resource = copy.deepcopy(self.resource)
        resource["changeType"] = "Delete"
        cases.append((resource, self.delta))
        resource = copy.deepcopy(self.resource)
        resource["resourceId"] += "/projects/child"
        cases.append((resource, self.delta))
        resource = copy.deepcopy(self.resource)
        resource["after"]["properties"]["armFeatures"] = None
        cases.append((resource, self.delta))
        for field, value in (("path", "properties.disableLocalAuth"), ("propertyChangeType", "Modify"),
                             ("before", ["unknown-acceptance"]), ("before", [{}]), ("after", [])):
            cases.append((self.resource, {**self.delta, field: value}))
        for resource, delta in cases:
            with self.subTest(resource=resource, delta=delta):
                self.assertIsNone(foundry_metadata_warning(resource, delta))

    def test_exception_requires_the_reviewed_identity_and_keyless_project_configuration(self) -> None:
        for field in ("disableLocalAuth", "allowProjectManagement"):
            resource = copy.deepcopy(self.resource)
            resource["after"]["properties"][field] = False
            with self.subTest(field=field):
                self.assertIsNone(foundry_metadata_warning(resource, self.delta))
        resource = copy.deepcopy(self.resource)
        resource["after"]["identity"] = {"type": "None"}
        self.assertIsNone(foundry_metadata_warning(resource, self.delta))


if __name__ == "__main__":
    unittest.main()
