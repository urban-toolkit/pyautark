#!/usr/bin/env python3
"""Scatter plot + map — click a neighborhood on the map or a dot in the plot and the other highlights it
(Autark Gallery: scatterplot-click). The file is in World Mercator meters, so its CRS is declared.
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
picked = ak.point("picked")

spec = ak.Spec(
    metadata=ak.Metadata(title="Scatter Plot Click"),
    data=[neighborhoods],
    views=[
        ak.Map(layers=[ak.Layer(neighborhoods, id="neighborhoods").style(color="#9ecae9")]),
        ak.Scatterplot(neighborhoods, x="shape_area", y="shape_leng", selection=picked, width=760),
    ],
    links=[ak.Link(picked, target="neighborhoods")],
    layout=ak.Layout(type="vertical"),
)

if __name__ == "__main__":
    spec.window(height="760px")
