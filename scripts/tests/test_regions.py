import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import regions
import resource_policy

MAP = {
    "regions": ["eastus", "eastus2", "westus3"],
    "types": {"microsoft.storage/storageaccounts": ["eastus"]},
    "features": {"flex-consumption": [], "apim-basicv2": [], "foundry-agents": ["westus3"]},
    "models": {"gpt-5-mini/GlobalStandard": ["eastus"]},
}
GUARD = (
    "[if(contains(variables('blockedRegions'), toLower(parameters('region'))), "
    "fail(format('Blocked {0}', parameters('region'))), toLower(parameters('region')))]"
)


def storage(location: str) -> dict:
    return {
        "type": "Microsoft.Storage/storageAccounts", "location": location, "kind": "StorageV2",
        "identity": {"type": "SystemAssigned"}, "sku": {"name": "Standard_LRS"},
        "properties": {"accessTier": "Hot", "minimumTlsVersion": "TLS1_2", "allowSharedKeyAccess": False,
                       "allowBlobPublicAccess": False, "supportsHttpsTrafficOnly": True},
    }


def template(location: str, blocked: list | None = None) -> dict:
    result = {"parameters": {"region": {"type": "string"}}, "resources": [storage(location)]}
    if blocked is not None:
        result["variables"] = {"blockedRegions": blocked, "location": GUARD}
    return result


class RegionTests(unittest.TestCase):
    def setUp(self) -> None:
        original = regions.load_map
        regions.load_map = lambda: MAP
        self.addCleanup(setattr, regions, "load_map", original)

    def test_blocked_regions_come_from_types_models_and_features(self) -> None:
        document = {"resources": [
            {"type": "Microsoft.CognitiveServices/accounts/projects"},
            {"type": "Microsoft.CognitiveServices/accounts/deployments", "sku": {"name": "GlobalStandard"},
             "properties": {"model": {"name": "gpt-5-mini"}}},
            {"type": "Microsoft.Storage/storageAccounts", "existing": True},
        ]}
        self.assertEqual(["eastus", "westus3"], regions.blocked(document))

    def test_any_region_is_accepted_unless_blocked(self) -> None:
        resource_policy.validate_template({"resources": [storage("westus3")]})
        resource_policy.validate_template(template("[variables('location')]", ["eastus"]))
        with self.assertRaisesRegex(ValueError, "cannot be deployed to: eastus"):
            resource_policy.validate_template({"resources": [storage("eastus")]})

    def test_region_input_needs_a_complete_guard(self) -> None:
        for document in (template("[parameters('region')]"), template("[resourceGroup().location]"),
                         template("[variables('location')]", [])):
            with self.assertRaisesRegex(ValueError, "blocked-regions guard"):
                resource_policy.validate_template(document)


if __name__ == "__main__":
    unittest.main()
