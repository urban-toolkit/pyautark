#!/usr/bin/env python3
"""Spatial join within a distance — noise complaints counted within 1 km of each road (Autark Gallery: spatial-join-near).

The roads color by the number of complaints near them.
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
    layers=["roads"],
    source="pbf",
    pbf_file_url=(DATA_DIR / "lower_mnt.osm.pbf").as_uri(),
)
noise = ak.CSV(
    "noise",
    url=(DATA_DIR / "noise.csv").as_uri(),
    geometry=ak.latlng("Latitude", "Longitude"),
)

spec = ak.Spec(
    metadata=ak.Metadata(title="Spatial Join Near — Noise Around Roads"),
    data=[osm, noise],
    transforms=[
        ak.SpatialJoin(root="mnt_roads", join=noise, near=ak.Near(1000), group_by=[ak.count("Unique Key")]),
    ],
    views=[
        ak.Map(
            layers=[
                ak.Layer("mnt_roads", id="roads")
                .encode(color=ak.field("sjoin.count.noise", ak.Scale(type="quantile", scheme="reds")))
                .style(width=18)
            ]
        )
    ],
)

if __name__ == "__main__":
    spec.window(height="760px")
