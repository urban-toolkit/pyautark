#!/usr/bin/env python3
"""Brush the points or click an area bin to highlight the same neighborhoods in all three views."""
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
brush = ak.interval("areas")
click = ak.point("bins")
scatter = ak.Scatterplot(neighborhoods, x="shape_area", y="shape_leng", selection=brush, hover=True,
                         title="Area and perimeter", axis_labels=["Area", "Perimeter"], width="auto", height=280)
histogram = ak.Histogram(neighborhoods, x="shape_area", bins=10, selection=click, hover=True,
                         title="Neighborhoods by area", axis_labels=["Area", "Neighborhoods"], width="auto", height=220)

spec = ak.Spec(
    data=[neighborhoods],
    views=[ak.Map([ak.Layer(neighborhoods)]), scatter, histogram],
    links=[
        ak.Link(brush, neighborhoods.name), ak.Link(click, neighborhoods.name),
        ak.Link(brush, histogram), ak.Link(click, scatter),
    ],
)

if __name__ == "__main__":
    spec.window(height="940px")
