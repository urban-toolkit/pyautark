#!/usr/bin/env python3
"""GPGPU on OpenStreetMap roads — the number of lanes, with a minimum of one, computed per road and drawn as the color
(Autark Gallery: compute-osm-function). The WGSL function runs once per road on the GPU.
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

osm = ak.OSM(
    "mnt",
    bbox=(-74.02, 40.700, -73.995, 40.72),
    layers=["surface", "parks", "water", "roads"],
    source="pbf",
    pbf_file_url=(DATA_DIR / "lower_mnt.osm.pbf").as_uri(),
)

lanes = ak.Compute.gpgpu(
    "mnt_roads",
    variable_mapping={"x": "lanes"},
    wgsl_body=["if (x <= 0) {", "    return 1;", "}", "return x;"],
    result_field="result",
)

spec = ak.Spec(
    metadata=ak.Metadata(title="Compute on OSM Roads"),
    data=[osm],
    transforms=[lanes],
    views=[
        ak.Map(
            layers=[
                ak.Layer("mnt_surface", id="surface"),
                ak.Layer("mnt_water", id="water"),
                ak.Layer("mnt_parks", id="parks"),
                ak.Layer("mnt_roads", id="roads").encode(
                    color=ak.field("compute.result", ak.Scale(scheme="viridis"))
                ),
            ]
        )
    ],
)

if __name__ == "__main__":
    spec.window(height="760px")
