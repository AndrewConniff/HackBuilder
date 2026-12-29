"""Verify prerequisite detection and opt-in setup without installing host software."""

from __future__ import annotations

import contextlib
import importlib.metadata
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import check_prerequisites as prerequisites

ROOT = Path(__file__).resolve().parents[2]


class PrerequisiteChecksTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.local_app_data = Path(self.temporary.name) / "localappdata"
        self.environment_patch = patch.dict(os.environ, {"LOCALAPPDATA": str(self.local_app_data)})
        self.environment_patch.start()
        self.addCleanup(self.environment_patch.stop)

    @unittest.skipUnless(os.name == "nt", "Windows local-only environment")
    def test_local_environment_is_used_instead_of_synced_repository_environment(self) -> None:
        root = Path(self.temporary.name) / "OneDrive" / "workspace"
        expected = self.local_app_data / "FBCBuilder" / ".venv"
        for environment_path in (root / ".venv", expected):
            interpreter = environment_path / "Scripts" / "python.exe"
            interpreter.parent.mkdir(parents=True)
            interpreter.touch()
        with (
            patch.dict(os.environ, {"PATH": "", "ProgramFiles": str(root / "absent")}),
            patch.object(prerequisites.sys, "prefix", str(expected)),
            patch.object(prerequisites, "package_requirements", return_value=[]),
            patch.object(prerequisites, "run_command", return_value=(0, "No broken requirements")),
        ):
            environment = prerequisites.execution_environment(root)
            checks = {item["id"]: item for item in prerequisites.python_checks(root)}
        self.assertEqual(str(expected), environment["VIRTUAL_ENV"])
        self.assertEqual(str(expected / "Scripts") + os.pathsep, environment["PATH"])
        self.assertTrue(checks["venv"]["ok"])

    @unittest.skipUnless(os.name == "nt", "Windows local-only environment")
    def test_missing_local_app_data_is_an_explicit_configuration_error(self) -> None:
        with patch.dict(os.environ):
            os.environ.pop("LOCALAPPDATA")
            with self.assertRaisesRegex(ValueError, "LOCALAPPDATA"):
                prerequisites.execution_environment(Path(self.temporary.name) / "OneDrive" / "workspace")

    @unittest.skipUnless(os.name == "nt", "Windows sync-aware environment")
    def test_normal_clone_keeps_its_environment_even_when_external_environment_exists(self) -> None:
        root = Path(self.temporary.name) / "workspace"
        for folder in (root / ".venv", self.local_app_data / "FBCBuilder" / ".venv"):
            (folder / "Scripts").mkdir(parents=True)
            (folder / "Scripts" / "python.exe").touch()
        with patch.dict(os.environ):
            os.environ.pop("LOCALAPPDATA")
            environment = prerequisites.execution_environment(root)
        self.assertEqual(str(root / ".venv"), environment["VIRTUAL_ENV"])
        self.assertIsNone(prerequisites.environment_notice(root))

    @unittest.skipUnless(os.name == "nt", "Windows sync roots")
    def test_custom_sync_roots_use_path_boundaries_and_standard_folder_names(self) -> None:
        base = Path(self.temporary.name)
        with patch.dict(os.environ, {"OneDriveCommercial": str(base / "Company files")}):
            for path, synced in (
                (base / "Company files", True),
                (base / "Company files" / "workspace", True),
                (base / "Company files backup" / "workspace", False),
                (base / "OneDrive - Example" / "workspace", True),
                (base / "SharePoint" / "workspace", True),
                (base / "OneDriveBackup" / "workspace", False),
            ):
                with self.subTest(path=path):
                    self.assertEqual(synced, prerequisites.synced_directory(path))

    @unittest.skipUnless(os.name == "nt", "Windows sync-aware environment")
    def test_sync_notice_explains_sharepoint_restrictions_and_preserves_existing_files(self) -> None:
        root = Path(self.temporary.name) / "OneDrive" / "workspace"
        old = root / ".venv" / "preserve.txt"
        old.parent.mkdir(parents=True)
        old.write_text("existing environment", encoding="utf-8")
        notice = prerequisites.environment_notice(root)
        self.assertIn("SharePoint certificate-file sync restrictions", notice)
        self.assertIn(str(self.local_app_data / "FBCBuilder" / ".venv"), notice)
        self.assertEqual("existing environment", old.read_text(encoding="utf-8"))
        with patch.dict(os.environ, {"LOCALAPPDATA": str(root / "localappdata")}):
            with self.assertRaisesRegex(ValueError, "outside OneDrive/SharePoint"):
                prerequisites.virtual_environment(root)

    @unittest.skipUnless(os.name == "nt", "Windows SharePoint sync registration")
    def test_registered_sharepoint_library_is_detected_without_a_standard_folder_name(self) -> None:
        import winreg

        library = Path(self.temporary.name) / "Example organization" / "Team documents"
        with (
            patch.object(winreg, "OpenKey", side_effect=[MagicMock(), MagicMock()]),
            patch.object(winreg, "QueryInfoKey", return_value=(1, 0, 0)),
            patch.object(winreg, "EnumKey", return_value="Business1!Library"),
            patch.object(winreg, "QueryValueEx", return_value=(str(library), winreg.REG_SZ)),
        ):
            self.assertTrue(prerequisites.synced_directory(library / "workspace"))

    def test_environment_path_mode_does_not_run_prerequisite_checks(self) -> None:
        root = Path(self.temporary.name) / "workspace"
        output = io.StringIO()
        with (
            patch.object(prerequisites, "ROOT", root),
            patch.object(sys, "argv", ["check_prerequisites.py", "--environment-path"]),
            patch.object(prerequisites, "build_report") as report,
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(0, prerequisites.main())
        report.assert_not_called()
        self.assertEqual(str(root / ".venv"), output.getvalue().strip())

    def test_cli_accepts_explicit_sdk_build_mode(self) -> None:
        output = io.StringIO()
        with (
            patch.object(sys, "argv", [
                "check_prerequisites.py", "--services", "container-apps", "--build-mode", "sdk", "--json",
            ]),
            patch.object(prerequisites, "environment_notice", return_value=None),
            patch.object(prerequisites, "service_report", return_value={"checks": [], "ready": True}) as report,
            contextlib.redirect_stdout(output),
        ):
            self.assertEqual(0, prerequisites.main())
        self.assertEqual("sdk", report.call_args.args[1])

    def test_cli_selects_the_shared_environment_and_preserves_arguments_and_exit_code(self) -> None:
        root = Path(self.temporary.name) / "workspace"
        selected = root / ".venv"
        python = selected / ("Scripts" if os.name == "nt" else "bin") / (
            "python.exe" if os.name == "nt" else "python"
        )
        python.parent.mkdir(parents=True)
        python.touch()
        with (
            patch.object(prerequisites, "ROOT", root),
            patch.dict(os.environ, {}, clear=True),
            patch.object(sys, "argv", ["check_prerequisites.py", "--services", "foundry", "--stage", "bicep"]),
            patch.object(prerequisites.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)) as run,
        ):
            self.assertEqual(1, prerequisites.run_cli())
        self.assertEqual(str(python), run.call_args.args[0][0])
        self.assertEqual(["--services", "foundry", "--stage", "bicep"], run.call_args.args[0][3:])
        self.assertEqual(str(selected), run.call_args.kwargs["env"][prerequisites.REEXEC_ENVIRONMENT])
        self.assertTrue(run.call_args.kwargs["env"]["PATH"].startswith(str(python.parent)))

    def test_cli_reports_broken_selected_environment_without_falling_back(self) -> None:
        root = Path(self.temporary.name) / "workspace"
        selected = root / ".venv"
        error = io.StringIO()
        with (
            patch.object(prerequisites, "ROOT", root),
            patch.dict(os.environ, {prerequisites.REEXEC_ENVIRONMENT: str(selected)}),
            patch.object(sys, "argv", ["check_prerequisites.py", "--json"]),
            patch.object(prerequisites, "main") as main,
            contextlib.redirect_stderr(error),
        ):
            self.assertEqual(2, prerequisites.run_cli())
        main.assert_not_called()
        self.assertIn("failed to start correctly", error.getvalue())

    def test_checkov_cli_must_exist_and_run_in_selected_environment(self) -> None:
        root = Path(self.temporary.name) / "workspace"
        python_results = [
            {"id": "venv", "ok": True}, {"id": "python-package:checkov", "ok": True},
        ]
        with patch.object(prerequisites.shutil, "which", return_value=None):
            self.assertFalse(prerequisites.checkov_cli_check(root, python_results)["ok"])
        scripts = root / ".venv" / ("Scripts" if os.name == "nt" else "bin")
        executable = str(scripts / "checkov")
        for code in (0, 1):
            with (
                self.subTest(code=code),
                patch.object(prerequisites.shutil, "which", return_value=executable) as which,
                patch.object(prerequisites, "run_command", return_value=(code, "version")) as run,
            ):
                result = prerequisites.checkov_cli_check(root, python_results)
            self.assertEqual(code == 0, result["ok"])
            self.assertIn(str(root / ".venv"), which.call_args.kwargs["path"])
            run.assert_called_once_with([executable, "--version"])
        with (
            patch.object(prerequisites.shutil, "which", return_value=str(root / "other" / "checkov")),
            patch.object(prerequisites, "run_command") as run,
        ):
            self.assertFalse(prerequisites.checkov_cli_check(root, python_results)["ok"])
        run.assert_not_called()
        with patch.object(prerequisites, "run_command") as run:
            self.assertFalse(prerequisites.checkov_cli_check(root, [{"id": "venv", "ok": False}])["ok"])
        run.assert_not_called()

    @unittest.skipUnless(os.name == "nt", "Windows sync notice")
    def test_synced_json_checks_keep_notice_on_stderr(self) -> None:
        root = Path(self.temporary.name) / "OneDrive" / "workspace"
        output, error = io.StringIO(), io.StringIO()
        with (
            patch.object(prerequisites, "ROOT", root),
            patch.object(sys, "argv", ["check_prerequisites.py", "--json"]),
            patch.object(prerequisites, "service_report", return_value={"ready": True, "checks": []}),
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(error),
        ):
            self.assertEqual(0, prerequisites.main())
        self.assertTrue(json.loads(output.getvalue())["ready"])
        self.assertIn("SharePoint certificate-file sync restrictions", error.getvalue())

    def test_k6_is_checked_only_for_selected_load_tests_and_gates_validation(self) -> None:
        profile = prerequisites.profiles.plan(["foundry"], load_tests=True)
        self.assertEqual(["local-validation"], next(
            item["stages"] for item in prerequisites.planned_checks(profile) if item["id"] == "k6"
        ))
        checks = [
            prerequisites.check(key, key, True, "Synthetic ready")
            for key in {key for keys in profile["stages"].values() for key in keys} if key != "k6"
        ]
        with (
            patch.object(prerequisites, "scoped_checks", return_value=
                         checks + [prerequisites.check("k6", "k6", False, "Missing")]) as collector,
        ):
            report = prerequisites.service_report(["foundry"], load_tests=True)
        self.assertIn("k6", collector.call_args.args[1])
        self.assertEqual([], report["blockedStages"]["application"])
        self.assertEqual(["k6"], report["blockedStages"]["local-validation"])
        self.assertNotIn("k6", prerequisites.profiles.plan(["foundry"])["stages"]["local-validation"])

    @unittest.skipUnless(os.name == "nt", "Windows k6 installation")
    def test_existing_k6_is_added_to_child_path_without_host_changes(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            executable = root / "programs" / "k6" / "k6.exe"
            executable.parent.mkdir(parents=True)
            executable.touch()
            with patch.dict(os.environ, {"PATH": "", "ProgramFiles": str(root / "programs")}):
                environment = prerequisites.execution_environment(root)
                self.assertEqual("", os.environ["PATH"])
            self.assertEqual(executable, Path(shutil.which("k6", path=environment["PATH"])))

    def test_manifest_declares_load_tests_explicitly(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest = root / "generated-scenarios" / "example" / "scenario-manifest.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text('{"validationTools": ["k6"]}', encoding="utf-8")
            self.assertTrue(prerequisites.profiles.requires_load_tests(root, "example"))
            manifest.write_text('{"validationTools": "k6"}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "validationTools"):
                prerequisites.profiles.requires_load_tests(root, "example")

    def test_nuget_probe_uses_normal_powershell_tls_and_bounded_metadata_validation(self) -> None:
        with (
            patch.object(prerequisites.shutil, "which", return_value="pwsh"),
            patch.object(prerequisites, "run_command", return_value=(0, "Metadata verified")) as run,
        ):
            result = prerequisites.nuget_check()
        self.assertTrue(result["ok"])
        command = run.call_args.args[0]
        self.assertEqual(["pwsh", "-NoProfile", "-NonInteractive", "-Command"], command[:4])
        self.assertIn("-TimeoutSec 30", command[4])
        self.assertIn(prerequisites.NUGET_METADATA_URL, command[4])
        self.assertIn("PackageBaseAddress/3.0.0", command[4])
        self.assertNotIn("api.nuget.org", command[4])
        self.assertEqual(75, run.call_args.kwargs["timeout"])
        self.assertIn("$metadata.versions -is [array]", command[4])
        self.assertNotIn("SkipCertificateCheck", command[4])
        self.assertNotIn("SecurityProtocol", command[4])
        self.assertIn("metadata only", result["detail"])

    def test_repository_nuget_sources_use_only_the_approved_proxy(self) -> None:
        import xml.etree.ElementTree as ET

        sources = ET.parse(ROOT / "NuGet.Config").getroot().find("packageSources")
        self.assertEqual(["clear", "add"], [entry.tag for entry in sources])
        self.assertEqual(
            {"key": "MicrosoftPackageFeedProxy", "value": prerequisites.NUGET_METADATA_URL},
            sources.find("add").attrib,
        )

    @unittest.skipUnless(shutil.which("pwsh"), "PowerShell required for local probe fixtures")
    def test_nuget_script_validates_feed_and_metadata_without_network(self) -> None:
        for index, metadata, ready in (
            ('{"resources":[{"@type":"PackageBaseAddress/3.0.0","@id":"https://feed.test/flat/"}]}',
             '{"versions":["1.0.0"]}', True),
            ('{"resources":[]}', '{"versions":["1.0.0"]}', False),
            ('{"resources":[{"@type":"PackageBaseAddress/3.0.0","@id":"http://feed.test/flat/"}]}',
             '{"versions":["1.0.0"]}', False),
            ('{"resources":[{"@type":"PackageBaseAddress/3.0.0","@id":"https://feed.test/flat/"}]}',
             '{"versions":[3]}', False),
        ):
            with self.subTest(index=index, metadata=metadata):
                fixture = (
                    "function Invoke-RestMethod { param($Uri, $TimeoutSec, $ErrorAction) "
                    f"if ($Uri -eq '{prerequisites.NUGET_METADATA_URL}') "
                    f"{{ '{index}' | ConvertFrom-Json }} else {{ '{metadata}' | ConvertFrom-Json }} }}; "
                )
                code, output = prerequisites.run_command(
                    ["pwsh", "-NoProfile", "-NonInteractive", "-Command", fixture + prerequisites.NUGET_SMOKE],
                )
                self.assertEqual(ready, code == 0, output)

    def test_nuget_probe_failures_remain_setup_errors_without_install_or_retry(self) -> None:
        for message in ("Remote TLS HandshakeFailure", "Operation timed out", "Malformed metadata response"):
            with (
                self.subTest(message=message),
                patch.object(prerequisites.shutil, "which", return_value="pwsh"),
                patch.object(prerequisites, "run_command", return_value=(1, message)) as run,
            ):
                result = prerequisites.nuget_check()
                self.assertFalse(result["ok"])
                self.assertIn(message, result["detail"])
                self.assertIn("Do not disable certificate validation", result["fix"])
                run.assert_called_once()

    def test_nuget_probe_missing_powershell_does_not_claim_network_success(self) -> None:
        with (
            patch.object(prerequisites.shutil, "which", return_value=None),
            patch.object(prerequisites, "run_command") as run,
        ):
            result = prerequisites.nuget_check()
        self.assertFalse(result["ok"])
        self.assertIn("probe was not run", result["detail"])
        run.assert_not_called()

    @unittest.skipUnless(os.name == "nt", "Windows installation locations")
    def test_execution_environment_resolves_existing_tools_without_changing_host_path(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            programs = root / "programs"
            graphviz = programs / "Graphviz" / "bin" / "dot.exe"
            dotnet = programs / "dotnet" / "dotnet.exe"
            for executable in (graphviz, dotnet):
                executable.parent.mkdir(parents=True)
                executable.touch()
            with patch.dict(os.environ, {"PATH": "", "ProgramFiles": str(programs)}):
                before = dict(os.environ)
                environment = prerequisites.execution_environment(root)
                self.assertEqual(before, dict(os.environ))
                self.assertEqual(graphviz, Path(shutil.which("dot", path=environment["PATH"])))
                self.assertEqual(dotnet, Path(shutil.which("dotnet", path=environment["PATH"])))
                self.assertEqual(environment["PATH"], prerequisites.execution_environment(root)["PATH"])

    @unittest.skipUnless(os.name == "nt", "Windows installation locations")
    def test_execution_environment_preserves_selected_tools_and_does_not_invent_installations(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            selected = root / "selected"
            selected.mkdir()
            (selected / "dot.exe").touch()
            with patch.dict(os.environ, {"PATH": str(selected), "ProgramFiles": str(root / "absent")}):
                environment = prerequisites.execution_environment(root)
            self.assertEqual(str(selected), environment["PATH"])
            self.assertNotIn(str(root / "absent"), environment["PATH"])

    def tool(self, identifier: str) -> tuple:
        return next(item for item in prerequisites.TOOLS if item[0] == identifier)

    def test_missing_executable_is_an_explicit_failure(self) -> None:
        with patch.object(prerequisites.shutil, "which", return_value=None):
            result = prerequisites.tool_check(self.tool("graphviz"))
        self.assertFalse(result["ok"])
        self.assertEqual("Graphviz.Graphviz", result["winget"])
        self.assertIn("PATH", result["detail"])

    def test_dotnet_requires_stable_sdk_10_not_runtime_or_other_major(self) -> None:
        for output, ready in (
            ("Microsoft.NETCore.App 10.0.1 [runtime]", False),
            ("9.0.100 [sdk]\n11.0.100 [sdk]", False),
            ("10.0.100-preview.7 [sdk]", False),
            ("9.0.100 [sdk]\n10.0.402 [C:\\Program Files\\dotnet\\sdk]", True),
        ):
            with (
                self.subTest(output=output),
                patch.object(prerequisites.shutil, "which", return_value="dotnet"),
                patch.object(prerequisites, "run_command", return_value=(0, output)),
            ):
                self.assertEqual(ready, prerequisites.tool_check(self.tool("dotnet"))["ok"])

    def test_failed_version_probe_never_passes(self) -> None:
        with (
            patch.object(prerequisites.shutil, "which", return_value="dotnet"),
            patch.object(prerequisites, "run_command", return_value=(7, "10.0.100 [sdk]")),
        ):
            self.assertFalse(prerequisites.tool_check(self.tool("dotnet"))["ok"])

    def test_graphviz_must_identify_itself(self) -> None:
        with (
            patch.object(prerequisites.shutil, "which", return_value="dot"),
            patch.object(prerequisites, "run_command", return_value=(0, "unrelated dot command")),
        ):
            self.assertFalse(prerequisites.tool_check(self.tool("graphviz"))["ok"])

    def test_docker_distinguishes_missing_cli_from_a_stopped_or_wrong_engine(self) -> None:
        spec = ("docker", "Docker Linux engine", "docker", ["info"], None, "Docker.DockerDesktop")
        with patch.object(prerequisites.shutil, "which", return_value=None):
            result = prerequisites.tool_check(spec)
            self.assertFalse(result["installed"])
            self.assertEqual("not-found", result["state"])
        for code, output, ready in ((1, "pipe not found", False), (0, "28.0.1 windows", False),
                                    (0, "28.0.1 linux", True)):
            with (
                self.subTest(output=output),
                patch.object(prerequisites.shutil, "which", return_value="docker.exe"),
                patch.object(prerequisites, "run_command", return_value=(code, output)),
            ):
                result = prerequisites.tool_check(spec)
            self.assertEqual(ready, result["ok"])
            self.assertTrue(result["installed"])
            if not ready:
                self.assertIn("Start Docker Desktop", result["fix"])
                self.assertEqual("engine-unavailable", result["state"])

    def test_service_report_aggregates_failures_without_blocking_unrelated_stages(self) -> None:
        identifiers = {tool for tools in prerequisites.profiles.plan(["container-apps"])["stages"].values()
                       for tool in tools}
        checks = [prerequisites.check(key, key, key not in {"docker", "graphviz"}, "Synthetic result")
                  for key in identifiers]
        with patch.object(prerequisites, "scoped_checks", return_value=checks):
            report = prerequisites.service_report(["container-apps"])
        self.assertFalse(report["ready"])
        self.assertEqual(["graphviz"], report["blockedStages"]["diagrams"])
        self.assertEqual([], report["blockedStages"]["bicep"])
        self.assertEqual(["docker"], report["blockedStages"]["local-validation"])
        self.assertEqual([], report["blockedStages"]["requirements"])

    def test_requirements_stage_does_not_probe_future_build_tools_or_network(self) -> None:
        with (
            patch.object(prerequisites, "tool_check") as tool,
            patch.object(prerequisites, "run_command") as run,
            patch.object(prerequisites, "nuget_check") as nuget,
        ):
            report = prerequisites.service_report(["container-apps"], stage="requirements")
        self.assertTrue(report["ready"])
        self.assertEqual([], report["checks"])
        tool.assert_not_called()
        run.assert_not_called()
        nuget.assert_not_called()

    def test_remote_deployment_probes_only_minimum_tools(self) -> None:
        with (
            patch.object(prerequisites, "tool_check",
                         side_effect=lambda spec: prerequisites.check(spec[0], spec[1], True, "Synthetic")) as tool,
            patch.object(prerequisites, "run_command") as run,
            patch.object(prerequisites, "nuget_check") as nuget,
        ):
            report = prerequisites.service_report(["container-apps"], "remote", purpose="deployment")
        self.assertTrue(report["ready"])
        self.assertEqual({"azure-cli", "azd", "bicep", "powershell"}, {
            call.args[0][0] for call in tool.call_args_list
        })
        run.assert_not_called()
        nuget.assert_not_called()

    def test_retired_runner_dependencies_are_not_required(self) -> None:
        self.assertNotIn("copilot", {item[0] for item in prerequisites.TOOLS})
        self.assertNotIn("playwright", {name for name, _ in prerequisites.package_requirements(ROOT)})

    def test_minimum_versions_handle_padding_and_prereleases(self) -> None:
        for actual, minimum, ready in (
            ("10.0", "10", True), ("10.0rc1", "10.0", False),
            ("10.0.dev1", "10.0", False), ("10.0.post1", "10.0", True),
            ("11.0rc1", "10.0", True), ("9.9", "10.0", False), ("invalid", "10.0", False),
        ):
            with self.subTest(actual=actual):
                self.assertEqual(ready, prerequisites.minimum_satisfied(actual, minimum))

    def test_python_requirements_use_manifest_and_report_missing_metadata(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "requirements.txt").write_text("# comment\npillow>=10.0\n", encoding="utf-8")
            with (
                patch.object(prerequisites.importlib.metadata, "version",
                             side_effect=importlib.metadata.PackageNotFoundError("pillow")),
                patch.object(prerequisites, "run_command", return_value=(1, "broken dependency")),
            ):
                checks = {item["id"]: item for item in prerequisites.python_checks(root)}
            self.assertFalse(checks["venv"]["ok"])
            self.assertFalse(checks["python-package:pillow"]["ok"])
            self.assertIn("pillow>=10.0", checks["python-package:pillow"]["detail"])
            self.assertFalse(checks["pip-health"]["ok"])
            (root / "requirements.txt").write_text("pillow==10.0\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Unsupported"):
                prerequisites.python_checks(root)

    def test_timeout_and_os_errors_are_explicit(self) -> None:
        for error in (OSError("denied"), subprocess.TimeoutExpired("dot", 45)):
            with (
                self.subTest(error=type(error).__name__),
                patch.object(prerequisites.subprocess, "run", side_effect=error),
            ):
                code, detail = prerequisites.run_command(["dot", "-V"])
                self.assertNotEqual(0, code)
                self.assertIn(type(error).__name__, detail)

    def test_report_runs_real_smoke_command_only_when_dependencies_pass(self) -> None:
        for packages_ready, render_code in ((False, 0), (True, 1), (True, 0)):
            with (
                self.subTest(packages_ready=packages_ready, render_code=render_code),
                patch.object(prerequisites, "python_checks", return_value=[
                    prerequisites.check("python-package:diagrams", "diagrams", packages_ready, "test"),
                ]),
                patch.object(prerequisites, "tool_check", side_effect=lambda spec:
                             prerequisites.check(spec[0], spec[1], True, "test")),
                patch.object(prerequisites, "nuget_check", return_value=
                             prerequisites.check("nuget-https", "NuGet HTTPS/TLS", True, "Synthetic metadata probe")),
                patch.object(prerequisites, "checkov_cli_check", return_value=
                             prerequisites.check("checkov-cli", "Checkov CLI", True, "Synthetic CLI probe")),
                patch.object(prerequisites, "run_command", return_value=(render_code, "PNG result")) as run,
            ):
                report = prerequisites.build_report(contributor=True, docker=True)
            self.assertEqual(packages_ready and render_code == 0, report["ready"])
            self.assertEqual(packages_ready, run.called)
            if packages_ready:
                self.assertEqual(prerequisites.DIAGRAM_SMOKE, run.call_args.args[0][-1])
            self.assertIn("node", [item["id"] for item in report["checks"]])
            self.assertIn("docker", [item["id"] for item in report["checks"]])
            self.assertIn("nuget-https", [item["id"] for item in report["checks"]])

    def test_smoke_script_verifies_png_and_cleans_temporary_directory(self) -> None:
        self.assertIn("with tempfile.TemporaryDirectory(", prerequisites.DIAGRAM_SMOKE)
        self.assertIn('image.format == "PNG"', prerequisites.DIAGRAM_SMOKE)
        self.assertIn("image.verify()", prerequisites.DIAGRAM_SMOKE)

    def test_active_guidance_uses_baseline_tools_instead_of_worker_installs(self) -> None:
        skills = ROOT / ".github" / "skills"
        validation = (skills / "az-azure-validate" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("az bicep build --file", validation)
        self.assertIn("az bicep lint --file", validation)
        self.assertNotIn("\nbicep build ", validation)
        self.assertNotIn("\nbicep lint ", validation)
        consolidated = (skills / "az-consolidated" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("PREREQUISITES.md", consolidated)
        self.assertNotIn("choco install graphviz", consolidated)


@unittest.skipUnless(os.name == "nt" and shutil.which("pwsh"), "Windows PowerShell setup")
class WindowsSetupTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="fbc setup test ")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "OneDrive" / "workspace"
        self.root.mkdir(parents=True)
        self.local_app_data = Path(self.temporary.name) / "localappdata"
        self.environment = self.local_app_data / "FBCBuilder" / ".venv"
        self.environment_patch = patch.dict(os.environ, {"LOCALAPPDATA": str(self.local_app_data)})
        self.environment_patch.start()
        self.addCleanup(self.environment_patch.stop)
        (self.root / "scripts").mkdir()
        self.script = self.root / "scripts" / "Install-Prerequisites.ps1"
        shutil.copyfile(ROOT / "scripts" / self.script.name, self.script)
        self.report = {
            "ready": False, "checks": [
                prerequisites.check("graphviz", "Graphviz", False, "missing", "Graphviz.Graphviz"),
                prerequisites.check("venv", "Environment", False, "missing"),
                {**prerequisites.check("python-package:checkov", "Checkov", False, "missing"),
                 "requirement": "checkov>=3.0"},
                prerequisites.check("bicep", "Bicep", False, "missing"),
            ], "notChecked": ["authentication"],
        }
        (self.root / "scripts" / "check_prerequisites.py").write_text(
            f"import json\nprint(json.dumps({self.report!r}))\nraise SystemExit(1)\n", encoding="utf-8",
        )
        (self.root / "requirements.txt").write_text("", encoding="utf-8")
        self.bin = self.root / "bin"
        self.bin.mkdir()
        self.sentinel = self.root / "installer-called"
        for command in ("winget", "az"):
            (self.bin / f"{command}.cmd").write_text(
                f'@echo off\r\necho forbidden>"{self.sentinel}"\r\nexit /b 99\r\n', encoding="utf-8",
            )

    def run_setup(self, *arguments: str) -> subprocess.CompletedProcess:
        result = subprocess.run(
            ["pwsh", "-NoProfile", "-File", str(self.script), "-Profile", "authoring",
             "-PythonExecutable", sys.executable, *arguments],
            env={**os.environ, "PATH": str(self.bin) + os.pathsep + os.environ["PATH"]},
            capture_output=True, text=True, timeout=30, check=False,
        )
        self.assertFalse(self.sentinel.exists(), result.stdout + result.stderr)
        return result

    def test_check_only_reports_missing_tools_without_mutations(self) -> None:
        result = self.run_setup("-CheckOnly", "-Json")
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertFalse(json.loads(result.stdout)["ready"])
        self.assertFalse((self.root / ".venv").exists())
        self.assertFalse(self.environment.exists())
        self.assertIn("SharePoint certificate-file sync restrictions", result.stderr)

    def test_setup_matches_python_selection_for_local_and_custom_synced_clones(self) -> None:
        base = Path(self.temporary.name)
        with patch.dict(os.environ, {"OneDriveCommercial": str(base / "Company files")}):
            for root in (base / "workspace", self.root, base / "Company files" / "workspace",
                         base / "Company files backup" / "workspace"):
                with self.subTest(root=root):
                    script = str(self.script).replace("'", "''")
                    quoted_root = str(root).replace("'", "''")
                    result = subprocess.run(
                        ["pwsh", "-NoProfile", "-Command",
                         f". '{script}'; Get-SetupEnvironment -RepositoryRoot '{quoted_root}'"],
                        capture_output=True, text=True, timeout=15, check=False,
                    )
                    self.assertEqual(0, result.returncode, result.stderr)
                    self.assertEqual(str(prerequisites.virtual_environment(root)), result.stdout.strip())

    def test_setup_detects_registered_sharepoint_library(self) -> None:
        script = str(self.script).replace("'", "''")
        library = str(Path(self.temporary.name) / "Team documents").replace("'", "''")
        result = subprocess.run(
            ["pwsh", "-NoProfile", "-Command",
             f". '{script}'; "
             "function Test-Path { param($LiteralPath) return $true }; "
             "function Get-ChildItem { param($LiteralPath) [PSCustomObject]@{PSPath='library'} }; "
             f"function Get-ItemProperty {{ param($LiteralPath) [PSCustomObject]@{{MountPoint='{library}'}} }}; "
             f"Get-SetupEnvironment -RepositoryRoot '{library}\\workspace'"],
            capture_output=True, text=True, timeout=15, check=False,
        )
        self.assertEqual(0, result.returncode, result.stderr)
        self.assertEqual(str(self.environment), result.stdout.strip())

    def test_json_output_stays_parseable_when_persisting_an_outcome(self) -> None:
        path = self.root / "check-outcome.json"
        result = self.run_setup("-CheckOnly", "-Json", "-ReportPath", str(path))
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertFalse(json.loads(result.stdout)["ready"])
        self.assertFalse(json.loads(path.read_text(encoding="utf-8"))["ready"])

    def test_whatif_does_not_install_or_create_environment_or_persist_path(self) -> None:
        graphviz = self.root / "graphviz"
        graphviz.mkdir()
        (graphviz / "dot.exe").touch()
        result = self.run_setup("-Install", "-WhatIf", "-GraphvizBin", str(graphviz))
        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        for operation in ("Graphviz", "virtual environment", "Python packages", "bicep install"):
            self.assertIn(operation, result.stdout)
        self.assertFalse((self.root / ".venv").exists())
        self.assertFalse(self.environment.exists())

    def test_install_requires_agreements(self) -> None:
        result = self.run_setup("-Install", "-GraphvizBin", str(self.root / "absent"))
        self.assertEqual(2, result.returncode)
        self.assertIn("AcceptPackageAgreements", result.stderr)

    def test_active_portal_or_writer_blocks_installation(self) -> None:
        for legacy, lease in ((False, False), (False, True), (True, True)):
            with self.subTest(legacy=legacy, lease=lease):
                state = self.root / (".hackbuilder-portal" if legacy else ".fbcbuilder-portal")
                state.mkdir(exist_ok=True)
                if lease:
                    (state / "projects").mkdir(exist_ok=True)
                    record = state / "projects" / "example.json"
                    record.write_text(json.dumps({"projectSlug": "example", "writer": {"runId": "test"}}))
                else:
                    record = state / "server.json"
                    record.write_text(json.dumps({"pid": os.getpid()}))
                result = self.run_setup(
                    "-Install", "-AcceptPackageAgreements", "-GraphvizBin", str(self.root / "absent"),
                )
                self.assertEqual(2, result.returncode)
                self.assertIn("writer lease" if lease else "Close the portal", result.stderr)
                self.assertFalse((self.root / ".venv").exists())
                record.unlink()

    def test_incomplete_environment_is_preserved(self) -> None:
        environment = self.environment
        environment.mkdir(parents=True)
        marker = environment / "preserve"
        marker.write_text("user data")
        result = self.run_setup("-Install", "-WhatIf", "-GraphvizBin", str(self.root / "absent"))
        self.assertEqual(2, result.returncode)
        self.assertIn("incomplete", result.stderr)
        self.assertEqual("user data", marker.read_text())

    def test_native_command_failures_and_exit_codes_are_not_success(self) -> None:
        script = str(self.script).replace("'", "''")
        python = sys.executable.replace("'", "''")
        result = subprocess.run(
            ["pwsh", "-NoProfile", "-Command",
             f". '{script}'; $result = Invoke-SetupCommand '{python}' @('-c', 'raise SystemExit(7)'); "
             "$result | ConvertTo-Json; "
             "try { Invoke-SetupCommand 'fbc-builder-nonexistent-executable' } catch { exit 23 }"],
            capture_output=True, text=True, timeout=15, check=False,
        )
        self.assertEqual(23, result.returncode, result.stderr)
        self.assertEqual(7, json.loads(result.stdout)["ExitCode"])

    def run_simulated_install(self, final_ready: bool) -> None:
        (self.root / "initial.json").write_text(json.dumps(self.report), encoding="utf-8")
        final = {**self.report, "ready": final_ready,
                 "checks": [{**item, "ok": final_ready} for item in self.report["checks"]]}
        (self.root / "final.json").write_text(json.dumps(final), encoding="utf-8")
        root = str(self.root).replace("'", "''")
        result = subprocess.run(
            ["pwsh", "-NoProfile", "-Command", f"""
$root = '{root}'
function Test-Python {{
    $global:LASTEXITCODE = 0
    if ($args -contains '-c') {{ return 'Simulated Python' }}
    if ($args -contains 'venv') {{
        $directory = Join-Path $args[-1] 'Scripts'
        $null = New-Item -ItemType Directory -Path $directory -Force
        $null = New-Item -ItemType File -Path (Join-Path $directory 'python.exe')
        return
    }}
    if ($args -contains 'pip') {{
        Set-Content -LiteralPath (Join-Path $root 'pip-completed') -Value 'simulated'
        return
    }}
    if ($args -contains '--json') {{
        $name = if (Test-Path (Join-Path $root 'pip-completed')) {{ 'final.json' }} else {{ 'initial.json' }}
        $json = Get-Content -LiteralPath (Join-Path $root $name) -Raw
        $global:LASTEXITCODE = if (($json | ConvertFrom-Json).ready) {{ 0 }} else {{ 1 }}
        $json
        return
    }}
    throw "Unexpected simulated Python invocation: $args"
}}
function Test-Winget {{
    $global:LASTEXITCODE = 0
    Add-Content -LiteralPath (Join-Path $root 'trace') -Value ($args -join ' ')
}}
function Test-Azure {{
    $global:LASTEXITCODE = 0
    Add-Content -LiteralPath (Join-Path $root 'trace') -Value ($args -join ' ')
}}
function Test-Dot {{ throw 'The simulated dot must not execute' }}
function Get-Command {{
    param([string]$Name, [string]$ErrorAction)
    $target = switch -Wildcard ($Name) {{
        '*python*' {{ 'Test-Python' }}
        'winget' {{ 'Test-Winget' }}
        'az' {{ 'Test-Azure' }}
        'dot' {{ 'Test-Dot' }}
        default {{ throw "Unexpected simulated executable: $Name" }}
    }}
    Microsoft.PowerShell.Core\\Get-Command -Name $target -CommandType Function
}}
& (Join-Path $root 'scripts\\Install-Prerequisites.ps1') -Install -AcceptPackageAgreements `
    -Profile authoring `
    -PythonExecutable python -GraphvizBin (Join-Path $root 'absent') `
    -ReportPath (Join-Path $root 'setup-result.json')
exit $LASTEXITCODE
"""],
            capture_output=True, text=True, timeout=20, check=False,
        )
        self.assertEqual(0 if final_ready else 1, result.returncode, result.stdout + result.stderr)
        outcome = json.loads((self.root / "setup-result.json").read_text(encoding="utf-8"))
        self.assertEqual(final_ready, outcome["ready"])
        self.assertEqual(final_ready, outcome["verification"]["ready"])
        trace = (self.root / "trace").read_text(encoding="utf-8")
        self.assertIn("--id Graphviz.Graphviz --exact --source winget", trace)
        self.assertIn("bicep install", trace)
        self.assertTrue((self.environment / "Scripts" / "python.exe").exists())
        self.assertFalse((self.root / ".venv").exists())
        self.assertTrue((self.root / "pip-completed").exists())
        self.assertFalse((self.root / "browser-completed").exists())

    def test_install_sequence_with_simulated_tools_rechecks_before_success(self) -> None:
        self.run_simulated_install(final_ready=True)

    def test_successful_install_commands_cannot_hide_final_unmet_checks(self) -> None:
        self.run_simulated_install(final_ready=False)


if __name__ == "__main__":
    unittest.main()
