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

neighborhoods_layer = ak.Layer(
    neighborhoods,
    id="neighborhoods_layer",
    type="polygons",
    encoding=ak.Encoding(
        color=ak.field(
            "properties.shape_area",
            ak.Scale(type="quantile", scheme="spectral"),
        )
    ),
)

spec = ak.Spec(data=[neighborhoods], views=[ak.Map(layers=[neighborhoods_layer])])


if __name__ == "__main__":
    spec.window(height="760px")
