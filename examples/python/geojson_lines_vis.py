#!/usr/bin/env python3
"""Lines — Manhattan roads as a polylines layer (Autark Gallery: geojson-lines-vis)."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

roads = ak.GeoJSON("roads", url=(DATA_DIR / "mnt_roads.geojson").as_uri())

spec = ak.Spec(
    metadata=ak.Metadata(title="GeoJSON Lines — Manhattan Roads"),
    data=[roads],
    views=[ak.Map(layers=[ak.Layer(roads, id="roads").style(color="#5c6bc0", width=12, opacity=0.85)])],
)

if __name__ == "__main__":
    spec.window(height="760px")
