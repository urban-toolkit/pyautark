#!/usr/bin/env python3
"""Several spatial joins — noise and parking complaints counted per neighborhood, drawn side by side (Autark Gallery: spatial-join-multi).

Each join adds `sjoin.count.<table>` to the neighborhoods, so the two maps color the same layer by different counts.
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

neighborhoods = ak.GeoJSON("neighborhoods", url=(DATA_DIR / "mnt_neighs.geojson").as_uri())
noise = ak.CSV("noise", url=(DATA_DIR / "noise.csv").as_uri(), geometry=ak.latlng("Latitude", "Longitude"))
parking = ak.CSV("parking", url=(DATA_DIR / "parking.csv").as_uri(), geometry=ak.latlng("Latitude", "Longitude"))


def counts(column: str) -> ak.Layer:
    return ak.Layer(neighborhoods, id=column).encode(
        color=ak.field(f"sjoin.count.{column}", ak.Scale(type="quantile", scheme="reds"))
    )


spec = ak.Spec(
    metadata=ak.Metadata(title="Spatial Joins — Noise and Parking"),
    data=[neighborhoods, noise, parking],
    transforms=[
        ak.SpatialJoin(root=neighborhoods, join=noise, group_by=[ak.count("Unique Key")]),
        ak.SpatialJoin(root=neighborhoods, join=parking, group_by=[ak.count("Unique Key")]),
    ],
    views=[
        ak.Map(name="noise", layers=[counts("noise")]),
        ak.Map(name="parking", layers=[counts("parking")]),
    ],
    layout=ak.Layout(type="horizontal"),
)

if __name__ == "__main__":
    spec.window(height="760px")
