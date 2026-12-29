"""Check local portal discovery, lifecycle ownership and agent startup guards."""

from __future__ import annotations

import contextlib
import http.client
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import portal_visualizer

SPEC = importlib.util.spec_from_file_location("start_portal", ROOT / "scripts" / "start_portal.py")
assert SPEC is not None and SPEC.loader is not None
launcher = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(launcher)


class PortalStartupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.state = Path(self.temp.name)
        self.environment_patch = patch.dict(os.environ, {"LOCALAPPDATA": str(self.state / "localappdata")})
        self.environment_patch.start()
        self.addCleanup(self.environment_patch.stop)
        self.state_patch = patch.object(launcher, "STATE", self.state)
        self.state_patch.start()
        self.addCleanup(self.state_patch.stop)
        self.config = {"pid": 123, "port": 8765}

    def write_connection(self, config: dict | None = None) -> None:
        (self.state / "server.json").write_text(json.dumps(config or self.config), encoding="utf-8")

    def test_missing_connection_is_not_running(self) -> None:
        self.assertIsNone(launcher.running_portal())

    def test_startup_waits_for_owned_connection_record_before_authenticating(self) -> None:
        self.write_connection()
        before = (self.state / "server.json").read_bytes()
        with patch.object(launcher.http.client, "HTTPConnection") as connection:
            self.assertIsNone(launcher.running_portal(expected_pid=456))
        connection.assert_not_called()
        self.assertEqual(before, (self.state / "server.json").read_bytes())

    def test_startup_poll_checks_the_new_process_not_stale_connection_credentials(self) -> None:
        with (
            patch.object(launcher, "running_portal", side_effect=[None, None, self.config]) as running,
            patch.object(launcher.subprocess, "Popen") as spawn,
            patch.object(launcher.time, "sleep"),
        ):
            spawn.return_value.pid = self.config["pid"]
            spawn.return_value.poll.return_value = None
            self.assertEqual(self.config, launcher.ensure_portal())
        self.assertEqual(3, running.call_count)
        startup_id = spawn.call_args.kwargs["env"]["FBCBUILDER_PORTAL_STARTUP_ID"]
        for invocation in running.call_args_list[1:]:
            self.assertEqual({"expected_startup_id": startup_id}, invocation.kwargs)
        spawn.assert_called_once()

    def test_startup_identifier_rejects_stale_records_before_sending_credentials(self) -> None:
        self.write_connection({**self.config, "startupId": "old-launch"})
        with patch.object(launcher.http.client, "HTTPConnection") as connection:
            self.assertIsNone(launcher.running_portal(expected_startup_id="new-launch"))
        connection.assert_not_called()

    def test_matching_startup_identifier_accepts_windows_interpreter_pid_handoff(self) -> None:
        config = {**self.config, "pid": 456, "startupId": "owned-launch"}
        self.write_connection(config)
        client = Mock()
        health = Mock(status=200)
        health.read.return_value = json.dumps({"status": "ok", "workspace": str(ROOT)}).encode()
        catalog = Mock(status=200)
        catalog.read.return_value = json.dumps({
            "workflowVersion": launcher.WORKFLOW_VERSION, "systemControlsVersion": 1, "prerequisitesVersion": 1,
            "workerPathPolicyVersion": launcher.WORKER_PATH_POLICY_VERSION,
            "backendEngineVersion": launcher.BACKEND_ENGINE_VERSION,
        }).encode()
        client.getresponse.side_effect = [health, catalog]
        with patch.object(launcher.http.client, "HTTPConnection", return_value=client):
            self.assertEqual(config, launcher.running_portal(expected_startup_id="owned-launch"))

    def test_vscode_task_uses_existing_helper_without_shell_or_auto_execution(self) -> None:
        tasks = json.loads((ROOT / ".vscode" / "tasks.json").read_text(encoding="utf-8"))["tasks"]
        task = next(item for item in tasks if item["label"] == "FBC Builder: Open Portal")
        self.assertEqual("process", task["type"])
        self.assertEqual("python", task["command"])
        self.assertEqual(["${workspaceFolder}\\scripts\\start_portal.py"], task["args"])
        self.assertNotIn("runOptions", task)

    def test_new_server_prefers_expected_environment_and_preserves_other_environment(self) -> None:
        root = self.state / "workspace"
        environment_path = launcher.virtual_environment(root)
        scripts = environment_path / ("Scripts" if os.name == "nt" else "bin")
        scripts.mkdir(parents=True)
        interpreter = scripts / ("python.exe" if os.name == "nt" else "python")
        interpreter.touch()
        with (
            patch.object(launcher, "ROOT", root),
            patch.dict(os.environ, {
                "PATH": "original-path", "FBC_SETUP_TEST": "preserved", "ProgramFiles": str(root / "programs"),
            }),
            patch.object(launcher, "running_portal", side_effect=[None, self.config]),
            patch.object(launcher.subprocess, "Popen") as spawn,
        ):
            self.assertEqual(self.config, launcher.ensure_portal())
        self.assertEqual(str(interpreter), spawn.call_args.args[0][0])
        environment = spawn.call_args.kwargs["env"]
        self.assertEqual(str(environment_path), environment["VIRTUAL_ENV"])
        self.assertEqual(str(scripts) + os.pathsep + "original-path", environment["PATH"])
        self.assertEqual("preserved", environment["FBC_SETUP_TEST"])

    def test_missing_expected_environment_keeps_current_interpreter(self) -> None:
        with (
            patch.object(launcher, "ROOT", self.state / "workspace"),
            patch.dict(os.environ, {"ProgramFiles": str(self.state / "programs")}),
            patch.object(launcher, "running_portal", side_effect=[None, self.config]),
            patch.object(launcher.subprocess, "Popen") as spawn,
        ):
            launcher.ensure_portal()
        self.assertEqual(sys.executable, spawn.call_args.args[0][0])
        self.assertEqual(os.environ["PATH"], spawn.call_args.kwargs["env"]["PATH"])

    @unittest.skipUnless(os.name == "nt", "Windows sync notice")
    def test_startup_recommends_external_environment_only_for_synced_clones(self) -> None:
        for folder, synced in (("workspace", False), ("OneDrive\\workspace", True)):
            with self.subTest(folder=folder):
                error = io.StringIO()
                with (
                    patch.object(launcher, "ROOT", self.state / folder),
                    patch.dict(os.environ, {"FBCBUILDER_PORTAL_JOB": "0", "HACKBUILDER_PORTAL_JOB": "0"}),
                    patch.object(sys, "argv", ["start_portal.py", "--hook"]),
                    patch.object(launcher, "ensure_portal", return_value=self.config),
                    patch.object(launcher, "request_existing_tab", return_value=False),
                    patch.object(launcher.webbrowser, "open", return_value=True),
                    contextlib.redirect_stderr(error),
                    contextlib.redirect_stdout(io.StringIO()),
                ):
                    self.assertEqual(0, launcher.main())
                self.assertEqual(synced, "SharePoint certificate-file sync restrictions" in error.getvalue())

    @unittest.skipUnless(os.name == "nt", "Windows click launcher")
    def test_click_launcher_runs_from_another_directory_and_returns_helper_status(self) -> None:
        for launcher_name, argument in (("Start-FBCBuilder.cmd", ""), ("Stop-FBCBuilder.cmd", "--stop"),
                                        ("Restart-FBCBuilder.cmd", "--restart")):
            for code in (0, 7):
                with self.subTest(launcher=launcher_name, code=code), tempfile.TemporaryDirectory(
                    prefix="portal launcher ",
                ) as temp:
                    root = Path(temp)
                    (root / "scripts").mkdir()
                    (root / launcher_name).write_bytes((ROOT / launcher_name).read_bytes())
                    (root / "scripts" / "start_portal.py").write_text(
                        f"import sys; print('launcher-helper-ok', *sys.argv[1:]); raise SystemExit({code})\n",
                        encoding="utf-8",
                    )
                    result = subprocess.run(
                        [os.environ["ComSpec"], "/d", "/c", str(root / launcher_name)],
                        cwd=ROOT.parent, input="\n", capture_output=True, text=True, timeout=15, check=False,
                    )
                    self.assertEqual(code, result.returncode, result.stdout + result.stderr)
                    self.assertIn("launcher-helper-ok", result.stdout)
                    if argument:
                        self.assertIn(argument, result.stdout)

    @unittest.skipUnless(os.name == "nt", "Windows portal lifecycle")
    def test_stop_with_no_record_does_not_stop_or_start_anything(self) -> None:
        with patch.object(launcher.subprocess, "run") as run, contextlib.redirect_stdout(io.StringIO()) as output:
            launcher.stop_portal()
        run.assert_not_called()
        self.assertIn("No process was stopped", output.getvalue())

    @unittest.skipUnless(os.name == "nt", "Windows portal lifecycle")
    def test_stop_rejects_invalid_record_before_invoking_powershell(self) -> None:
        for config in ({"pid": True, "port": 8765}, {"pid": 0, "port": 8765},
                       {"pid": 42, "port": "8765"}, {"pid": 42, "port": 8765, "startupId": []}):
            with self.subTest(config=config), patch.object(launcher.subprocess, "run") as run:
                self.write_connection(config)
                with self.assertRaisesRegex(ValueError, "Invalid portal connection"):
                    launcher.stop_portal()
                run.assert_not_called()

    @unittest.skipUnless(os.name == "nt", "Windows portal lifecycle")
    def test_stop_without_powershell_reports_failure(self) -> None:
        self.write_connection()
        with patch.object(launcher.shutil, "which", return_value=None), self.assertRaisesRegex(
            RuntimeError, "PowerShell is required",
        ):
            launcher.stop_portal()

    @unittest.skipUnless(os.name == "nt", "Windows portal lifecycle")
    def test_stop_checks_listener_owner_before_stopping_owned_portal(self) -> None:
        root = self.state / "workspace with spaces"
        script = root / "scripts" / "portal_visualizer.py"
        script.parent.mkdir(parents=True)
        script.write_text(
            "import json, os, socket, sys, time\n"
            "from pathlib import Path\n"
            "server = socket.socket()\n"
            "server.bind(('127.0.0.1', 0))\n"
            "server.listen()\n"
            "Path(sys.argv[1]).write_text(json.dumps({'pid': os.getpid(), "
            "'port': server.getsockname()[1], 'startupId': 'owned-test'}), encoding='utf-8')\n"
            "time.sleep(120)\n",
            encoding="utf-8",
        )
        connection = self.state / "server.json"
        process = subprocess.Popen([sys.executable, str(script), str(connection)], cwd=root,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                   creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(100):
                if connection.exists() or process.poll() is not None:
                    break
                launcher.time.sleep(0.1)
            self.assertTrue(connection.exists(), "Test portal did not publish its listener.")
            config = json.loads(connection.read_text(encoding="utf-8"))
            connection.write_text(json.dumps({**config, "pid": os.getpid()}), encoding="utf-8")
            with patch.object(launcher, "ROOT", root), self.assertRaisesRegex(RuntimeError, "listener"):
                launcher.stop_portal()
            self.assertIsNone(process.poll())
            connection.write_text(json.dumps(config), encoding="utf-8")
            (root / "other").mkdir()
            with patch.object(launcher, "ROOT", root / "other"), self.assertRaisesRegex(
                RuntimeError, "not this workspace",
            ):
                launcher.stop_portal()
            self.assertIsNone(process.poll())
            with (
                patch.object(launcher, "ROOT", root),
                patch.dict(os.environ, {"USERNAME": "fbc-test-not-the-owner"}),
                self.assertRaisesRegex(RuntimeError, "not owned by the current user"),
            ):
                launcher.stop_portal()
            self.assertIsNone(process.poll())
            run = subprocess.run

            def change_record_before_verification(*args, **kwargs):
                connection.write_text(json.dumps({**config, "startupId": "changed"}), encoding="utf-8")
                return run(*args, **kwargs)

            with (
                patch.object(launcher, "ROOT", root),
                patch.object(launcher.subprocess, "run", side_effect=change_record_before_verification),
                self.assertRaisesRegex(RuntimeError, "connection record changed"),
            ):
                launcher.stop_portal()
            self.assertIsNone(process.poll())
            connection.write_text(json.dumps(config), encoding="utf-8")
            with patch.object(launcher, "ROOT", root), contextlib.redirect_stdout(io.StringIO()) as output:
                launcher.stop_portal()
            process.wait(timeout=10)
            self.assertIn("Stopped the FBC Builder portal", output.getvalue())
        finally:
            if process.poll() is None:
                subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                     f"Stop-Process -Id {process.pid} -ErrorAction Stop"],
                    capture_output=True, text=True, timeout=15, check=True,
                )
                process.wait(timeout=10)

    def test_launcher_opens_homepage(self) -> None:
        with (
            patch("sys.argv", ["start_portal.py"]),
            patch.dict(os.environ, {"FBCBUILDER_PORTAL_JOB": "0", "HACKBUILDER_PORTAL_JOB": "0"}),
            patch.object(launcher, "environment_notice", return_value=None),
            patch.object(launcher, "ensure_portal", return_value=self.config),
            patch.object(launcher, "request_existing_tab", return_value=False),
            patch.object(launcher.webbrowser, "open", return_value=True) as browser,
            contextlib.redirect_stdout(io.StringIO()) as output,
        ):
            self.assertEqual(0, launcher.main())
        browser.assert_called_once_with("http://127.0.0.1:8765/#create")
        self.assertIn("http://127.0.0.1:8765/#create", output.getvalue())

    def test_launcher_requests_refresh_in_existing_tab_without_opening_another(self) -> None:
        with (
            patch("sys.argv", ["start_portal.py"]),
            patch.dict(os.environ, {"FBCBUILDER_PORTAL_JOB": "0", "HACKBUILDER_PORTAL_JOB": "0"}),
            patch.object(launcher, "environment_notice", return_value=None),
            patch.object(launcher, "ensure_portal", return_value=self.config),
            patch.object(launcher, "request_existing_tab", return_value=True),
            patch.object(launcher.webbrowser, "open") as browser,
            contextlib.redirect_stdout(io.StringIO()) as output,
        ):
            self.assertEqual(0, launcher.main())
        browser.assert_not_called()
        self.assertIn("refresh request was sent", output.getvalue())

    def test_tab_request_failure_does_not_open_an_uncertain_second_tab(self) -> None:
        with (
            patch("sys.argv", ["start_portal.py"]),
            patch.dict(os.environ, {"FBCBUILDER_PORTAL_JOB": "0", "HACKBUILDER_PORTAL_JOB": "0"}),
            patch.object(launcher, "environment_notice", return_value=None),
            patch.object(launcher, "ensure_portal", return_value=self.config),
            patch.object(launcher, "request_existing_tab", side_effect=RuntimeError("Cannot confirm tab")),
            patch.object(launcher.webbrowser, "open") as browser,
            contextlib.redirect_stderr(io.StringIO()) as output,
        ):
            self.assertEqual(1, launcher.main())
        browser.assert_not_called()
        self.assertIn("Cannot confirm tab", output.getvalue())

    def test_tab_request_checks_server_response(self) -> None:
        client = Mock()
        response = Mock(status=200)
        response.read.return_value = b'{"delivered": true}'
        client.getresponse.return_value = response
        with patch.object(launcher.http.client, "HTTPConnection", return_value=client):
            self.assertTrue(launcher.request_existing_tab(self.config))
            response.read.return_value = b'{"delivered": "yes"}'
            with self.assertRaisesRegex(ValueError, "Invalid portal tab response"):
                launcher.request_existing_tab(self.config)
        self.assertEqual("/api/portal-tab/request-refresh", client.request.call_args.args[1])

    def test_restart_stops_first_and_never_starts_if_stop_fails(self) -> None:
        with (
            patch("sys.argv", ["start_portal.py", "--restart"]),
            patch.dict(os.environ, {"FBCBUILDER_PORTAL_JOB": "0", "HACKBUILDER_PORTAL_JOB": "0"}),
            patch.object(launcher, "stop_portal", side_effect=RuntimeError("Cannot verify portal")) as stop,
            patch.object(launcher, "ensure_portal") as start,
            patch.object(launcher.webbrowser, "open") as browser,
            contextlib.redirect_stderr(io.StringIO()) as error,
        ):
            self.assertEqual(1, launcher.main())
        stop.assert_called_once()
        start.assert_not_called()
        browser.assert_not_called()
        self.assertIn("Cannot verify portal", error.getvalue())

    def test_restart_stops_before_starting_and_opens_browser(self) -> None:
        operations = []
        with (
            patch("sys.argv", ["start_portal.py", "--restart"]),
            patch.dict(os.environ, {"FBCBUILDER_PORTAL_JOB": "0", "HACKBUILDER_PORTAL_JOB": "0"}),
            patch.object(launcher, "stop_portal", side_effect=lambda: operations.append("stop")),
            patch.object(launcher, "environment_notice", return_value=None),
            patch.object(launcher, "ensure_portal",
                         side_effect=lambda: (operations.append("start"), self.config)[1]),
            patch.object(launcher, "request_existing_tab", return_value=False),
            patch.object(launcher.webbrowser, "open", return_value=True) as browser,
            contextlib.redirect_stdout(io.StringIO()),
        ):
            self.assertEqual(0, launcher.main())
        self.assertEqual(["stop", "start"], operations)
        browser.assert_called_once_with("http://127.0.0.1:8765/#create")

    def test_stop_does_not_open_a_browser_or_start_a_server(self) -> None:
        with (
            patch("sys.argv", ["start_portal.py", "--stop"]),
            patch.dict(os.environ, {"FBCBUILDER_PORTAL_JOB": "0", "HACKBUILDER_PORTAL_JOB": "0"}),
            patch.object(launcher, "stop_portal") as stop,
            patch.object(launcher, "ensure_portal") as start,
            patch.object(launcher.webbrowser, "open") as browser,
        ):
            self.assertEqual(0, launcher.main())
        stop.assert_called_once()
        start.assert_not_called()
        browser.assert_not_called()

    def test_authenticated_health_identifies_this_workspace(self) -> None:
        self.write_connection()
        client = Mock()
        response = client.getresponse.return_value
        response.status = 200
        response.read.return_value = json.dumps({"status": "ok", "workspace": str(ROOT)}).encode()
        version_response = Mock(status=200)
        version_response.read.return_value = json.dumps({
            "workflowVersion": launcher.WORKFLOW_VERSION, "systemControlsVersion": 1, "prerequisitesVersion": 1,
            "workerPathPolicyVersion": launcher.WORKER_PATH_POLICY_VERSION,
            "backendEngineVersion": launcher.BACKEND_ENGINE_VERSION,
        }).encode()
        client.getresponse.side_effect = [response, version_response]
        with patch.object(launcher.http.client, "HTTPConnection", return_value=client) as connection:
            self.assertEqual(self.config, launcher.running_portal())
        connection.assert_called_once_with("127.0.0.1", 8765, timeout=5)
        client.request.assert_any_call(
            "GET", "/api/health"
        )
        client.close.assert_called_once()

    def test_real_healthy_server_is_reused(self) -> None:
        server = portal_visualizer.make_server(ROOT, port=0)
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            config = {"pid": os.getpid(), "port": server.server_port}
            self.write_connection(config)
            self.assertEqual(config, launcher.running_portal())
        finally:
            server.shutdown()
            thread.join()
            server.server_close()

    def test_incompatible_backend_is_not_reused_replaced_or_opened(self) -> None:
        self.write_connection()
        for catalog in (
            {}, {"workflowVersion": 1}, {"workflowVersion": "2"}, [], {"workflowVersion": True},
            {"workflowVersion": launcher.WORKFLOW_VERSION},
        ):
            with self.subTest(catalog=catalog):
                health = Mock(status=200)
                health.read.return_value = json.dumps({"status": "ok", "workspace": str(ROOT)}).encode()
                version = Mock(status=200)
                version.read.return_value = json.dumps(catalog).encode()
                client = Mock()
                client.getresponse.side_effect = [health, version]
                error = io.StringIO()
                with (
                    patch.dict(os.environ, {"FBCBUILDER_PORTAL_JOB": "0", "HACKBUILDER_PORTAL_JOB": "0"}),
                    patch("sys.argv", ["start_portal.py"]),
                    patch.object(launcher.http.client, "HTTPConnection", return_value=client),
                    patch.object(launcher.subprocess, "Popen") as spawn,
                    patch.object(launcher.webbrowser, "open") as browser,
                    contextlib.redirect_stderr(error),
                ):
                    self.assertEqual(1, launcher.main())
                spawn.assert_not_called()
                browser.assert_not_called()
                self.assertIn("outdated portal server", error.getvalue())
                self.assertIn("PID 123", error.getvalue())
                self.assertNotIn("#token=", error.getvalue())
                client.close.assert_called_once()

    def test_version_failure_after_health_never_starts_duplicate_server(self) -> None:
        self.write_connection()
        for status, body, exception in ((500, {}, None), (200, {}, TimeoutError())):
            health = Mock(status=200)
            health.read.return_value = json.dumps({"status": "ok", "workspace": str(ROOT)}).encode()
            version = Mock(status=status)
            version.read.return_value = json.dumps(body).encode()
            client = Mock()
            client.getresponse.side_effect = [health, exception or version]
            with (
                self.subTest(status=status, exception=exception),
                patch.object(launcher.http.client, "HTTPConnection", return_value=client),
                patch.object(launcher.subprocess, "Popen") as spawn,
                self.assertRaises((ValueError, RuntimeError)),
            ):
                launcher.ensure_portal()
            spawn.assert_not_called()
            client.close.assert_called_once()

    def test_stale_connection_allows_restart(self) -> None:
        self.write_connection()
        client = Mock()
        client.request.side_effect = ConnectionRefusedError()
        with patch.object(launcher.http.client, "HTTPConnection", return_value=client):
            self.assertIsNone(launcher.running_portal())
        client.close.assert_called_once()

    def test_unresponsive_port_is_not_replaced(self) -> None:
        self.write_connection()
        for error in (TimeoutError(), ConnectionResetError(), http.client.RemoteDisconnected()):
            client = Mock()
            client.request.side_effect = error
            with (
                self.subTest(error=type(error).__name__),
                patch.object(launcher.http.client, "HTTPConnection", return_value=client),
                patch.object(launcher.subprocess, "Popen") as spawn,
                self.assertRaisesRegex(RuntimeError, r"127\.0\.0\.1:8765.*health check"),
            ):
                launcher.ensure_portal()
            spawn.assert_not_called()
            client.close.assert_called_once()

    def test_invalid_local_connection_is_explicit_error(self) -> None:
        for values in ({"port": "8765"}, {"port": True}, {"port": 70000}):
            self.write_connection({**self.config, **values})
            with self.subTest(values=values), self.assertRaises(ValueError):
                launcher.running_portal()

    def test_foreign_or_unauthorized_server_is_not_replaced(self) -> None:
        self.write_connection()
        for status, body in ((403, {}), (200, {"status": "ok", "workspace": "other"})):
            client = Mock()
            client.getresponse.return_value.status = status
            client.getresponse.return_value.read.return_value = json.dumps(body).encode()
            with (
                self.subTest(status=status),
                patch.object(launcher.http.client, "HTTPConnection", return_value=client),
                patch.object(launcher.subprocess, "Popen") as spawn,
                self.assertRaises(ValueError),
            ):
                launcher.ensure_portal()
            spawn.assert_not_called()

    def test_healthy_instance_is_reused_without_spawning(self) -> None:
        with (
            patch.object(launcher, "running_portal", return_value=self.config),
            patch.object(launcher.subprocess, "Popen") as spawn,
        ):
            self.assertEqual(self.config, launcher.ensure_portal())
        spawn.assert_not_called()

    def test_owned_server_start_waits_for_authenticated_readiness(self) -> None:
        with (
            patch.object(launcher, "running_portal", side_effect=[None, self.config]),
            patch.object(launcher.subprocess, "Popen") as spawn,
        ):
            self.assertEqual(self.config, launcher.ensure_portal())
        args = spawn.call_args.args[0]
        self.assertIn("--quiet-url", args)
        self.assertEqual(str(ROOT / "scripts" / "portal_visualizer.py"), args[1])
        self.assertEqual(ROOT, spawn.call_args.kwargs["cwd"])
        self.assertEqual(launcher.subprocess.DEVNULL, spawn.call_args.kwargs["stdin"])
        if os.name == "nt":
            self.assertEqual(
                subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NEW_PROCESS_GROUP,
                spawn.call_args.kwargs["creationflags"],
            )
        else:
            self.assertTrue(spawn.call_args.kwargs["start_new_session"])

    @unittest.skipUnless(os.name == "nt", "Windows runtime console")
    def test_runtime_notice_is_visible_even_with_redirected_output(self) -> None:
        script = """
import ctypes
import sys
from ctypes import wintypes
sys.path.insert(0, sys.argv[1])
from portal_visualizer import show_runtime_console
show_runtime_console(9876)
kernel = ctypes.WinDLL("kernel32", use_last_error=True)
kernel.CreateFileW.restype = wintypes.HANDLE
kernel.CreateFileW.argtypes = [
    wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID,
    wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE,
]
handle = kernel.CreateFileW("CONOUT$", 0x80000000, 3, None, 3, 0, None)
kernel.ReadConsoleOutputCharacterW.argtypes = [
    wintypes.HANDLE, wintypes.LPWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD),
]
buffer = ctypes.create_unicode_buffer(8192)
read = wintypes.DWORD()
if not kernel.ReadConsoleOutputCharacterW(handle, buffer, len(buffer), 0, ctypes.byref(read)):
    raise ctypes.WinError(ctypes.get_last_error())
assert "FBC Builder - Browser App Runtime" in buffer.value
assert "KEEP THIS WINDOW OPEN" in buffer.value
assert "Closing this window stops the portal" in buffer.value
assert "http://127.0.0.1:9876/" in buffer.value
title = ctypes.create_unicode_buffer(256)
kernel.GetConsoleTitleW(title, len(title))
assert title.value == "FBC Builder - Browser App Runtime"
"""
        result = subprocess.run(
            [sys.executable, "-c", script, str(ROOT / "scripts")],
            stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=15, check=False,
            creationflags=subprocess.CREATE_NEW_CONSOLE,
        )
        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)

    def test_start_failure_is_not_success_shaped(self) -> None:
        with (
            patch.object(launcher, "running_portal", return_value=None),
            patch.object(launcher.subprocess, "Popen") as spawn,
        ):
            spawn.return_value.poll.return_value = 1
            with self.assertRaisesRegex(RuntimeError, "startup failed"):
                launcher.ensure_portal()

    def test_start_timeout_stops_only_owned_process(self) -> None:
        with (
            patch.object(launcher, "running_portal", return_value=None),
            patch.object(launcher.time, "monotonic", side_effect=[0, 11]),
            patch.object(launcher.subprocess, "Popen") as spawn,
            self.assertRaisesRegex(RuntimeError, "10 seconds"),
        ):
            launcher.ensure_portal()
        spawn.return_value.terminate.assert_called_once()
        spawn.return_value.wait.assert_called_once_with(timeout=5)

    def test_portal_job_never_opens_browser_or_starts_server(self) -> None:
        output = io.StringIO()
        with (
            patch.dict(os.environ, {"HACKBUILDER_PORTAL_JOB": "1"}),
            patch("sys.argv", ["start_portal.py", "--hook"]),
            patch.object(launcher, "ensure_portal") as ensure,
            patch.object(launcher.webbrowser, "open") as browser,
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(0, launcher.main())
        self.assertEqual({}, json.loads(output.getvalue()))
        ensure.assert_not_called()
        browser.assert_not_called()

    def test_hook_opens_authenticated_url_without_printing_credentials(self) -> None:
        output = io.StringIO()
        with (
            patch.dict(os.environ, {"HACKBUILDER_PORTAL_JOB": "0"}),
            patch("sys.argv", ["start_portal.py", "--hook"]),
            patch.object(launcher, "ensure_portal", return_value=self.config),
            patch.object(launcher, "request_existing_tab", return_value=False),
            patch.object(launcher.webbrowser, "open", return_value=True) as browser,
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(0, launcher.main())
        browser.assert_called_once_with("http://127.0.0.1:8765/#create")
        self.assertEqual({}, json.loads(output.getvalue()))
        self.assertNotIn("#token=", output.getvalue())

    def test_browser_failure_is_explicit(self) -> None:
        output = io.StringIO()
        with (
            patch.dict(os.environ, {"HACKBUILDER_PORTAL_JOB": "0"}),
            patch("sys.argv", ["start_portal.py", "--hook"]),
            patch.object(launcher, "ensure_portal", return_value=self.config),
            patch.object(launcher, "request_existing_tab", return_value=False),
            patch.object(launcher.webbrowser, "open", return_value=False),
            contextlib.redirect_stderr(output),
        ):
            self.assertEqual(1, launcher.main())
        self.assertIn("browser could not be opened", output.getvalue())
        self.assertNotIn("#token=", output.getvalue())

    def test_protocol_failure_is_reported(self) -> None:
        with (
            patch("sys.argv", ["start_portal.py", "--hook"]),
            patch.dict(os.environ, {"HACKBUILDER_PORTAL_JOB": "0"}),
            patch.object(launcher, "ensure_portal", side_effect=http.client.BadStatusLine("invalid status")),
            contextlib.redirect_stderr(io.StringIO()) as error,
        ):
            self.assertEqual(1, launcher.main())
        self.assertIn("Portal startup", error.getvalue())

    def test_agent_uses_scoped_hook_and_interactive_fallback(self) -> None:
        text = (ROOT / ".github" / "agents" / "az-01-conductor.agent.md").read_text(encoding="utf-8")
        frontmatter = text.split("---", 2)[1]
        self.assertIn("sessionStart:", frontmatter)
        self.assertIn("python scripts\\start_portal.py --hook", frontmatter)
        self.assertIn("scoped hooks are unavailable", text)
        self.assertIn("For a portal handoff, the portal is already open", text)


if __name__ == "__main__":
    unittest.main()
