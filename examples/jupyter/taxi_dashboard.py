"""Notebook controls for the two NYC taxi Gallery examples."""
from __future__ import annotations

import ipywidgets as widgets

import pyautark as ak
from examples.python.airport_trips import DATA, HOURS, airport_points, airport_views
from examples.python.taxi_cohorts import route_spec

from examples.taxi.routes import AIRPORTS, DESTINATIONS, ORIGINS, TaxiZones


class TaxiDashboard:
    """Keep the map, route selectors and linked plots in sync in a live kernel."""

    def __init__(self, airports: bool = True):
        self.airports = airports
        self.zones = TaxiZones(airports)
        self.ids = self.zones.ids
        self.pickup = widgets.Dropdown(description="Pickup", options=self.options(ORIGINS), value=237)
        self.destination = widgets.Dropdown(description="Drop-off", options=self.options(DESTINATIONS),
                                            value=161 if airports else 230)
        self.role = widgets.ToggleButtons(description="Map sets", options=["Pickup", "Drop-off"], value="Drop-off")
        self.status = widgets.Label()
        self.busy = False
        self.map = self.map_spec().widget(height="400px")
        self.map.pick = ["choices"]
        self.map.feature_tooltip = {"choices": {"name": "Zone"}}
        self.map.picked = self.active()
        self.map.observe(self.on_pick, names="picked")
        self.destination.observe(self.on_route, names="value")
        self.pickup.observe(self.on_route, names="value")
        controls = [self.destination] if airports else [self.pickup, self.destination, self.role]
        self.chart = self.chart_spec().widget(height="340px" if airports else "880px")
        if airports:
            self.bars = self.distribution().widget(height="340px")
            self.chart.observe(self.on_hours, names="selections")
        self.panel = widgets.VBox([*controls, self.map, self.status, self.chart, *([self.bars] if airports else [])])

    def options(self, ids):
        return self.zones.options(ids)

    @property
    def origins(self):
        return AIRPORTS if self.airports else (self.pickup.value,)

    def active(self):
        return self.zones.active(self.origins, self.destination.value)

    def map_spec(self):
        return self.zones.map_spec(self.origins, self.destination.value)

    def chart_spec(self):
        if self.airports:
            self.points = airport_points(DATA, self.destination.value)
            views = airport_views(self.points, [])
            return ak.Spec(data=views.data[:1], views=views.views[:1])
        spec = route_spec(DATA, self.pickup.value, self.destination.value)
        rows = spec.data[0].values["features"]
        weekdays = sum(f["properties"]["cohort"] == "Weekday" for f in rows)
        self.status.value = f"{weekdays} weekday and {len(rows) - weekdays} weekend trips sampled"
        return spec

    def distribution(self):
        selected = self.chart.selections.get("hours", [])
        subset = [self.points[i] for i in selected] if selected else self.points
        hours = sorted({p["hour"] for p in subset})
        label = ", ".join(HOURS[h] for h in hours) if selected else "All pickup hours"
        counts = [sum(sum(p["counts"]) for p in subset if p["airport"] == name) for name in ("JFK", "LaGuardia")]
        self.status.value = f"{label} · {counts[0]:,} JFK · {counts[1]:,} LaGuardia"
        views = airport_views(self.points, selected)
        return ak.Spec(data=views.data[1:], views=views.views[1:])

    def on_hours(self, change):
        if not self.busy:
            self.bars.spec = self.distribution().to_dict()

    def on_pick(self, change):
        if self.busy:
            return
        added = set(change["new"].get("choices", [])) - set(self.active()["choices"])
        if added:
            zone = self.ids[min(added)]
            if not self.airports and self.role.value == "Pickup":
                if zone in ORIGINS and zone != self.destination.value:
                    self.pickup.value = zone
            elif zone in DESTINATIONS and zone not in self.origins:
                self.destination.value = zone
        self.map.picked = self.active()

    def on_route(self, change):
        if self.busy:
            return
        self.busy = True
        try:
            if not self.airports and change["owner"] is self.pickup:
                valid = [i for i in DESTINATIONS if i != self.pickup.value]
                previous = self.destination.value
                self.destination.options = self.options(valid)
                self.destination.value = previous if previous in valid else valid[0]
            self.chart.selections = {}
            self.chart.spec = self.chart_spec().to_dict()
            if self.airports:
                self.bars.spec = self.distribution().to_dict()
            self.map.picked = self.active()
            self.map.spec = self.map_spec().to_dict()
        finally:
            self.busy = False
