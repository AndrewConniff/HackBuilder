"""Verify bounded read-only previews for existing Skillable repositories."""

import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import skillable_delivery
import skillable_test_preview as preview


class SkillableTestPreviewTests(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        (self.root / "README.md").write_text("Repository", encoding="utf-8")
        for audience in preview.AUDIENCES:
            folder = self.root / f"{audience} Assets"
            folder.mkdir()
            (self.root / f"{audience} Instructions").mkdir()
            (folder / "Initialize.ps1").write_text('Write-Output "initialization prepared for test"', encoding="utf-8")
            template = {"$schema": skillable_delivery.TEMPLATE_SCHEMA, "contentVersion": "1.0.0.0", "resources": []}
            (folder / "azuredeploy.json").write_text(json.dumps(template), encoding="utf-8")

    def test_preview_reports_limitations_and_detects_changes(self) -> None:
        result = preview.preview(self.root)
        self.assertTrue(result["eligible"])
        self.assertIn(
            "Static checks do not prove deployment, initialization, application behavior or Skillable import.",
            result["warnings"],
        )
        self.assertTrue(any("only reports preparation" in warning for warning in result["warnings"]))
        self.assertTrue(any("not full JSON Schema validation" in warning for warning in result["warnings"]))
        (self.root / "README.md").write_text("Changed", encoding="utf-8")
        self.assertNotEqual(result["fingerprint"], preview.preview(self.root)["fingerprint"])

    def test_policy_failure_and_literal_credentials_block_publication(self) -> None:
        template = self.root / "Coach Assets" / "azuredeploy.json"
        template.write_text(json.dumps({"$schema": skillable_delivery.TEMPLATE_SCHEMA, "resources": [
            {"type": "Microsoft.Compute/virtualMachines", "apiVersion": "2023-01-01", "name": "forbidden"},
        ]}), encoding="utf-8")
        (self.root / "Challenger Assets" / "code.cs").write_text(
            'var x = new { password = "abcdefghijklmnop" };', encoding="utf-8",
        )
        result = preview.preview(self.root)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("resource policy" in item for item in result["errors"]))
        self.assertTrue(any("credential" in item for item in result["errors"]))
        self.assertFalse(preview.credential_matches("var x = new { password = ParticipantPasswordValue };", ".cs"))

    def test_non_utf8_initializer_is_a_blocking_error(self) -> None:
        (self.root / "Coach Assets" / "Initialize.ps1").write_bytes(b"\xff")
        result = preview.preview(self.root)
        self.assertFalse(result["eligible"])
        self.assertTrue(any("Cannot review non-UTF-8" in item for item in result["errors"]))

    def test_github_archive_is_extracted_and_previewed(self) -> None:
        archive = io.BytesIO()
        for audience in preview.AUDIENCES:
            (self.root / f"{audience} Instructions" / "README.md").write_text("Instructions", encoding="utf-8")
        with zipfile.ZipFile(archive, "w") as stream:
            for path in self.root.rglob("*"):
                if path.is_file():
                    stream.writestr(f"owner-lab/{path.relative_to(self.root).as_posix()}", path.read_bytes())
        response = Mock(status=200)
        response.read.return_value = archive.getvalue()
        connection = Mock()
        connection.getresponse.return_value = response
        with patch.object(preview, "PublicHTTPSConnection", return_value=connection):
            files = preview.download_archive("https://github.com/owner/lab")
        connection.request.assert_called_once_with(
            "GET", "/repos/owner/lab/zipball", headers={"User-Agent": "FBC-Builder-Test-Preview"},
        )
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            for name, content in files.items():
                target = directory.joinpath(*name.split("/"))
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(content)
            self.assertTrue(preview.preview(directory)["eligible"])

    def test_public_connection_retries_another_resolved_address(self) -> None:
        addresses = [(2, 1, 6, "", ("1.1.1.1", 443)), (2, 1, 6, "", ("8.8.8.8", 443))]
        connection = preview.PublicHTTPSConnection("example.com", timeout=20)
        wrapped = Mock()
        connection._context = Mock()
        connection._context.wrap_socket.return_value = wrapped
        with patch.object(preview.socket, "getaddrinfo", return_value=addresses), \
                patch.object(preview.socket, "create_connection", side_effect=[OSError("unreachable"), Mock()]) as dial:
            connection.connect()
        self.assertEqual(2, dial.call_count)
        self.assertIs(connection.sock, wrapped)

    def test_public_download_rejects_private_addresses_and_unsafe_archives(self) -> None:
        with patch.object(preview.socket, "getaddrinfo", return_value=[
            (2, 1, 6, "", ("127.0.0.1", 443)),
        ]), self.assertRaisesRegex(ValueError, "public addresses"):
            preview.PublicHTTPSConnection("localhost").connect()
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w") as stream:
            stream.writestr("../outside.txt", "unsafe")
        response = Mock(status=200)
        response.read.return_value = archive.getvalue()
        connection = Mock()
        connection.getresponse.return_value = response
        with patch.object(preview, "PublicHTTPSConnection", return_value=connection):
            with self.assertRaisesRegex(ValueError, "unsafe"):
                preview.download_archive("https://example.com/archive.zip")
        with self.assertRaisesRegex(ValueError, "without credentials"):
            preview.download_archive("https://user:secret@github.com/owner/repo")


if __name__ == "__main__":
    unittest.main()
