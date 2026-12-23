"""Double-click a Lower Manhattan building to summarize heights, score windows or analyze visibility.

Data © OpenStreetMap contributors, ODbL. https://www.openstreetmap.org/copyright
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Literal

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


def building_spec(mode: Literal["summary", "view_score", "visibility"] = "view_score") -> ak.Spec:
    path = Path(__file__).resolve().parents[1] / "data" / "lower_mnt.osm.pbf"
    osm = ak.OSM("table_osm", bbox=[-74.019, 40.700, -74.003, 40.714],
                 layers=["surface", "parks", "water", "roads", "buildings"],
                 source="pbf", pbf_file_url=path.as_uri())
    layers = [ak.Layer(osm.layer_source(key)) for key in ("surface", "parks", "water", "roads")]
    buildings = osm.layer_source("buildings")
    selected = ak.Layer(buildings, pick=True)
    layers.append(selected if mode == "summary" else selected.style(opacity=0.94 if mode == "view_score" else 0.92))
    analysis = ak.BuildingAnalysis(mode, buildings, osm.layer_source("parks"), osm.layer_source("water")) \
        if mode == "view_score" else ak.BuildingAnalysis(mode, buildings)
    camera = ak.Camera(fit_bounds=True) if mode == "summary" else None
    return ak.Spec(data=[osm], views=[ak.Map(layers, camera=camera, building_analysis=analysis)])


spec = building_spec()

if __name__ == "__main__":
    spec.window(height="760px")
