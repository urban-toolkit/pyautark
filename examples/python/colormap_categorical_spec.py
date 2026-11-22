#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


BASE_DIR = Path(__file__).resolve().parents[1]

with (BASE_DIR / "specs" / "colormap_categorical_spec.json").open(encoding="utf-8") as f:
    spec = json.load(f)

with (BASE_DIR / "data" / "mnt_roads.geojson").open(encoding="utf-8") as f:
    roads_data = json.load(f)

for feature in roads_data["features"]:
    highway = feature.setdefault("properties", {}).get("highway")
    feature["properties"]["compute"] = {
        "highwayGroup": highway if highway in ("primary", "secondary") else "other"
    }

spec["data"][0].pop("geojsonFileUrl", None)
spec["data"][0]["geojsonObject"] = roads_data


if __name__ == "__main__":
    ak.open_window(spec, height="760px")
