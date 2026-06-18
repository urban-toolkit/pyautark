#!/usr/bin/env python3
"""CSV points + histogram — lat/lng points from CSV alongside a histogram of latitude."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import autark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

trees = ak.CSV(
    "trees",
    url=(DATA_DIR / "trees.csv").as_uri(),
    geometry=ak.latlng("latitude", "longitude", coordinate_format="EPSG:4326"),
)

spec = ak.Spec(
    metadata=ak.Metadata(title="CSV Points + Histogram"),
    workspace=ak.Workspace(coordinate_format="EPSG:4326"),
    data=[trees],
    views=[
        ak.Map(
            camera=ak.Camera(zoom=13),
            layers=[
                ak.Layer(trees, id="trees_layer", type="points").style(
                    color="#27ae60", size=5, opacity=0.8
                )
            ],
        ),
        ak.Histogram(source=trees, x="latitude", bins=25),
    ],
    layout=ak.Layout(type="vertical"),
)


if __name__ == "__main__":
    spec.window(height="760px")
