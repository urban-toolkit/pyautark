#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import autark as ak


osm = ak.OSM(
    "osm",
    geocode_area="New York",
    area="Financial District",
    layers=["surface", "parks", "water", "roads", "buildings"],
)

spec = ak.Spec(
    data=[osm],
    views=[
        ak.Map(
            layers=[
                ak.Layer("osm_surface", id="surface_layer", type="surface"),
                ak.Layer("osm_water", id="parks_layer", type="water"),
                ak.Layer("osm_parks", id="water_layer", type="parks"),
                ak.Layer("osm_roads", id="roads_layer", type="roads"),
            ]
        )
    ],
)


if __name__ == "__main__":
    spec.window(height="760px")
