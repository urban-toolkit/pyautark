#!/usr/bin/env python3
"""Compare Manhattan noise reports by hour and location (Gallery P10)."""
from __future__ import annotations

import csv
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak


def noise_spec(path: Path) -> ak.Spec:
    hours = [f"2000-01-01T{hour:02}:00:00Z" for hour in range(24)]
    days = defaultdict(set)
    weekend = Counter()
    reports = []
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            if not row["longitude"].strip() or not row["latitude"].strip():
                continue
            time = datetime.strptime(row["date"], "%m/%d/%Y %I:%M:%S %p")
            group = "Weekends" if time.weekday() >= 5 else "Weekdays"
            days[group].add(time.date())
            if group == "Weekends":
                weekend[time.hour] += 1
            reports.append((group, time.hour, float(row["longitude"]), float(row["latitude"])))

    # Each report contributes its share of one day to its group's hourly rate.
    features = [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
         "properties": {"group": group, "longitude": lon, "latitude": lat,
                        "hourly": [{"timestamp": hours[hour], "value": 1 / len(days[group])}]}}
        for group, hour, lon, lat in reports
    ]
    data = ak.GeoJSON("reports", values={"type": "FeatureCollection", "features": features},
                      layer_type="points", coordinate_format="EPSG:4326")
    brush, click = ak.interval("hours"), ak.point("locations")
    peak = max(range(24), key=lambda hour: weekend[hour])
    timeline = ak.Timeseries(
        data, series="hourly", group_by="group", reducer="sum", scales={"x": hours},
        axis_labels=["Hour of day (local)", "Reports per day"], width="auto", height=360,
        margins={"top": 38, "right": 20, "bottom": 62, "left": 58}, selection=brush,
        annotations=[
            {"id": "overnight", "type": "band", "x": [hours[0], hours[5]], "label": "Overnight", "color": "#126a82"},
            {"id": "mean", "type": "line", "y": "mean", "label": "Mean hourly rate", "color": "#526073"},
            {"id": "peak", "type": "point", "series": "Weekends", "x": hours[peak], "label": "Weekend peak"},
        ],
    )
    locations = ak.Hexbin(
        data, "longitude", "latitude", radius=10, selection=click, width="auto", height=360,
        axis_labels=["Longitude", "Latitude"], tick_formats=[".2f", ".2f"],
        margins={"top": 20, "right": 25, "bottom": 52, "left": 72},
    )
    return ak.Spec(data=[data], views=[timeline, locations], links=[ak.Link(brush, locations), ak.Link(click, timeline)])


spec = noise_spec(Path(__file__).resolve().parents[1] / "data" / "noise_manhattan_clean.csv")

if __name__ == "__main__":
    spec.window(height="760px")
