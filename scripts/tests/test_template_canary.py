"""Tests for the template canary's safety behavior, without touching Azure."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import template_canary as canary

SUBSCRIPTION = "11111111-1111-1111-1111-111111111111"


def fake_build(folder: Path, mode: str) -> Path:
    scenario = folder / "canary"
    scenario.mkdir(parents=True, exist_ok=True)
    return scenario


class Runner:
    def __init__(self, *, subscription: str = SUBSCRIPTION, provision: int = 0, url: str = "https://app.example") -> None:
        self.calls: list[tuple[str, ...]] = []
        self.subscription, self.provision, self.url = subscription, provision, url

    def __call__(self, *command: str, cwd: Path | None = None) -> tuple[int, str]:
        self.calls.append(command)
        if command[:3] == ("az", "account", "show"):
            return 0, self.subscription
        if command[:3] == ("azd", "provision", "--no-prompt"):
            return self.provision, "ERROR: boom" if self.provision else "ok"
        if command[:3] == ("azd", "env", "get-value"):
            return 0, self.url
        return 0, "principal-id"

    def ran(self, *prefix: str) -> bool:
        return any(call[:len(prefix)] == prefix for call in self.calls)


def options(**changes) -> canary.Options:
    return canary.Options(SUBSCRIPTION, "westus3", **{"confirm": True, **changes})


class CanaryTests(unittest.TestCase):
    def test_without_confirmation_nothing_runs(self) -> None:
        runner = Runner()
        report = canary.run_canary(options(confirm=False), run=runner, build=fake_build)
        self.assertEqual([], runner.calls)
        self.assertFalse(report["executed"])

    def test_a_subscription_mismatch_creates_nothing(self) -> None:
        runner = Runner(subscription="someone-else")
        report = canary.run_canary(options(), run=runner, build=fake_build)
        self.assertFalse(runner.ran("az", "group", "create"))
        self.assertTrue(report["problems"])

    def test_success_checks_the_app_and_tears_the_group_down(self) -> None:
        runner = Runner()
        statuses = {"/Account/Login": 200, "/api/datasets": 401}
        report = canary.run_canary(options(), run=runner, build=fake_build,
                                   get=lambda url: statuses["/" + url.split("/", 3)[3]])
        self.assertTrue(report["ok"])
        self.assertTrue(runner.ran("az", "group", "create"))
        self.assertTrue(runner.ran("azd", "down"))
        self.assertTrue(runner.ran("az", "group", "delete"))

    def test_a_failed_provision_still_tears_down_and_reports_the_error(self) -> None:
        runner = Runner(provision=1)
        report = canary.run_canary(options(), run=runner, build=fake_build, get=lambda url: 200)
        self.assertFalse(report["ok"])
        self.assertIn("boom", " ".join(report["problems"]))
        self.assertTrue(runner.ran("az", "group", "delete"))

    def test_keep_leaves_the_group_and_an_exposed_data_route_fails(self) -> None:
        runner = Runner()
        report = canary.run_canary(options(keep=True), run=runner, build=fake_build, get=lambda url: 200)
        self.assertFalse(report["ok"])
        self.assertFalse(runner.ran("az", "group", "delete"))


if __name__ == "__main__":
    unittest.main()
