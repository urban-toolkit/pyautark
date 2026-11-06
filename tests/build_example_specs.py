"""Builds the UrbanSpec of every Python example into tests/.specs/, for the browser tests.

The examples read their data through file:// URLs, which the browser cannot fetch; here they point at the test server's
/examples/data/. Examples that need pandas, geopandas or osmnx are skipped.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

OUT = ROOT / "tests" / ".specs"
OUT.mkdir(exist_ok=True)
for old in OUT.glob("*.json"):
    old.unlink()

DATA = (ROOT / "examples" / "data").as_uri() + "/"

for path in sorted((ROOT / "examples" / "python").glob("*.py")):
    if path.stem == "__init__" or path.stem.endswith("_spec"):
        continue
    module = importlib.util.module_from_spec(importlib.util.spec_from_file_location(path.stem, path))
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            module.__spec__.loader.exec_module(module)
            built = module.spec.to_dict()
    except RuntimeError as error:  # a missing optional package
        print(f"skip {path.stem}: {error}")
        continue
    (OUT / f"{path.stem}.json").write_text(json.dumps(built).replace(DATA, "/examples/data/"), encoding="utf-8")
    print(f"built {path.stem}")
