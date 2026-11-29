"""Every Python example builds, serializes to an UrbanSpec, and raises no warning."""

from __future__ import annotations

import importlib.util
import json
import unittest
import warnings
from pathlib import Path

import pyautark as ak

EXAMPLES = Path(__file__).resolve().parents[2] / "examples" / "python"
# These build their spec by filling in a JSON file, or need packages the tests do not require.
SKIP = {"geopandas_workflow", "osmnx_autark_workflow"}


def _modules() -> list[Path]:
    return sorted(p for p in EXAMPLES.glob("*.py") if p.stem != "__init__" and not p.stem.endswith("_spec") and p.stem not in SKIP)


class ExampleTests(unittest.TestCase):
    def test_there_are_examples(self) -> None:
        self.assertGreater(len(_modules()), 10)

    def test_each_example_builds_a_clean_urbanspec(self) -> None:
        for path in _modules():
            with self.subTest(example=path.stem):
                module_spec = importlib.util.spec_from_file_location(f"example_{path.stem}", path)
                module = importlib.util.module_from_spec(module_spec)
                with warnings.catch_warnings(record=True) as caught:
                    warnings.simplefilter("always")
                    module_spec.loader.exec_module(module)
                    built = module.spec
                    self.assertIsInstance(built, ak.AutarkSpec)
                    out = built.to_dict()
                self.assertEqual([str(w.message) for w in caught], [])
                self.assertTrue({"map", "plot"} & set(out), "an example shows at least one view")
                json.dumps(out)


if __name__ == "__main__":
    unittest.main()
