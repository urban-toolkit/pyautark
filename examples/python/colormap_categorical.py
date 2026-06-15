#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import autark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"


with (DATA_DIR / "mnt_roads.geojson").open(encoding="utf-8") as f:
    roads_data = json.load(f)

for feature in roads_data["features"]:
    highway = feature.setdefault("properties", {}).get("highway")
    feature["properties"]["compute"] = {
        "highwayGroup": highway if highway in ("primary", "secondary") else "other"
    }

roads = ak.GeoJSON("roads", values=roads_data, layer_type="polylines")
roads_layer = ak.Layer(
    roads,
    id="roads_layer",
    type="polylines",
    encoding=ak.Encoding(
        color=ak.field(
            "properties.compute.highwayGroup",
            ak.Scale(type="categorical", scheme="observable10"),
        )
    ),
)

spec = ak.Spec(data=[roads], views=[ak.Map(layers=[roads_layer])])


if __name__ == "__main__":
    spec.window(height="760px")
