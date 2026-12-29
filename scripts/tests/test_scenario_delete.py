"""Verify confirmed deletion stays within one local scenario."""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import scenario_catalog
import scenario_delete


class ScenarioDeletionTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name).resolve()
        self.root = self.base / "repo"
        self.root.mkdir()
        self.workspace = self.root / "generated-scenarios" / "test-scenario"
        self.state = self.root / ".fbcbuilder-portal" / "scenarios" / "test-scenario"
        self.neighbor = self.root / "generated-scenarios" / "other-scenario"
        self.state.mkdir(parents=True)
        self.neighbor.mkdir(parents=True)
        (self.state / "request.json").write_text("{}", encoding="utf-8")
        (self.neighbor / "keep.txt").write_text("keep", encoding="utf-8")

    def test_exact_confirmation_removes_only_the_selected_workspace_and_history(self) -> None:
        self.workspace.mkdir()
        (self.workspace / "scenario-manifest.json").write_text("{}", encoding="utf-8")
        legacy = self.root / ".hackbuilder-portal" / "scenarios" / "test-scenario"
        legacy.mkdir(parents=True)
        record = self.root / ".hackbuilder-portal" / "projects" / "test-scenario.json"
        record.parent.mkdir()
        record.write_text("{}", encoding="utf-8")
        result = scenario_delete.delete(self.root, "test-scenario", "test-scenario")
        self.assertEqual("deleted", result["status"])
        self.assertFalse(self.workspace.exists())
        self.assertFalse(self.state.exists())
        self.assertFalse(legacy.exists())
        self.assertFalse(record.exists())
        self.assertTrue((self.neighbor / "keep.txt").exists())
        self.assertFalse(any(item["id"] == "test-scenario" for item in scenario_catalog.discover(self.root)["scenarios"]))

    def test_invalid_confirmation_and_worker_leave_everything_untouched(self) -> None:
        self.workspace.mkdir()
        for slug, confirmation in (("../test-scenario", "../test-scenario"), ("test-scenario", "Test-scenario")):
            with self.subTest(slug=slug), self.assertRaises(ValueError):
                scenario_delete.delete(self.root, slug, confirmation)
        record = self.root / ".hackbuilder-portal" / "projects" / "test-scenario.json"
        record.parent.mkdir(parents=True)
        record.write_text(json.dumps({"writer": "active"}), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "worker"):
            scenario_delete.delete(self.root, "test-scenario", "test-scenario")
        self.assertTrue(self.workspace.exists())
        self.assertTrue(self.state.exists())

    @unittest.skipUnless(os.name == "nt", "Windows junction")
    def test_expected_junction_deletes_its_project_but_rejects_another_target(self) -> None:
        external = self.base / "azd-projects" / "test-scenario"
        external.mkdir(parents=True)
        (external / "data.txt").write_text("data", encoding="utf-8")
        command = "New-Item -ItemType Junction -Path $env:TEST_LINK -Target $env:TEST_TARGET | Out-Null"
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                       env={**os.environ, "TEST_LINK": str(self.workspace), "TEST_TARGET": str(self.neighbor)},
                       check=True, capture_output=True)
        with self.assertRaisesRegex(ValueError, "expected adjacent"):
            scenario_delete.delete(self.root, "test-scenario", "test-scenario")
        self.assertTrue((self.neighbor / "keep.txt").exists())
        os.rmdir(self.workspace)
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                       env={**os.environ, "TEST_LINK": str(self.workspace), "TEST_TARGET": str(external)},
                       check=True, capture_output=True)
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                       env={**os.environ, "TEST_LINK": str(external / "nested-link"), "TEST_TARGET": str(self.neighbor)},
                       check=True, capture_output=True)
        scenario_delete.delete(self.root, "test-scenario", "test-scenario")
        self.assertFalse(os.path.lexists(self.workspace))
        self.assertFalse(external.exists())
        self.assertTrue((self.neighbor / "keep.txt").exists())

    def test_brief_only_scenario_can_be_deleted(self) -> None:
        scenario_delete.delete(self.root, "test-scenario", "test-scenario")
        self.assertFalse(self.state.exists())
        with self.assertRaises(FileNotFoundError):
            scenario_delete.delete(self.root, "test-scenario", "test-scenario")

    def test_unlinked_adjacent_folder_blocks_normal_deletion_without_removing_anything(self) -> None:
        self.workspace.mkdir()
        external = self.base / "azd-projects" / "test-scenario"
        external.mkdir(parents=True)
        (external / "keep.txt").write_text("keep", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "unlinked folder"):
            scenario_delete.delete(self.root, "test-scenario", "test-scenario")
        self.assertTrue(self.workspace.exists())
        self.assertTrue(self.state.exists())
        self.assertTrue((external / "keep.txt").exists())

    def test_orphan_removal_requires_confirmation_and_unchanged_unlinked_folder(self) -> None:
        external = self.base / "azd-projects" / "test-scenario"
        external.mkdir(parents=True)
        (external / "data.txt").write_text("data", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "state or history"):
            scenario_delete.orphan_workspace(self.root, "test-scenario")
        (self.state / "request.json").unlink()
        self.state.rmdir()
        identity = scenario_delete.orphan_identity(external)
        with self.assertRaisesRegex(ValueError, "exact scenario name"):
            scenario_delete.delete_orphan(self.root, "test-scenario", "wrong", identity)
        with self.assertRaisesRegex(ValueError, "changed"):
            scenario_delete.delete_orphan(self.root, "test-scenario", "test-scenario", "stale")
        self.workspace.mkdir()
        with self.assertRaisesRegex(ValueError, "workspace still exists"):
            scenario_delete.delete_orphan(self.root, "test-scenario", "test-scenario", identity)
        self.workspace.rmdir()
        record = self.root / ".hackbuilder-portal" / "projects" / "test-scenario.json"
        record.parent.mkdir(parents=True)
        record.write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "state or history"):
            scenario_delete.delete_orphan(self.root, "test-scenario", "test-scenario", identity)
        record.unlink()
        self.assertTrue((external / "data.txt").exists())
        scenario_delete.delete_orphan(self.root, "test-scenario", "test-scenario", identity)
        self.assertFalse(external.exists())
        self.assertTrue((self.neighbor / "keep.txt").exists())

    @unittest.skipUnless(os.name == "nt", "Windows junction")
    def test_orphan_removal_refuses_redirected_adjacent_folder(self) -> None:
        (self.state / "request.json").unlink()
        self.state.rmdir()
        external = self.base / "azd-projects" / "test-scenario"
        external.parent.mkdir()
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        "New-Item -ItemType Junction -Path $env:TEST_LINK -Target $env:TEST_TARGET | Out-Null"],
                       env={**os.environ, "TEST_LINK": str(external), "TEST_TARGET": str(self.neighbor)},
                       check=True, capture_output=True)
        self.addCleanup(os.rmdir, external)
        with self.assertRaisesRegex(ValueError, "not an unlinked regular directory"):
            scenario_delete.orphan_workspace(self.root, "test-scenario")
        self.assertTrue((self.neighbor / "keep.txt").exists())

    def test_partial_failure_is_reported_explicitly(self) -> None:
        self.workspace.mkdir()
        with patch.object(scenario_delete.shutil, "rmtree", side_effect=PermissionError("access denied")):
            with self.assertRaisesRegex(RuntimeError, "may already have been removed"):
                scenario_delete.delete(self.root, "test-scenario", "test-scenario")
        self.assertTrue(self.state.exists())

    @unittest.skipUnless(os.name == "nt", "Windows read-only attributes")
    def test_confirmed_deletion_removes_readonly_history_and_workspace(self) -> None:
        self.workspace.mkdir()
        nested = self.state / "chat-open"
        nested.mkdir()
        history_file = nested / "message.txt"
        history_file.write_text("test", encoding="utf-8")
        record = self.root / ".fbcbuilder-portal" / "projects" / "test-scenario.json"
        record.parent.mkdir()
        record.write_text("{}", encoding="utf-8")
        for path in (self.workspace, history_file, nested, self.state, record):
            path.chmod(stat.S_IREAD)
            self.addCleanup(lambda p=path: p.chmod(stat.S_IWRITE) if p.exists() else None)

        scenario_delete.delete(self.root, "test-scenario", "test-scenario")

        self.assertFalse(self.workspace.exists())
        self.assertFalse(self.state.exists())
        self.assertFalse(record.exists())
        self.assertTrue((self.neighbor / "keep.txt").exists())

    @unittest.skipUnless(os.name == "nt", "Windows read-only attributes")
    def test_readonly_recovery_refuses_junctions_and_other_permission_failures(self) -> None:
        import ctypes

        link = self.state / "nested-link"
        subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command",
                        "New-Item -ItemType Junction -Path $env:TEST_LINK -Target $env:TEST_TARGET | Out-Null"],
                       env={**os.environ, "TEST_LINK": str(link), "TEST_TARGET": str(self.neighbor)},
                       check=True, capture_output=True)
        self.addCleanup(lambda: os.rmdir(link) if os.path.lexists(link) else None)
        with self.assertRaises(PermissionError):
            scenario_delete.retry_readonly_windows(os.rmdir, str(link), ctypes.WinError(5))
        neighbor_file = self.neighbor / "keep.txt"
        neighbor_file.chmod(stat.S_IREAD)
        self.addCleanup(lambda: neighbor_file.chmod(stat.S_IWRITE) if neighbor_file.exists() else None)
        with self.assertRaises(PermissionError):
            scenario_delete.retry_readonly_windows(os.unlink, str(link / "keep.txt"), ctypes.WinError(5))
        self.assertTrue(neighbor_file.stat().st_file_attributes & stat.FILE_ATTRIBUTE_READONLY)
        with self.assertRaises(PermissionError):
            scenario_delete.retry_readonly_windows(os.rmdir, str(self.state), ctypes.WinError(5))
        self.assertTrue(neighbor_file.exists())
        self.assertTrue(self.state.exists())

    @unittest.skipUnless(os.name == "nt", "Windows read-only attributes")
    def test_readonly_recovery_failure_reports_partial_deletion(self) -> None:
        nested = self.state / "chat-open"
        nested.mkdir()
        nested.chmod(stat.S_IREAD)
        self.addCleanup(lambda: nested.chmod(stat.S_IWRITE) if nested.exists() else None)
        with patch.object(scenario_delete, "retry_readonly_windows", side_effect=PermissionError("access denied")):
            with self.assertRaisesRegex(RuntimeError, "may already have been removed"):
                scenario_delete.delete(self.root, "test-scenario", "test-scenario")
        self.assertTrue(nested.exists())
        self.assertTrue((self.neighbor / "keep.txt").exists())


if __name__ == "__main__":
    unittest.main()
