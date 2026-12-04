"""Executes the example notebooks end to end (kernel side only).

Verifies every cell runs without raising: spec construction, serialization,
HTML generation, and widget instantiation. Browser-side rendering is covered
separately by the Playwright suite.
"""

from __future__ import annotations

import unittest
from pathlib import Path

EXAMPLES_DIR = Path(__file__).resolve().parents[2] / "examples" / "jupyter"


class NotebookExecutionTests(unittest.TestCase):
    def _execute(self, notebook_name: str) -> None:
        try:
            import nbformat
            from nbclient import NotebookClient
        except ModuleNotFoundError:
            self.skipTest("nbformat/nbclient not installed")
        try:
            import ipykernel  # noqa: F401
        except ModuleNotFoundError:
            self.skipTest("ipykernel not installed (no python3 kernel to run the notebook)")
        try:
            import anywidget  # noqa: F401
        except ModuleNotFoundError:
            self.skipTest("anywidget not installed (widget cells would fail)")

        path = EXAMPLES_DIR / notebook_name
        nb = nbformat.read(str(path), as_version=4)
        client = NotebookClient(
            nb,
            timeout=120,
            kernel_name="python3",
            resources={"metadata": {"path": str(EXAMPLES_DIR)}},
        )
        client.execute()

    def test_every_example_notebook_executes(self) -> None:
        notebooks = sorted(path.name for path in EXAMPLES_DIR.glob("*.ipynb"))
        self.assertTrue(notebooks, f"no notebooks in {EXAMPLES_DIR}")
        for name in notebooks:
            with self.subTest(notebook=name):
                self._execute(name)


if __name__ == "__main__":
    unittest.main()
