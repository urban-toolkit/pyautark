"""Checks a built wheel: the browser files and the licenses it must carry, and a size PyPI accepts.

Usage: python scripts/check_wheel.py python/dist/pyautark-<version>-py3-none-any.whl
"""

from __future__ import annotations

import sys
import zipfile
from pathlib import Path

# The widget bundle, the UrbanSpec schema, and DuckDB's two builds with their workers.
REQUIRED = [
    "pyautark/static/autark-widget.js",
    "pyautark/static/urbanspec.json",
    "pyautark/static/duckdb-eh.wasm",
    "pyautark/static/duckdb-browser-eh.worker.js",
    "pyautark/static/duckdb-mvp.wasm",
    "pyautark/static/duckdb-browser-mvp.worker.js",
    # The licenses of what the bundle is built from, and the marker that tells type checkers to read the package.
    "pyautark/static/THIRD_PARTY_LICENSES.txt",
    "pyautark/py.typed",
]
# python/LICENSE is a copy of this file, because a package can only ship files from its own folder.
LICENSE = Path(__file__).resolve().parents[1] / "LICENSE"
# PyPI refuses a file over 100 MB.
MAX_BYTES = 100 * 1024 * 1024


def main(path: str) -> int:
    wheel = Path(path)
    with zipfile.ZipFile(wheel) as archive:
        sizes = {info.filename: info.file_size for info in archive.infolist()}
        shippedLicenses = [archive.read(name) for name in sizes if name.endswith(".dist-info/licenses/LICENSE")]
    problems = [f"missing {name}" for name in REQUIRED if name not in sizes]
    problems += [f"empty {name}" for name in REQUIRED if name != "pyautark/py.typed" and sizes.get(name) == 0]
    if shippedLicenses != [LICENSE.read_bytes()]:
        problems.append("the license is missing or differs from the repository's LICENSE")
    size = wheel.stat().st_size
    if size > MAX_BYTES:
        problems.append(f"{size / 1e6:.1f} MB is over PyPI's 100 MB limit")
    for problem in problems:
        print(f"{wheel.name}: {problem}", file=sys.stderr)
    if not problems:
        print(f"{wheel.name}: {size / 1e6:.1f} MB, license and {len(REQUIRED)} bundled files present")
    return 1 if problems else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        raise SystemExit(2)
    raise SystemExit(main(sys.argv[1]))
