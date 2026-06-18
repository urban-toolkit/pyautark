#!/usr/bin/env python3
"""GeoTIFF raster — declare a GeoTIFF data source and render it as a raster layer.

The schema accepts this spec; runtime rendering of raster layers has not been
visually verified here — see PLAN.md Gap 1.
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import autark as ak


elevation = ak.GeoTIFF(
    "elevation",
    url="https://example.com/data/elevation.tif",
    band=1,
)

spec = ak.Spec(
    metadata=ak.Metadata(title="GeoTIFF Raster"),
    data=[elevation],
    views=[
        ak.Map(
            camera=ak.Camera(zoom=10),
            layers=[
                ak.Layer(elevation, id="elevation_layer", type="raster").style(opacity=0.85),
            ],
        )
    ],
)


if __name__ == "__main__":
    spec.window(height="760px")
