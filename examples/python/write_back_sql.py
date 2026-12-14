#!/usr/bin/env python3
"""Write back, then SQL — a GPU pass scores each neighborhood's compactness into a new table and keeps it in autk-db
(`write_back=True`), so an SQL source that runs after the passes (`after="compute"`) can pick the most compact ones
(guide: autk-compute/patterns, compute → write back → SQL)."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

neighborhoods = ak.GeoJSON("neighborhoods", url=(DATA_DIR / "mnt_neighs.geojson").as_uri(), layer_type="polygons")

scored = ak.Compute.gpgpu(
    neighborhoods,
    output="scored",
    layer_type="polygons",
    variable_mapping={"x": "properties.shape_area", "y": "properties.shape_leng"},
    result_field="compactness",
    wgsl_body="return (4.0 * 3.1415927 * x) / (y * y);",
    write_back=True,
)
compact = ak.Sql(
    "compact",
    "SELECT properties, geometry FROM scored "
    "WHERE CAST(json_extract(properties, '$.compute.compactness') AS DOUBLE) > 0.5",
    layer_type="polygons",
    after="compute",
)

spec = ak.Spec(
    metadata=ak.Metadata(title="Write Back, then SQL"),
    data=[neighborhoods],
    transforms=[scored, compact],
    views=[
        ak.Map(
            layers=[
                ak.Layer("scored", id="scored").encode(
                    color=ak.field("compute.compactness", ak.Scale(scheme="Blues", percentiles=(5, 95)))
                ).style(opacity=0.6),
                ak.Layer("compact", id="compact").style(color="#e45756"),
            ]
        )
    ],
)

if __name__ == "__main__":
    spec.window(height="760px")
