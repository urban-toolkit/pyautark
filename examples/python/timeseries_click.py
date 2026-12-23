#!/usr/bin/env python3
"""Time series — a short synthetic series per neighborhood, averaged per year in a line chart (Autark Gallery: timeseries-click).

Each feature gets a `series` property, a list of {timestamp, value} points; the chart reduces them across features.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

with (DATA_DIR / "mnt_neighs_proj.geojson").open(encoding="utf-8") as f:
    data = json.load(f)

for index, feature in enumerate(data["features"]):
    base = 10 + index % 7
    feature["properties"]["series"] = [
        {"timestamp": year, "value": base + step * (1 + index % 3)}
        for step, year in enumerate(["2021", "2022", "2023", "2024"])
    ]

neighborhoods = ak.GeoJSON("neighborhoods", values=data, coordinate_format="EPSG:3395")
brush = ak.interval("years")

spec = ak.Spec(
    metadata=ak.Metadata(title="Time Series"),
    data=[neighborhoods],
    views=[
        ak.Map(layers=[ak.Layer(neighborhoods, id="neighborhoods").style(color="#9ecae9")]),
        ak.Timeseries(
            neighborhoods,
            "series",
            timestamp="timestamp",
            value="value",
            reducer="avg",
            selection=brush,
            title="Average synthetic series",
            width=760,
            margins={"left": 60, "right": 20, "top": 50, "bottom": 140},
        ),
    ],
    links=[ak.Link(brush, target="neighborhoods")],
    layout=ak.Layout(type="vertical"),
)

if __name__ == "__main__":
    spec.window(height="760px")
