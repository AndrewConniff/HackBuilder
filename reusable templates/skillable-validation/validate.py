"""Check Skillable package contents without building, deploying, or changing files."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from skillable_delivery import validate_delivery


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", type=Path, help="Existing scenario containing the packages directory.")
    args = parser.parse_args()
    started = time.perf_counter()
    try:
        repository = validate_delivery(args.scenario.resolve() / "packages")
    except (OSError, ValueError, TypeError) as error:
        print(json.dumps({
            "status": "failed",
            "elapsedSeconds": round(time.perf_counter() - started, 3),
            "error": str(error),
        }))
        return 1
    print(json.dumps({
        "status": "passed",
        "elapsedSeconds": round(time.perf_counter() - started, 3),
        "repository": str(repository),
        "scope": "Read-only package contents; not deployment, publication, or a package receipt.",
        "checks": [
            "Required audience folders, instructions, templates, and deployment scripts",
            "Exact asset manifests and supplied required ARM parameters",
            "Inline resource-group ARM structure and allowed-resource policy",
            "Shared mandatory-target deployment wrappers",
            "Byte-identical instruction copies and audience separation",
            "Unsafe paths, linked or empty content, and potential credentials",
        ],
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
