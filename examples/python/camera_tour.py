#!/usr/bin/env python3
"""Camera tour — the map looks at Battery Park from a given point and pitch, then turns and tilts on its own once drawn
(Autark Gallery: I03, navigate and animate the camera)."""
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

spec = ak.Spec(
    metadata=ak.Metadata(title="Camera Tour"),
    data=[osm],
    views=[
        ak.Map(
            show_ui=False,
            style="dark",
            camera=ak.Camera(
                center=(-74.0134, 40.7033),
                zoom=16.5,
                pitch=30,
                motion=[
                    ak.CameraStep("bearing", 120, seconds=6),
                    ak.CameraStep("pitch", 25, seconds=3, pan=300),
                    ak.CameraStep("zoom", 1, seconds=2),
                ],
            ),
            layers=[ak.Layer(osm.layer_source(layer), id=layer) for layer in osm.layers],
        )
    ],
)

if __name__ == "__main__":
    spec.window(height="760px")
