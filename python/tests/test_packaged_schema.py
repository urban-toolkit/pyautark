"""The schema and the licenses ship inside the package, and come from the grammar the widget is built with."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

import pyautark
from pyautark.spec import _default_schema_path

REPO = Path(__file__).resolve().parents[2]


class PackagedSchemaTests(unittest.TestCase):
    def test_the_schema_is_a_package_file(self) -> None:
        path = _default_schema_path()
        self.assertTrue(path.is_file(), path)
        self.assertEqual(path.parent.parent, Path(pyautark.__file__).resolve().parent)
        self.assertIn("UrbanSpec", json.loads(path.read_text(encoding="utf-8"))["definitions"])

    def test_the_schema_matches_the_installed_grammar(self) -> None:
        runtime = json.loads((REPO / "autk-runtime" / "package.json").read_text(encoding="utf-8"))
        pinned = runtime["dependencies"]["@urban-toolkit/autk-grammar"]
        self.assertRegex(pinned, r"^\d+\.\d+\.\d+$", "pin autk-grammar to one version, so the schema and engine match")
        installed = REPO / "node_modules" / "@urban-toolkit" / "autk-grammar"
        if not installed.is_dir():
            self.skipTest("npm dependencies not installed")
        self.assertEqual(json.loads((installed / "package.json").read_text(encoding="utf-8"))["version"], pinned)
        self.assertEqual((installed / "build" / "autk-grammar-schema.json").read_bytes(), _default_schema_path().read_bytes(),
                         "run npm ci, then rebuild the widget (cd autk-runtime && npm run build)")


class PackagedLicenseTests(unittest.TestCase):
    def test_the_package_license_is_the_repository_license(self) -> None:
        self.assertEqual((REPO / "python" / "LICENSE").read_bytes(), (REPO / "LICENSE").read_bytes())

    def test_the_bundle_licenses_are_those_of_the_pinned_grammar(self) -> None:
        runtime = json.loads((REPO / "autk-runtime" / "package.json").read_text(encoding="utf-8"))
        pinned = runtime["dependencies"]["@urban-toolkit/autk-grammar"]
        notices = _default_schema_path().with_name("THIRD_PARTY_LICENSES.txt").read_text(encoding="utf-8")
        self.assertIn(f"@urban-toolkit/autk-grammar {pinned} ", notices, "rebuild the widget: make build")

    def test_the_package_reports_its_version(self) -> None:
        self.assertRegex(pyautark.__version__, r"^\d")


if __name__ == "__main__":
    unittest.main()
