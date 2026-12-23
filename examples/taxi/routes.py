"""Zone data and route maps shared by the notebook and HTML taxi examples."""
from __future__ import annotations

import json

import pyautark as ak
from examples.python.airport_trips import DATA

AIRPORTS = (132, 138)
ORIGINS = (237, 186, 79, 87, *AIRPORTS)
DESTINATIONS = (161, 162, 163, 164, 186, 230)


class TaxiZones:
    def __init__(self, airports: bool):
        self.airports = airports
        self.zones = json.loads(DATA.with_name("taxi_zones.geojson").read_text(encoding="utf-8"))["features"]
        self.lookup = {f["properties"]["id"]: f["properties"] for f in self.zones}
        eligible = set(AIRPORTS if airports else ORIGINS).union(DESTINATIONS)
        self.ids = [i for i in self.lookup if i in eligible]

    def options(self, ids):
        return [(self.lookup[i]["name"], i) for i in ids]

    def active(self, origins, destination):
        return {"choices": [i for i, zone in enumerate(self.ids)
                            if zone in origins or zone == destination]}

    def map_spec(self, origins, destination):
        def source(name, features, kind="polygons"):
            return ak.GeoJSON(name, values={"type": "FeatureCollection", "features": features},
                              coordinate_format="EPSG:4326", layer_type=kind)

        city = source("city", [f for f in self.zones if f["properties"]["id"] not in self.ids])
        choices = source("choices", [f for f in self.zones if f["properties"]["id"] in self.ids])
        end = self.lookup[destination]["center"]
        # The first polygon table clips all later sources. Keep both disjoint zone sets
        # and the parts of route lines over water inside one undrawn NYC extent.
        extent = source("extent", [{"type": "Feature", "properties": {},
                                    "geometry": {"type": "Polygon", "coordinates": [[
                                        [-74.3, 40.45], [-73.65, 40.45], [-73.65, 40.95],
                                        [-74.3, 40.95], [-74.3, 40.45],
                                    ]]}}])
        data = [extent, city, choices]
        layers = [ak.Layer(city).style(color="#a2b8c2", opacity=0.45, stroke=False),
                  ak.Layer(choices, picked=self.active(origins, destination)["choices"]).style(color="#5093aa", stroke="#214b60")]
        compact = not any(i in AIRPORTS for i in origins)
        for i, origin in enumerate(origins):
            start = self.lookup[origin]["center"]
            line = source(f"route{i}", [{"type": "Feature", "properties": {"pickup": origin},
                          "geometry": {"type": "LineString", "coordinates": [start, end]}}], "polylines")
            data.append(line)
            color = ("#126a82", "#ad501f")[i] if self.airports else "#ad005c"
            layers.append(ak.Layer(line).style(color=color, width=65 if compact else 200))
        camera = ak.Camera(center=(-73.985, 40.747), zoom=11.9) if compact else ak.Camera(
            center=(-73.89, 40.715), zoom=10.9)
        return ak.Spec(data=data, views=[ak.Map(layers, camera=camera, show_ui=False, highlight_color="#edaa43")])
