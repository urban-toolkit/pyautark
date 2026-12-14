#!/usr/bin/env python3
"""SQL tables — two tables made by DuckDB queries over the neighborhoods: the large ones, drawn over the rest, and the
ten largest by area, in a bar chart colored by area, with its own axis titles and tick formats (guide: autk-db/analyzing-data, raw SQL).

autk-db keeps a GeoJSON feature's properties in a JSON column, `properties`, read with `json_extract_string`."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


DATA_DIR = Path(__file__).resolve().parents[1] / "data"

neighborhoods = ak.GeoJSON("neighborhoods", url=(DATA_DIR / "mnt_neighs.geojson").as_uri())
AREA = "CAST(json_extract_string(properties, '$.shape_area') AS DOUBLE)"

large = ak.Sql(
    "large",
    f"SELECT properties, geometry FROM neighborhoods WHERE {AREA} > 30000000",
    layer_type="polygons",
)
largest = ak.Sql(
    "largest",
    f"SELECT json_extract_string(properties, '$.ntaabbrev') AS name, {AREA} / 1000000 AS km2 "
    "FROM neighborhoods ORDER BY km2 DESC LIMIT 10",
)

spec = ak.Spec(
    metadata=ak.Metadata(title="SQL Tables"),
    data=[neighborhoods],
    transforms=[large, largest],
    views=[
        ak.Map(
            layers=[
                ak.Layer(neighborhoods, id="neighborhoods").style(color="#dddddd"),
                ak.Layer("large", id="large").style(color="#e45756"),
            ]
        ),
        ak.Barchart(
            "largest", x="name", y="km2", name="largest", title="Largest neighborhoods",
            axis_labels=["Neighborhood", "Area (km²)"], tick_formats=["", ".1f"], width=760,
            color="km2", scale=ak.Scale(scheme="Reds", domain=[0, 40]),
        ),
    ],
    layout=ak.Layout(type="vertical"),
)

if __name__ == "__main__":
    spec.window(height="900px")
