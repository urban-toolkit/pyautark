#!/usr/bin/env python3
"""Heat matrix + map — neighborhoods binned by area and land use; click a cell to highlight them (Autark Gallery: heatmatrix-click)."""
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
picked = ak.point("picked")

spec = ak.Spec(
    metadata=ak.Metadata(title="Heat Matrix Click"),
    data=[neighborhoods],
    views=[
        ak.Map(layers=[ak.Layer(neighborhoods, id="neighborhoods").style(color="#9ecae9")]),
        ak.Heatmatrix(
            neighborhoods,
            x="shape_area",
            y="landuse",
            bins_x=5,
            selection=picked,
            title="Neighborhoods by area and land use",
            width=760,
            margins={"left": 100, "right": 20, "top": 50, "bottom": 80},
        ),
    ],
    links=[ak.Link(picked, target="neighborhoods")],
    layout=ak.Layout(type="vertical"),
)

if __name__ == "__main__":
    spec.window(height="760px")
