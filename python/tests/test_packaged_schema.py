"""The schema spec.validate() reads ships inside the package and comes from the grammar the widget is built with."""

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
                         "install the matching grammar first (README.md, Testing an unreleased grammar), then rebuild the widget")


if __name__ == "__main__":
    unittest.main()
