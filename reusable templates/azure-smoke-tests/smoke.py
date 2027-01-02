"""Plan small Azure checks; execute only for targets already covered by actual user authorization."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from email.message import Message
from http.client import HTTPResponse
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

CHECKS = ("storage-configuration", "private-container", "operator-blob-read", "anonymous-app-denial")


class NoRedirect(HTTPRedirectHandler):
    """Keep an authentication redirect observable instead of following it to a passing login page."""

    def redirect_request(
        self,
        req: Request,
        fp: HTTPResponse,
        code: int,
        msg: str,
        headers: Message,
        newurl: str,
    ) -> None:
        return None


def az_json(arguments: list[str]) -> object:
    executable = shutil.which("az")
    if executable is None:
        raise ValueError("Azure CLI is required on the selected execution host.")
    result = subprocess.run(
        [executable, *arguments, "--only-show-errors", "--output", "json"],
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )
    if result.returncode:
        raise ValueError(f"Azure CLI failed ({result.returncode}): {result.stderr.strip()}")
    return json.loads(result.stdout)


def anonymous_status(url: str) -> int:
    opener = build_opener(NoRedirect())
    try:
        with opener.open(Request(url, method="GET"), timeout=30) as response:
            return response.status
    except HTTPError as error:
        with error:
            return error.code


def validate_config(config: dict) -> None:
    for field in ("subscription", "resourceGroup", "storageAccount", "container", "blob", "protectedUrl"):
        value = config.get(field)
        if not isinstance(value, str) or not value.strip() or "<" in value or ">" in value:
            raise ValueError(f"Replace the required target field: {field}")
    target = urlsplit(config["protectedUrl"])
    if target.scheme != "https" or not target.hostname or target.username or target.password or target.query:
        raise ValueError("protectedUrl must be an HTTPS URL without credentials or a query.")
    if not target.path or target.path == "/":
        raise ValueError("Choose a real protected app route, not a homepage or login page.")


def run_checks(config: dict) -> dict[str, dict[str, object]]:
    """Report each real result without generating a scenario-validation receipt."""
    validate_config(config)
    results: dict[str, dict[str, object]] = {}
    subscription = ["--subscription", config["subscription"]]
    account = ["--account-name", config["storageAccount"]]

    def configuration() -> bool:
        value = az_json(
            [
                "storage",
                "account",
                "show",
                "--resource-group",
                config["resourceGroup"],
                "--name",
                config["storageAccount"],
                *subscription,
                "--query",
                "{anonymous:allowBlobPublicAccess,sharedKey:allowSharedKeyAccess,tls:minimumTlsVersion}",
            ]
        )
        return (
            isinstance(value, dict)
            and value.get("anonymous") is False
            and value.get("sharedKey") is False
            and value.get("tls") in ("TLS1_2", "TLS1_3")
        )

    def private_container() -> bool:
        value = az_json(
            [
                "storage",
                "container",
                "show",
                *account,
                "--name",
                config["container"],
                "--auth-mode",
                "login",
                *subscription,
                "--query",
                "{publicAccess:properties.publicAccess}",
            ]
        )
        return isinstance(value, dict) and "publicAccess" in value and value["publicAccess"] in (None, "off")

    def blob_read() -> bool:
        value = az_json(
            [
                "storage",
                "blob",
                "show",
                *account,
                "--container-name",
                config["container"],
                "--name",
                config["blob"],
                "--auth-mode",
                "login",
                *subscription,
                "--query",
                "properties.contentLength",
            ]
        )
        return type(value) is int and value > 0

    def app_denial() -> bool:
        return anonymous_status(config["protectedUrl"]) in (302, 303, 401, 403)

    for name, check in zip(CHECKS, (configuration, private_container, blob_read, app_denial), strict=True):
        try:
            passed = check()
            results[name] = {
                "passed": passed,
                "detail": "Observed expected result." if passed else "Unexpected result.",
            }
        except (OSError, ValueError, URLError, subprocess.TimeoutExpired) as error:
            results[name] = {"passed": False, "detail": str(error)}
    return results


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument(
        "--execute", action="store_true", help="Execute checks within previously authorized exact scope."
    )
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        if not isinstance(config, dict):
            raise ValueError("The config must be a JSON object.")
        if not args.execute:
            print(json.dumps({"status": "planned-not-run", "checks": CHECKS}, indent=2))
            return 0
        results = run_checks(config)
    except (OSError, ValueError) as error:
        print(f"Azure smoke checks failed: {error}", file=sys.stderr)
        return 1
    print(json.dumps({"checks": results}, indent=2))
    return 0 if all(value["passed"] for value in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
