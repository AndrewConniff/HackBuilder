"""Run a scenario's .NET tests and reject a successful run with no executed tests."""

from __future__ import annotations

import argparse
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path


def verify(project: Path) -> tuple[int, int]:
    if not project.is_file() or project.suffix.lower() != ".csproj":
        raise ValueError(f"Provide an existing .NET test project: {project}")
    with tempfile.TemporaryDirectory(prefix="fbc-dotnet-tests-") as directory:
        command = [
            "dotnet", "test", str(project), "--no-restore",
            "--logger", "trx;LogFilePrefix=fbc-tests", "--results-directory", directory,
        ]
        result = subprocess.run(command, check=False)
        if result.returncode:
            raise ValueError(f"dotnet test failed with exit code {result.returncode}.")
        reports = list(Path(directory).glob("*.trx"))
        if not reports:
            raise ValueError("dotnet test produced no TRX results; test execution is unverified.")
        executed = passed = 0
        for report in reports:
            root = ET.parse(report).getroot()
            counters = root.find(".//{*}ResultSummary/{*}Counters")
            if counters is None:
                raise ValueError(f"Test result has no counters: {report.name}")
            try:
                run_count = int(counters.attrib["executed"])
                pass_count = int(counters.attrib["passed"])
                failed_count = int(counters.attrib["failed"])
            except (KeyError, ValueError) as error:
                raise ValueError(f"Test result has invalid counters: {report.name}") from error
            if run_count < 0 or pass_count < 0 or failed_count != 0 or pass_count != run_count:
                raise ValueError(f"Test result contains failing or invalid counters: {report.name}")
            if run_count == 0:
                raise ValueError(f"No passing tests were executed in {report.name}.")
            executed += run_count
            passed += pass_count
        if executed == 0 or passed == 0:
            raise ValueError("No passing tests were executed.")
        return executed, passed


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", type=Path, help="Scenario .NET test project")
    args = parser.parse_args()
    try:
        executed, passed = verify(args.project)
    except (OSError, ValueError, ET.ParseError) as error:
        print(f"Test verification failed: {error}", file=sys.stderr)
        return 1
    print(f"Verified .NET test execution: {executed} executed, {passed} passed.")
    print("Inspect coverage of required workflows separately; this does not prove Azure runtime acceptance.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
