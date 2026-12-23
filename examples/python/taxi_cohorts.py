"""Compare weekday and weekend taxi fares on one route (Gallery P12)."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak

DATA = Path(__file__).resolve().parents[1] / "data" / "taxi_routes.csv"
HOURS = [f"{hour:02}:00" for hour in range(24)]


def route_spec(path: Path = DATA, pickup: int = 237, destination: int = 230) -> ak.Spec:
    from math import ceil

    # One shared table keeps trip IDs stable between filtered scatterplots and hourly bins.
    cohorts = {"Weekday": [], "Weekend": []}
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if int(row["pickup"]) != pickup or int(row["dropoff"]) != destination:
                continue
            label = "Weekend" if row["weekend"] == "1" else "Weekday"
            if len(cohorts[label]) < 400:
                cohorts[label].append({"cohort": label, "hourLabel": HOURS[int(row["hour"])],
                                       "minutes": int(row["seconds"]) / 60, "fare": int(row["cents"]) / 100})

    rows = cohorts["Weekday"] + cohorts["Weekend"]
    if not rows:
        raise ValueError(f"No trips from zone {pickup} to {destination}")
    # Preserve categorical labels such as "07:00" verbatim. JSON table inference converts them to TIME.
    trips = ak.GeoJSON("trips", values={"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": None, "properties": row} for row in rows
    ]})
    bounds = {axis: [0, max(5, ceil(max(row[field] for row in rows) / 5) * 5)]
              for axis, field in [("x", "minutes"), ("y", "fare")]}
    click = ak.point("hours")
    hours = ak.Histogram(trips, "hourLabel", selection=click, title="Trips by pickup hour", scales={"x": HOURS}, width="auto", height=235,
                         axis_labels=["Pickup hour (NYC local time)", "Sampled trips"],
                         margins={"top": 14, "right": 20, "bottom": 52, "left": 58})
    plots, links = [], []
    for label in cohorts:
        brush = ak.interval(label.lower())
        scatter = ak.Scatterplot(
            trips, "minutes", "fare", title=label, color="cohort", selection=brush, scales=bounds,
            filter={"attribute": "cohort", "op": "==", "value": label}, width="auto", height=290,
            axis_labels=["Trip duration (minutes)", "Metered fare ($)"],
            margins={"top": 16, "right": 18, "bottom": 48, "left": 60},
            annotations=[{"id": "fit", "type": "line", "fit": "linear", "label": "Fit", "color": "#384859"},
                         {"id": "centroid", "type": "point", "x": "mean", "y": "mean",
                          "label": "Centroid", "color": "#384859"}],
        )
        plots.append(scatter)
        links.extend([ak.Link(brush, hours), ak.Link(click, scatter)])
    return ak.Spec(data=[trips], views=[*plots, hours], links=links)


spec = route_spec()

if __name__ == "__main__":
    spec.window(height="880px")
