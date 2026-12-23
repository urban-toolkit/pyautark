#!/usr/bin/env python3
"""Spatial join within a distance on buildings — noise complaints within 1 km of each building (Autark Gallery: spatial-join-buildings).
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
    layers=["surface", "roads", "buildings"],
    source="pbf",
    pbf_file_url=(DATA_DIR / "lower_mnt.osm.pbf").as_uri(),
)
noise = ak.CSV("noise", url=(DATA_DIR / "noise.csv").as_uri(), geometry=ak.latlng("Latitude", "Longitude"))

spec = ak.Spec(
    metadata=ak.Metadata(title="Spatial Join Near — Noise Around Buildings"),
    data=[osm, noise],
    transforms=[
        ak.SpatialJoin(root="mnt_buildings", join=noise, near=ak.Near(1000), group_by=[ak.count("Unique Key")]),
    ],
    views=[
        ak.Map(
            camera=ak.Camera(zoom=15, pitch=45),
            layers=[
                ak.Layer("mnt_surface", id="surface"),
                ak.Layer("mnt_roads", id="roads").style(color="#999999"),
                ak.Layer("mnt_buildings", id="buildings").encode(
                    color=ak.field("sjoin.count.noise", ak.Scale(type="quantile", scheme="inferno"))
                ),
            ],
        )
    ],
)

if __name__ == "__main__":
    spec.window(height="760px")
