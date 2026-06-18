#!/usr/bin/env python3
"""Spatial join — count trees per neighborhood, then link a histogram brush back to the map."""
from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import autark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

with (DATA_DIR / "neighborhoods.geojson").open(encoding="utf-8") as f:
    neighborhoods_data = json.load(f)

neighborhoods = ak.GeoJSON(
    "neighborhoods",
    values=neighborhoods_data,
    layer_type="polygons",
    coordinate_format="EPSG:4326",
)
trees = ak.CSV(
    "trees",
    url=(DATA_DIR / "trees.csv").as_uri(),
    geometry=ak.latlng("latitude", "longitude", coordinate_format="EPSG:4326"),
)
brush = ak.interval("tree_count_brush")

spec = ak.Spec(
    metadata=ak.Metadata(title="Spatial Join — Trees per Neighborhood"),
    workspace=ak.Workspace(coordinate_format="EPSG:4326"),
    data=[neighborhoods, trees],
    transforms=[
        ak.SpatialJoin(
            root=neighborhoods,
            join=trees,
            group_by=[ak.count(), ak.collect("species", as_="tree_species")],
        )
    ],
    views=[
        ak.Map(
            camera=ak.Camera(zoom=12),
            layers=[
                ak.Layer("neighborhoods", id="neighborhoods_layer", type="polygons")
                .encode(
                    color=ak.field(
                        "properties.sjoin.count.trees",
                        scale=ak.Scale(type="quantile", scheme="greens", domain_strategy="minMax"),
                    )
                )
                .style(opacity=0.8, strokeColor="#333333", strokeWidth=1),
                ak.Layer(trees, id="trees_layer", type="points").style(
                    color="#228B22", size=3, opacity=0.6
                ),
            ],
        ),
        ak.Histogram(
            source=neighborhoods,
            x="sjoin.count.trees",
            bins=20,
            selection=brush,
        ),
    ],
    links=[ak.Link(brush, target="neighborhoods_layer", action="highlight")],
    layout=ak.Layout(type="vertical"),
)


if __name__ == "__main__":
    spec.window(height="760px")
