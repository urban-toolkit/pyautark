#!/usr/bin/env python3
"""Neighborhoods only — the smallest map: one projected GeoJSON file, one layer (Autark Gallery: standalone-geojson-vis).

The file is in World Mercator meters, so its CRS is declared.
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

neighborhoods = ak.GeoJSON(
    "neighborhoods",
    url=(DATA_DIR / "mnt_neighs_proj.geojson").as_uri(),
    coordinate_format="EPSG:3395",
)

spec = ak.Spec(
    metadata=ak.Metadata(title="Neighborhoods"),
    data=[neighborhoods],
    views=[ak.Map(layers=[ak.Layer(neighborhoods)])],
)

if __name__ == "__main__":
    spec.window(height="760px")
