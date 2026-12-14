#!/usr/bin/env python3
"""Workspace CRS — the default workspace stores its tables in longitude and latitude (EPSG:4326) on a 1e-7 degree grid,
instead of autk-db's World Mercator meters, and the map hides its floating controls (guide: autk-db/workspaces)."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

neighborhoods = ak.GeoJSON("neighborhoods", url=(DATA_DIR / "mnt_neighs.geojson").as_uri())

spec = ak.Spec(
    metadata=ak.Metadata(title="Workspace CRS"),
    workspaces=[ak.Workspace(coordinate_format="EPSG:4326", precision_grid=1e-7)],
    data=[neighborhoods],
    views=[
        ak.Map(
            show_ui=False,
            # autk-map fits its first view in meters; in degrees that fit leaves the map empty, so the view is given.
            # zoom 26 puts the eye 10000 / 2^16, about 0.15 degrees, above Manhattan.
            camera=ak.Camera(zoom=26),
            layers=[ak.Layer(neighborhoods, id="neighborhoods").style(color="#9ecae9", strokeColor="#08519c")],
        )
    ],
)

if __name__ == "__main__":
    spec.window(height="760px")
