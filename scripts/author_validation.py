"""Check explicitly author-only ARM without changing the delivery policy."""

import argparse
import json
from pathlib import Path

from resource_policy import validate_author_validation_template


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("template", type=Path)
    args = parser.parse_args()
    try:
        template = json.loads(args.template.read_text(encoding="utf-8-sig"))
        if not isinstance(template, dict):
            raise ValueError("Author ARM must be an object.")
        validate_author_validation_template(template)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(1, f"Author-validation policy blocked: {error}\n")
    print("Author-validation policy passed. This artifact remains prohibited from delivery.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
