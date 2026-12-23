#!/usr/bin/env python3
"""Layer opacity — Adjust buildings, neighborhood fill and borders (Autark Gallery: layer-opacity).

The OSM extract comes first because the first source sets the extent of the workspace; the neighborhoods are cut to it.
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
    layers=["surface", "parks", "water", "roads", "buildings"],
    source="pbf",
    pbf_file_url=(DATA_DIR / "lower_mnt.osm.pbf").as_uri(),
)
neighborhoods = ak.GeoJSON("neighborhoods", url=(DATA_DIR / "mnt_neighs.geojson").as_uri())

spec = ak.Spec(
    metadata=ak.Metadata(title="Layer Opacity"),
    data=[osm, neighborhoods],
    views=[
        ak.Map(
            camera=ak.Camera(pitch=40),
            params=[
                ak.MapParam("Style", "style", "google"),
                ak.MapParam("Buildings", "opacity", 0.75, layer="buildings"),
                ak.MapParam("Neighborhoods", "opacity", 0.30, layer="neighborhoods"),
                ak.MapParam("Show borders", "showBorders", True, layer="neighborhoods"),
            ],
            layers=[
                *(ak.Layer(osm.layer_source(layer), id=layer) for layer in osm.layers),
                ak.Layer(neighborhoods, id="neighborhoods").style(color="#e45756", stroke="#193675"),
            ],
        )
    ],
)

if __name__ == "__main__":
    spec.window(height="760px")
