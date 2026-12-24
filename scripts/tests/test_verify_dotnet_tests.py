"""Verify the scenario .NET test runner reports actual test execution."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import verify_dotnet_tests as verifier


class VerifyDotnetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.project = Path(self.temporary.name) / "scenario.csproj"
        self.project.write_text("<Project />", encoding="utf-8")

    def run_with(self, counters: str | None, returncode: int = 0) -> tuple[int, int]:
        def fake_run(command: list[str], *, check: bool) -> subprocess.CompletedProcess:
            self.assertFalse(check)
            self.assertIn("--no-restore", command)
            if counters is not None:
                directory = Path(command[command.index("--results-directory") + 1])
                (directory / "result.trx").write_text(
                    f'<TestRun xmlns="urn:test"><ResultSummary><Counters {counters}/></ResultSummary></TestRun>',
                    encoding="utf-8",
                )
            return subprocess.CompletedProcess(command, returncode)

        with patch.object(verifier.subprocess, "run", side_effect=fake_run):
            return verifier.verify(self.project)

    def test_passing_results_report_executed_and_passed_counts(self) -> None:
        self.assertEqual((3, 3), self.run_with('executed="3" passed="3" failed="0"'))

    def test_zero_tests_or_missing_results_are_not_success(self) -> None:
        with self.assertRaisesRegex(ValueError, "No passing tests"):
            self.run_with('executed="0" passed="0" failed="0"')
        with self.assertRaisesRegex(ValueError, "no TRX results"):
            self.run_with(None)

    def test_failure_and_invalid_results_are_not_success(self) -> None:
        with self.assertRaisesRegex(ValueError, "exit code 1"):
            self.run_with(None, returncode=1)
        with self.assertRaisesRegex(ValueError, "failing or invalid"):
            self.run_with('executed="2" passed="1" failed="1"')
        with self.assertRaisesRegex(ValueError, "failing or invalid"):
            self.run_with('executed="2" passed="1" failed="0"')
        with self.assertRaisesRegex(ValueError, "invalid counters"):
            self.run_with('executed="2" passed="invalid" failed="0"')

    def test_empty_framework_result_cannot_hide_behind_another_passing_result(self) -> None:
        def fake_run(command: list[str], *, check: bool) -> subprocess.CompletedProcess:
            directory = Path(command[command.index("--results-directory") + 1])
            for name, count in (("passing", 2), ("empty", 0)):
                (directory / f"{name}.trx").write_text(
                    '<TestRun><ResultSummary>'
                    f'<Counters executed="{count}" passed="{count}" failed="0"/>'
                    '</ResultSummary></TestRun>',
                    encoding="utf-8",
                )
            return subprocess.CompletedProcess(command, 0)

        with patch.object(verifier.subprocess, "run", side_effect=fake_run):
            with self.assertRaisesRegex(ValueError, "No passing tests"):
                verifier.verify(self.project)


if __name__ == "__main__":
    unittest.main()
