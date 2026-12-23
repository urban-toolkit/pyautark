"""Median durations and trip shares from JFK and LaGuardia (Gallery P11)."""
from __future__ import annotations

import csv
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "python"))

import pyautark as ak

DATA = Path(__file__).resolve().parents[1] / "data" / "taxi_routes.csv"
HOURS = [f"{hour:02}:00" for hour in range(24)]


BINS = [f"{start}–{start + 15}" for start in range(0, 120, 15)]
STAMPS = [f"2000-01-01T{hour}:00Z" for hour in HOURS]


def airport_points(path: Path, destination: int) -> list[dict]:
    """Keep the duration counts behind each median so a brush can pool trips across hours."""
    from statistics import median

    airports = {"132": "JFK", "138": "LaGuardia"}
    times = {airport: [[] for _ in HOURS] for airport in airports.values()}
    with path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            if row["pickup"] in airports and int(row["dropoff"]) == destination:
                times[airports[row["pickup"]]][int(row["hour"])].append(int(row["seconds"]) / 60)

    points = []
    for airport, hourly in times.items():
        if not any(hourly):
            raise ValueError(f"No trips from {airport} to zone {destination}")
        for hour, durations in enumerate(hourly):
            if not durations:
                continue
            counts = [0] * len(BINS)
            for minutes in durations:
                counts[min(len(BINS) - 1, int(minutes // 15))] += 1
            points.append({"airport": airport, "hour": hour, "counts": counts,
                           "series": [{"timestamp": STAMPS[hour], "value": median(durations)}]})
    return points


def duration_shares(points: list[dict], selected: list[int]) -> list[dict]:
    """An empty selection restores the full route. Normalize within each airport."""
    totals = {}
    for index in selected or range(len(points)):
        point = points[index]
        counts = totals.setdefault(point["airport"], [0] * len(BINS))
        for i, n in enumerate(point["counts"]):
            counts[i] += n
    return [{"airport": airport, "bin": label, "share": count / sum(counts)}
            for airport, counts in totals.items() for label, count in zip(BINS, counts)]


def airport_views(points: list[dict], selected: list[int]) -> ak.Spec:
    profile = ak.GeoJSON("profile", values={"type": "FeatureCollection", "features": [
        {"type": "Feature", "geometry": {"type": "Point", "coordinates": [0, 0]},
         "properties": {"airport": p["airport"], "count": sum(p["counts"]), "series": p["series"]}}
        for p in points
    ]}, layer_type="points")
    distribution = ak.JSON("distribution", values=duration_shares(points, selected))
    timeline = ak.Timeseries(profile, series="series", group_by="airport", scales={"x": STAMPS},
                             title="Median travel time", selection=ak.interval("hours"), hover=True, width="auto", height=325,
                             margins={"top": 34, "right": 18, "bottom": 56, "left": 58},
                             axis_labels=["Pickup hour (NYC local time)", "Median minutes"],
                             annotations=[{"id": "morning", "type": "band", "x": [STAMPS[7], STAMPS[9]],
                                           "label": "Morning rush", "color": "#126a82"}])
    bars = ak.Barchart(distribution, "bin", "share", group_by="airport", title="Trip duration by airport",
                       width="auto", height=325,
                       scales={"x": BINS, "y": [0, 1]}, axis_labels=["Trip duration (minutes)", "Share of trips"],
                       margins={"top": 34, "right": 16, "bottom": 53, "left": 58})
    return ak.Spec(data=[profile, distribution], views=[timeline, bars])


def airport_spec(path: Path = DATA, destination: int = 161) -> ak.Spec:
    return airport_views(airport_points(path, destination), [])


spec = airport_spec()

if __name__ == "__main__":
    spec.window(height="700px")
