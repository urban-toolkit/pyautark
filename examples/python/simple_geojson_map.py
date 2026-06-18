#!/usr/bin/env python3
"""Simple GeoJSON map — Style B (CLI-driven).

Demonstrates `ak.cli(spec)`, which dispatches `--output` / `--html` /
`--validate` / `--json` / default `spec.window()`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import autark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

with (DATA_DIR / "neighborhoods.geojson").open(encoding="utf-8") as f:
    neighborhoods_data = json.load(f)

neighborhoods = ak.GeoJSON(
    "neighborhoods",
    values=neighborhoods_data,
    layer_type="polygons",
    coordinate_format="EPSG:4326",
)

spec = ak.Spec(
    metadata=ak.Metadata(
        title="Simple GeoJSON Map",
        description="Neighborhood polygons with custom styling.",
    ),
    workspace=ak.Workspace(coordinate_format="EPSG:4326"),
    data=[neighborhoods],
    views=[
        ak.Map(
            camera=ak.Camera(zoom=13),
            layers=[
                ak.Layer(neighborhoods, id="neighborhoods_layer", type="polygons").style(
                    color="#3498db",
                    opacity=0.7,
                    strokeColor="#2c3e50",
                    strokeWidth=2,
                )
            ],
        )
    ],
)


if __name__ == "__main__":
    ak.cli(spec, description=__doc__)
