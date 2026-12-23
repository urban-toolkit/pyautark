#!/usr/bin/env python3
"""Bar chart + map — one bar per neighborhood, linked to the map by click (Autark Gallery: barchart-click)."""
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
picked = ak.point("picked")

spec = ak.Spec(
    metadata=ak.Metadata(title="Bar Chart Click"),
    data=[neighborhoods],
    views=[
        ak.Map(layers=[ak.Layer(neighborhoods, id="neighborhoods")]),
        ak.Barchart(
            neighborhoods,
            x="ntaname",
            y="shape_area",
            hover=True,
            selection=picked,
            title="Area of each neighborhood",
            width=760,
            margins={"left": 60, "right": 20, "top": 50, "bottom": 200},
        ),
    ],
    links=[ak.Link(picked, target="neighborhoods")],
    layout=ak.Layout(type="vertical"),
)

if __name__ == "__main__":
    spec.window(height="760px")
