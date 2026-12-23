#!/usr/bin/env python3
"""Histogram of a category + map — count neighborhoods by land use; brush bars to highlight them (Autark Gallery: histogram-brush-landuse)."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

neighborhoods = ak.GeoJSON(
    "neighborhoods",
    url=(DATA_DIR / "mnt_neighs_proj_landuse.geojson").as_uri(),
    coordinate_format="EPSG:3395",
)
brush = ak.interval("brush")

spec = ak.Spec(
    metadata=ak.Metadata(title="Histogram Brush — Land Use"),
    data=[neighborhoods],
    views=[
        ak.Map(layers=[ak.Layer(neighborhoods, id="neighborhoods").style(color="#9ecae9")]),
        ak.Histogram(neighborhoods, x="landuse", selection=brush, width=760),
    ],
    links=[ak.Link(brush, target="neighborhoods")],
    layout=ak.Layout(type="vertical"),
)

if __name__ == "__main__":
    spec.window(height="760px")
