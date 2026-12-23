#!/usr/bin/env python3
"""Neighborhoods and points of interest — a polygon layer and a point layer from two projected GeoJSON files
(Autark Gallery: standalone-points-geojson-vis). Both files are in World Mercator meters, so their CRS is declared.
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
points = ak.GeoJSON(
    "points",
    url=(DATA_DIR / "mnt_pois_proj.geojson").as_uri(),
    coordinate_format="EPSG:3395",
)

spec = ak.Spec(
    metadata=ak.Metadata(title="Neighborhoods and Points"),
    data=[neighborhoods, points],
    views=[
        ak.Map(
            layers=[
                ak.Layer(neighborhoods, id="neighborhoods").style(color="#dddddd"),
                ak.Layer(points, id="points").style(color="#e45756", size=200),
            ]
        )
    ],
)

if __name__ == "__main__":
    spec.window(height="760px")
