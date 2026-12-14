#!/usr/bin/env python3
"""Picked and hidden from the start — two neighborhoods are picked when the map is drawn and one is hidden; the scatter
plot starts with the same two selected, in the same highlight color, and titles and formats its axes
(tutorial: autk-map 6.1, picking, highlight and skip; guide: autk-plot/interactivity, programmatic selection).

The two are not linked: autk-grammar refuses a layer's `picked` and a linked plot's `selected` together, since both
would say what the two show first. Link them and set one of the two.
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

neighborhoods = ak.GeoJSON(
    "neighborhoods", url=(DATA_DIR / "mnt_neighs_proj.geojson").as_uri(), coordinate_format="EPSG:3395"
)
picked = ak.point("picked")

spec = ak.Spec(
    metadata=ak.Metadata(title="Picked and Hidden"),
    data=[neighborhoods],
    views=[
        ak.Map(
            highlight_color="#ff7f0e",
            layers=[
                ak.Layer(neighborhoods, id="neighborhoods", picked=[0, 3], skipped=[5], legend=True).encode(
                    color=ak.field("shape_area", ak.Scale(scheme="Greens", percentiles=(2, 98)))
                )
            ],
        ),
        ak.Scatterplot(
            neighborhoods,
            x="shape_area",
            y="shape_leng",
            selection=picked,
            selected=[0, 3],
            mark_color="#9ecae9",
            axis_labels=["Area (m²)", "Perimeter (m)"],
            tick_formats=["~s", "~s"],
            highlight_color="#ff7f0e",
            width=760,
        ),
    ],
    layout=ak.Layout(type="vertical"),
)

if __name__ == "__main__":
    spec.window(height="900px")
