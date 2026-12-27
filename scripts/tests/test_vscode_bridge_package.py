"""Verify the shipped bridge package matches its source and version."""

import json
import unittest
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BRIDGE = ROOT / "tools" / "vscode-chat-bridge"


class BridgePackageTests(unittest.TestCase):
    def test_current_vsix_contains_matching_bridge_source_and_metadata(self) -> None:
        package = json.loads((BRIDGE / "package.json").read_text(encoding="utf-8"))
        with zipfile.ZipFile(BRIDGE / f"scenario-chat-{package['version']}.vsix") as archive:
            self.assertIsNone(archive.testzip())
            for name, packaged_name in (
                ("extension.js", "extension/extension.js"),
                ("package.json", "extension/package.json"),
                ("README.md", "extension/readme.md"),
            ):
                with self.subTest(name=name):
                    self.assertEqual((BRIDGE / name).read_bytes(), archive.read(packaged_name))
            manifest = ET.fromstring(archive.read("extension.vsixmanifest"))
            identity = manifest.find(
                "./{http://schemas.microsoft.com/developer/vsx-schema/2011}Metadata/"
                "{http://schemas.microsoft.com/developer/vsx-schema/2011}Identity"
            )
            self.assertIsNotNone(identity)
            self.assertEqual(package["version"], identity.get("Version"))
            self.assertEqual(package["publisher"], identity.get("Publisher"))
            self.assertEqual(package["name"], identity.get("Id"))
