import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import known_issues
import resource_policy

ACCOUNT = "Microsoft.CognitiveServices/accounts"


def foundry(chained: bool, allow_projects: bool = True) -> dict:
    return {"resources": {
        "account": {"type": ACCOUNT, "kind": "AIServices",
                    "properties": {"allowProjectManagement": allow_projects}},
        "model": {"type": f"{ACCOUNT}/deployments", "dependsOn": ["account"]},
        "project": {"type": f"{ACCOUNT}/projects", "dependsOn": ["account", "model" if chained else "account"]},
        "existing": {"type": "Microsoft.Storage/storageAccounts", "existing": True},
    }}


class KnownIssuesTests(unittest.TestCase):
    def test_register_covers_every_allowed_type(self):
        problems = known_issues.check_register(known_issues.load_register(), resource_policy.load_policy())
        self.assertEqual([], problems)

    def test_uncovered_type_and_disallowed_type_are_reported(self):
        item = dict(known_issues.load_register()[0], resourceTypes=["Microsoft.Sql/servers"])
        policy = {"resourceTypes": {ACCOUNT: {}}}
        problems = known_issues.check_register([item], policy)
        self.assertTrue(any("not in the allowed list" in problem for problem in problems))
        self.assertIn(f"uncovered type: {ACCOUNT}", problems)

    def test_template_selects_only_used_types(self):
        nested = {"resources": [{"type": "Microsoft.Resources/deployments",
                                 "properties": {"template": foundry(True)}}]}
        services = {item["service"] for item in known_issues.select(
            known_issues.load_register(), types=known_issues.used_types(nested))}
        self.assertIn("foundry", services)
        self.assertNotIn("storage", services)

    def test_unchained_foundry_writes_and_missing_project_flag_fail(self):
        self.assertEqual([], known_issues.check_template(foundry(True)))
        self.assertIn("dependsOn", known_issues.check_template(foundry(False))[0])
        self.assertIn("allowProjectManagement", known_issues.check_template(foundry(True, False))[0])


if __name__ == "__main__":
    unittest.main()
