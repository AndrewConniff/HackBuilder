"""Start or reuse the local portal and open its browser entry point."""

from __future__ import annotations

import argparse
import http.client
import json
import os
import secrets
import shutil
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

from check_prerequisites import WORKER_PATH_POLICY_VERSION, environment_notice, execution_environment, virtual_environment
from portal_status import state_directory
from portal_visualizer import WORKFLOW_VERSION, VERSION as BACKEND_ENGINE_VERSION

ROOT = Path(__file__).resolve().parents[1]
STATE = state_directory(ROOT)

STOP_PORTAL_COMMAND = r"""
$ErrorActionPreference = 'Stop'
$portalPid = [int]$env:FBCBUILDER_STOP_PID
$port = [int]$env:FBCBUILDER_STOP_PORT
$record = Get-Content -LiteralPath $env:FBCBUILDER_STOP_RECORD -Raw -ErrorAction Stop | ConvertFrom-Json
if ($record.pid -ne $portalPid -or $record.port -ne $port -or
    [string]$record.startupId -cne $env:FBCBUILDER_STOP_STARTUP_ID) {
    throw 'The portal connection record changed. Nothing was stopped; retry after reviewing the current portal.'
}
$listeners = @(Get-NetTCPConnection -State Listen -ErrorAction Stop | Where-Object {
    $_.LocalAddress -eq '127.0.0.1' -and $_.LocalPort -eq $port
})
$process = Get-CimInstance Win32_Process -Filter "ProcessId=$portalPid" -ErrorAction Stop
if ($listeners.Count -eq 0 -and $null -eq $process) {
    Write-Output 'The recorded portal is not running. No process was stopped.'
    exit 0
}
if ($listeners.Count -ne 1 -or $listeners[0].OwningProcess -ne $portalPid -or $null -eq $process) {
    throw 'Cannot verify that the recorded process owns the portal listener. Nothing was stopped.'
}
$owner = Invoke-CimMethod -InputObject $process -MethodName GetOwner -ErrorAction Stop
if ($owner.ReturnValue -ne 0 -or $owner.User -ine $env:USERNAME -or $owner.Domain -ine $env:USERDOMAIN) {
    throw 'The recorded portal is not owned by the current user. Nothing was stopped.'
}
$expectedScript = [regex]::Escape($env:FBCBUILDER_STOP_SCRIPT)
if ($process.Name -notmatch '^python(?:w|[0-9.]*)?\.exe$' -or
    $process.CommandLine -notmatch ('(?i)(?:^|\s)"?' + $expectedScript + '"?(?=\s|$)')) {
    throw 'The recorded process is not this workspace''s portal. Nothing was stopped.'
}
$target = Get-Process -Id $portalPid -ErrorAction Stop
Stop-Process -Id $portalPid -ErrorAction Stop
if (-not $target.WaitForExit(10000)) {
    throw 'The portal did not exit within 10 seconds. Check its process before retrying.'
}
Write-Output "Stopped the FBC Builder portal (PID $portalPid)."
"""


def stop_portal() -> None:
    if os.name != "nt":
        raise RuntimeError("Stopping the portal with this launcher is supported only on Windows.")
    connection = STATE / "server.json"
    if not connection.exists():
        print("No portal connection record found. No process was stopped.")
        return
    config = json.loads(connection.read_text(encoding="utf-8"))
    if (not isinstance(config, dict) or type(config.get("pid")) is not int or config["pid"] <= 0
            or type(config.get("port")) is not int or not 1 <= config["port"] <= 65535
            or (config.get("startupId") is not None and not isinstance(config["startupId"], str))):
        raise ValueError(f"Invalid portal connection file. Inspect {connection}; no process was stopped.")
    executable = shutil.which("powershell") or shutil.which("pwsh")
    if not executable:
        raise RuntimeError("PowerShell is required to verify and stop the portal. No process was stopped.")
    environment = os.environ.copy()
    environment.update({
        "FBCBUILDER_STOP_PID": str(config["pid"]),
        "FBCBUILDER_STOP_PORT": str(config["port"]),
        "FBCBUILDER_STOP_RECORD": str(connection),
        "FBCBUILDER_STOP_STARTUP_ID": config.get("startupId") or "",
        "FBCBUILDER_STOP_SCRIPT": str(ROOT / "scripts" / "portal_visualizer.py"),
    })
    try:
        result = subprocess.run(
            [executable, "-NoProfile", "-NonInteractive", "-Command", STOP_PORTAL_COMMAND],
            cwd=ROOT, env=environment, capture_output=True, text=True, timeout=30, check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError("Portal stop timed out; its state is unknown. Check the portal before retrying.") from error
    if result.returncode:
        raise RuntimeError(f"Portal stop failed: {(result.stderr or result.stdout).strip()}")
    print(result.stdout.strip())


def running_portal(expected_pid: int | None = None, expected_startup_id: str | None = None) -> dict | None:
    connection = STATE / "server.json"
    if not connection.exists():
        return None
    config = json.loads(connection.read_text(encoding="utf-8"))
    port = config.get("port")
    if type(port) is not int or not 1 <= port <= 65535:
        raise ValueError(f"Invalid local portal connection file. Inspect {STATE / 'server.json'}.")
    if expected_pid is not None and config.get("pid") != expected_pid:
        return None
    if expected_startup_id is not None and config.get("startupId") != expected_startup_id:
        return None
    client = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    identified = False
    try:
        client.request("GET", "/api/health")
        response = client.getresponse()
        body = response.read()
        if response.status != 200:
            raise ValueError("Existing portal health check failed. Inspect its server process before restarting.")
        health = json.loads(body)
        if health != {"status": "ok", "workspace": str(ROOT)}:
            raise ValueError("The local port is not serving this workspace's portal.")
        identified = True
        client.request("GET", "/api/catalog")
        response = client.getresponse()
        body = response.read()
        if response.status != 200:
            raise ValueError("Existing portal version check failed. Inspect its server before restarting.")
        catalog = json.loads(body)
        if (
            not isinstance(catalog, dict)
            or type(catalog.get("workflowVersion")) is not int
            or catalog["workflowVersion"] != WORKFLOW_VERSION
            or catalog.get("systemControlsVersion") != 1
            or catalog.get("prerequisitesVersion") != 1
            or catalog.get("workerPathPolicyVersion") != WORKER_PATH_POLICY_VERSION
            or catalog.get("backendEngineVersion") != BACKEND_ENGINE_VERSION
        ):
            pid = config.get("pid")
            label = str(pid) if type(pid) is int and pid > 0 else "unknown"
            raise ValueError(
                f"An outdated portal server is still running (PID {label}). "
                "The launcher reuses servers; it does not restart them. "
                "Finish or stop active workers, stop that server, then run Start-FBCBuilder.cmd again."
            )
        return config
    except ConnectionRefusedError as error:
        if identified:
            raise RuntimeError(
                "The existing portal answered health but its version check timed out or disconnected. "
                "No replacement was started; inspect that server before restarting."
            ) from error
        return None
    except (TimeoutError, ConnectionError, http.client.HTTPException) as error:
        raise RuntimeError(
            f"The service on 127.0.0.1:{port} did not complete the portal "
            f"{'version' if identified else 'health'} check ({error}). "
            "No replacement was started. Check which process owns the port and stop it only if appropriate."
        ) from error
    finally:
        client.close()


def ensure_portal() -> dict:
    config = running_portal()
    if config is not None:
        return config
    STATE.mkdir(exist_ok=True)
    environment = execution_environment(ROOT)
    startup_id = secrets.token_hex(32)
    environment["FBCBUILDER_PORTAL_STARTUP_ID"] = startup_id
    environment_path = virtual_environment(ROOT)
    python = environment_path / ("Scripts" if os.name == "nt" else "bin") / (
        "python.exe" if os.name == "nt" else "python"
    )
    if not python.is_file():
        python = Path(sys.executable)
    with (STATE / "server.log").open("ab") as log:
        options = (
            {"creationflags": subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP}
            if os.name == "nt"
            else {"start_new_session": True}
        )
        process = subprocess.Popen(
            [str(python), str(ROOT / "scripts" / "portal_visualizer.py"), "--quiet-url"],
            cwd=ROOT,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            close_fds=True,
            env=environment,
            **options,
        )
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        config = running_portal(expected_startup_id=startup_id)
        if config is not None:
            return config
        if process.poll() is not None:
            raise RuntimeError(
                f"Portal startup failed. Inspect {STATE / 'server.log'}; port 8765 may be in use."
            )
        time.sleep(0.1)
    process.terminate()
    process.wait(timeout=5)
    raise RuntimeError(f"Portal did not become ready in 10 seconds. Inspect {STATE / 'server.log'}.")


def request_existing_tab(config: dict) -> bool:
    client = http.client.HTTPConnection("127.0.0.1", config["port"], timeout=16)
    try:
        client.request("POST", "/api/portal-tab/request-refresh", body="{}",
                       headers={"Content-Type": "application/json"})
        response = client.getresponse()
        body = response.read()
        if response.status != 200:
            raise RuntimeError(f"Portal tab request failed (HTTP {response.status}); no new tab was opened.")
        result = json.loads(body)
        if not isinstance(result, dict) or type(result.get("delivered")) is not bool:
            raise ValueError("Invalid portal tab response; no new tab was opened.")
        return result["delivered"]
    except (TimeoutError, ConnectionError, http.client.HTTPException) as error:
        raise RuntimeError("Could not confirm the existing portal tab; no new tab was opened.") from error
    finally:
        client.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--hook", action="store_true", help="Return hook JSON without exposing the private URL.")
    mode.add_argument("--stop", action="store_true", help="Stop this workspace's verified Windows portal.")
    mode.add_argument("--restart", action="store_true", help="Stop and restart this workspace's Windows portal.")
    args = parser.parse_args()
    if os.environ.get("FBCBUILDER_PORTAL_JOB") == "1" or os.environ.get("HACKBUILDER_PORTAL_JOB") == "1":
        if args.stop or args.restart:
            print("Portal-launched jobs cannot stop or restart the portal.", file=sys.stderr)
            return 1
        if args.hook:
            print("{}")
        else:
            print("Portal-launched CLI job: browser startup skipped.")
        return 0
    try:
        if args.stop or args.restart:
            stop_portal()
            if args.stop:
                return 0
        notice = environment_notice(ROOT)
        if notice:
            print(notice, file=sys.stderr)
        config = ensure_portal()
        url = f"http://127.0.0.1:{config['port']}/#create"
        reused = request_existing_tab(config)
        if not reused and not webbrowser.open(url):
            raise RuntimeError(
                "Portal is ready, but the browser could not be opened. Retry python scripts\\start_portal.py."
            )
        if args.hook:
            print("{}")
        elif reused:
            print(f"Portal ready at {url}. A refresh request was sent to an existing tab.")
        else:
            print(f"Portal ready at {url} and opened in your browser.")
        return 0
    except (OSError, ValueError, RuntimeError, http.client.HTTPException) as error:
        operation = "restart" if args.restart else "stop" if args.stop else "startup"
        print(f"Portal {operation}: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
