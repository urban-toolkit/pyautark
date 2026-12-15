"""Move Manhattan regions to filter trips. The offline demo uses illustrative coordinates."""
from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


def manhattan_flows(gallery: bool = False) -> ak.Spec:
    local = Path(__file__).resolve().parents[1] / "data" / "mnt_neighs.geojson"
    areas = ak.GeoJSON("manhattan", coordinate_format="EPSG:4326",
                       url="/data/mnt_neighs.geojson" if gallery else local.as_uri())
    trips = ak.CSV("trips", url="/data/manhattan-taxi-trips.csv") if gallery else ak.CSV("trips", values=[
        ["pickup_lon", "pickup_lat", "dropoff_lon", "dropoff_lat", "hour", "duration_sec", "fare_usd"],
        [-73.981, 40.756, -74.001, 40.715, 8, 720, 18.50],
        [-73.988, 40.753, -74.007, 40.711, 18, 1810, 25.50],
        [-74.001, 40.715, -73.981, 40.756, 9, 300, 13.25],
        [-73.962, 40.77, -73.999, 40.72, 17, 925, 20.75],
    ])
    regions = [
        ak.NamedRegion("Midtown", [(-73.994, 40.746), (-73.968, 40.746), (-73.968, 40.766),
                                   (-73.994, 40.766), (-73.994, 40.746)]),
        ak.NamedRegion("Lower Manhattan", [(-74.015, 40.703), (-73.988, 40.703), (-73.988, 40.728),
                                           (-74.015, 40.728), (-74.015, 40.703)], "#ad501f"),
    ]
    flow = ak.NamedFlow("Midtown → Lower Manhattan", "Midtown", "Lower Manhattan",
                        (-73.981, 40.756), (-74.001, 40.715))
    view = ak.Map(
        [ak.Layer(areas).style(color="#e5ecf0", opacity=0.9)],
        show_ui={"selection": True, "legend": False, "menu": False},
        regions=regions, flows=[flow],
        flow_data=ak.FlowData(trips, ("pickup_lon", "pickup_lat"), ("dropoff_lon", "dropoff_lat"),
                              trip_summary=ak.TripSummary("hour", "duration_sec", "fare_usd")),
    )
    return ak.Spec(workspaces=[ak.Workspace("EPSG:3857", 0.01)], data=[areas, trips], views=[view])


spec = manhattan_flows()

if __name__ == "__main__":
    spec.window(height="760px")
