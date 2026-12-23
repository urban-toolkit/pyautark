"""Local OpenStreetMap queries in Monaco (Gallery D06).

Data © OpenStreetMap contributors, ODbL. https://www.openstreetmap.org/copyright
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


def monaco_spec(mode: str = "tags") -> ak.Spec:
    if mode not in ("bbox", "place", "tags"):
        raise ValueError("Choose bbox, place or tags")
    layers = ["surface", "parks", "water", "roads"]
    tags = None
    if mode == "tags":
        tags = [ak.TagSet("cafes", "points", ["amenity=cafe"])]
    else:
        layers.append("buildings")
    path = Path(__file__).resolve().parents[1] / "data" / "monaco.osm.pbf"
    osm = ak.OSM("table_osm", source="pbf", pbf_file_url=path.as_uri(), layers=layers, tag_sets=tags,
                 area=None if mode == "bbox" else "Monaco",
                 bbox=(7.405, 43.720, 7.445, 43.7525) if mode == "bbox" else None)
    views = [ak.Layer(osm.layer_source(name), buildings_zero_height=True if name == "buildings" else None)
             for name in layers]
    if tags:
        views.append(ak.Layer(osm.tag_set_source("cafes")).style(size=20))
    return ak.Spec(data=[osm], views=[ak.Map(views, camera=ak.Camera(center=(7.424, 43.738), zoom=14))])


spec = monaco_spec()

if __name__ == "__main__":
    spec.window(height="760px")
