#!/usr/bin/env python3
"""Parallel coordinates + map — brush an axis to highlight the neighborhoods in that range (Autark Gallery: parallel-coordinates)."""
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
brush = ak.interval("brush")

spec = ak.Spec(
    metadata=ak.Metadata(title="Parallel Coordinates"),
    data=[neighborhoods],
    views=[
        ak.Map(layers=[ak.Layer(neighborhoods, id="neighborhoods")]),
        ak.ParallelCoordinates(
            neighborhoods,
            ["shape_area", "shape_leng", "cdta2020"],
            hover=True,
            selection=brush,
            title="Neighborhood characteristics",
            width=760,
        ),
    ],
    links=[ak.Link(brush, target="neighborhoods")],
    layout=ak.Layout(type="vertical"),
)

if __name__ == "__main__":
    spec.window(height="760px")
