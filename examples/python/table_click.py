#!/usr/bin/env python3
"""Table + map — click a row or a neighborhood and the other highlights it (Autark Gallery: table-click)."""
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
    metadata=ak.Metadata(title="Table Click"),
    data=[neighborhoods],
    views=[
        ak.Map(layers=[ak.Layer(neighborhoods, id="neighborhoods")]),
        ak.Table(
            neighborhoods,
            columns=["ntaname", "shape_area", "shape_leng"],
            axis_labels=["Neighborhood", "Area", "Perimeter"],
            column_formats={"shape_area": ",.0f", "shape_leng": ",.0f"},
            hover=True,
            selection=picked,
        ),
    ],
    links=[ak.Link(picked, target="neighborhoods")],
    layout=ak.Layout(type="vertical"),
)

if __name__ == "__main__":
    spec.window(height="760px")
