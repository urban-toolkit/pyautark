#!/usr/bin/env python3
"""Events over time — noise complaints within 200 m of each road, as a line chart of events per day (Autark Gallery: temporal-events-click).

The join collects the complaint dates of each road; the line chart buckets them by day.
"""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

def temporal_spec(roads: bool = True) -> ak.Spec:
    name = "roads" if roads else "neighborhoods"
    path = DATA_DIR / ("mnt_roads.geojson" if roads else "mnt_neighs.geojson")
    areas = ak.GeoJSON(name, url=path.as_uri(), coordinate_format="EPSG:4326")
    noise = ak.CSV("noise", url=(DATA_DIR / "noise_manhattan_clean.csv").as_uri(),
                   geometry=ak.latlng("latitude", "longitude", coordinate_format="EPSG:4326"))
    brush = ak.interval("days")
    layer = ak.Layer(areas, layer_type="roads" if roads else None, width_scale=2.5 if roads else None)
    return ak.Spec(
        metadata=ak.Metadata(title="Temporal Events"),
        data=[noise, areas],
        transforms=[ak.SpatialJoin(root=areas, join=noise, near=ak.Near(200) if roads else None,
                                   group_by=[ak.count("key"), ak.collect("date")])],
        views=[
            ak.Map([layer.encode(color=ak.field("sjoin.count.noise"))],
                   camera=ak.Camera(center=(-73.998, 40.724), zoom=13.6)),
            ak.EventSeries(
                areas, "sjoin.collect.noise", timestamp="date", resolution="day", reducer="count",
                selection=brush, hover=True, width="auto",
                title="Noise reports near roads" if roads else "Noise reports by neighborhood",
                axis_labels=["Date", "Road–report matches" if roads else "Neighborhood–report matches"],
            ),
        ],
        links=[ak.Link(brush, target=name)],
        layout=ak.Layout(type="vertical"),
    )


spec = temporal_spec()

if __name__ == "__main__":
    spec.window(height="760px")
