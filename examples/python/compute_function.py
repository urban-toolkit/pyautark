#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import autark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

with (DATA_DIR / "mnt_neighs.geojson").open(encoding="utf-8") as f:
    neighborhoods_data = json.load(f)

neighborhoods = ak.GeoJSON(
    "neighborhoods",
    values=neighborhoods_data,
    layer_type="polygons",
)

compactness = ak.Compute.gpgpu(
    neighborhoods,
    output="computed_neighborhoods",
    layer_type="polygons",
    variable_mapping={
        "x": "properties.shape_area",
        "y": "properties.shape_leng",
    },
    result_field="result",
    wgsl_body="return (4.0 * 3.1415927 * x) / (y * y);",
)

spec = ak.Spec(
    metadata=ak.Metadata(title="Compute Function - Neighborhood Compactness"),
    data=[neighborhoods],
    transforms=[compactness],
    views=[
        ak.Map(
            layers=[
                ak.Layer(
                    "computed_neighborhoods",
                    id="neighborhoods_layer",
                    type="polygons",
                    encoding=ak.Encoding(
                        color=ak.field(
                            "properties.compute.result",
                            ak.Scale(type="quantile", scheme="spectral"),
                        )
                    ),
                )
            ]
        )
    ],
)


if __name__ == "__main__":
    spec.window(height="760px")
