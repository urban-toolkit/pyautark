"""Export interactive taxi pages with the local widget bundle and inline route data."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if __package__ in (None, ""):
    sys.path[:0] = [str(HERE.parents[1] / "python"), str(HERE.parents[1])]

from examples.python.airport_trips import BINS, DATA, airport_points, airport_views
from examples.python.taxi_cohorts import route_spec
from examples.taxi.routes import AIRPORTS, DESTINATIONS, ORIGINS, TaxiZones
from pyautark.display import _script_safe_json
from pyautark.widget import _read_widget_esm


def payload(airports: bool) -> dict:
    """Build each valid route once, sharing the large zone geometries across routes."""
    zones = TaxiZones(airports)
    routes = {}
    result = {"airports": airports, "routes": routes, "zones": zones.ids,
              "origins": zones.options(ORIGINS), "destinations": zones.options(DESTINATIONS)}
    for pickup in ([0] if airports else ORIGINS):
        origins = AIRPORTS if airports else (pickup,)
        for destination in DESTINATIONS:
            if destination in origins:
                continue
            spec = zones.map_spec(origins, destination).to_dict()
            shared = [s for s in spec["data"] if s["outputTableName"] in ("extent", "city", "choices")]
            result["base"] = shared
            spec["data"] = [s for s in spec["data"] if s not in shared]
            route = {"map": spec, "picked": zones.active(origins, destination)}
            if airports:
                points = airport_points(DATA, destination)
                plots = airport_views(points, []).to_dict()
                route["chart"] = {"data": plots["data"][:1], "plot": plots["plot"][0]}
                route["points"] = points
                result["bars"] = plots["plot"][1]
                result["bins"] = BINS
            else:
                route["chart"] = route_spec(DATA, pickup, destination).to_dict()
            routes[f"{pickup}-{destination}"] = route
    return result


def taxi_html(airports: bool = True) -> str:
    """Return a standalone HTML page. DuckDB runtime files load from the CDN."""
    title = "JFK and LaGuardia" if airports else "Weekday and weekend fares"
    template = (HERE / "dashboard.html").read_text(encoding="utf-8")
    script = (HERE / "dashboard.js").read_text(encoding="utf-8")
    data = _script_safe_json(payload(airports), separators=(",", ":"), allow_nan=False)
    return (template.replace("{{title}}", title).replace("{{script}}", script)
            .replace("{{runtime}}", _script_safe_json(_read_widget_esm())).replace("{{routes}}", data))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--only", choices=["airports", "cohorts"])
    args = parser.parse_args()
    args.directory.mkdir(parents=True, exist_ok=True)
    for name in ("airports", "cohorts"):
        if args.only is None or args.only == name:
            path = args.directory / f"taxi-{name}.html"
            path.write_text(taxi_html(name == "airports"), encoding="utf-8")
            print(path)
