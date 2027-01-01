import datetime
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import default_model
import regions
import resource_policy

TODAY = datetime.date(2027, 1, 1)


def entry(name: str, version: str = "1", agents: str = "true", retires: str = "2029-01-01") -> dict:
    return {"model": {"name": name, "version": version, "lifecycleStatus": "GenerallyAvailable",
                      "capabilities": {"agentsV2": agents, "chatCompletion": "true"},
                      "skus": [{"name": "GlobalStandard"}], "deprecation": {"inference": retires}}}


class DefaultModelTests(unittest.TestCase):
    def test_newest_full_model_per_region(self) -> None:
        offers = {
            "eastus": [entry("gpt-6.1-sol"), entry("gpt-6.2-mini"), entry("gpt-6.3-astra"),
                       entry("gpt-6.4-sol", agents="false"), entry("gpt-7", retires="2027-03-01"),
                       entry("gpt-6.5-sol")],
            "northeurope": [entry("gpt-5.5")],
            "nowhere": [],
        }
        pinned = default_model.choose(offers, TODAY, {"gpt-6.5-sol"})
        self.assertEqual("gpt-6.1-sol", pinned["default"]["name"])
        self.assertEqual({"northeurope": {"name": "gpt-5.5", "version": "1"}}, pinned["regions"])
        self.assertEqual(["nowhere"], pinned["unavailable"])

    def test_new_tier_names_stop_instead_of_guessing(self) -> None:
        with self.assertRaisesRegex(ValueError, "gpt-7-nova"):
            default_model.choose({"eastus": [entry("gpt-6.1-sol"), entry("gpt-7-nova")]}, TODAY, set())

    def test_policy_checks_every_pinned_model(self) -> None:
        template = {
            "variables": {
                "$fxv#0": {"default": {"name": "gpt-6.1-sol"}, "regions": {"x": {"name": "o3"}},
                           "unavailable": ["eastus"]},
                "pinned": "[variables('$fxv#0')]",
                "choice": "[coalesce(tryGet(variables('pinned').regions, variables('location')), "
                          "variables('pinned').default)]",
            },
            "resources": [{"type": "Microsoft.CognitiveServices/accounts/deployments",
                           "sku": {"name": "GlobalStandard", "capacity": 50},
                           "properties": {"model": {"name": "[variables('choice').name]"}}}],
        }
        self.assertIn("eastus", regions.blocked(template))
        with self.assertRaisesRegex(ValueError, "o3"):
            resource_policy.validate_template(template)


if __name__ == "__main__":
    unittest.main()
