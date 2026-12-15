"""Replay browser trait updates on the notebook widgets and return their resulting specs."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(root / "python"), str(root)]
from examples.jupyter.taxi_dashboard import TaxiDashboard

dashboard = TaxiDashboard(airports=sys.argv[1] == "P11")
dashboard.chart.selections = json.load(sys.stdin)
if dashboard.airports:
    output = {"brushed": dashboard.bars.spec}
    dashboard.destination.value = 162
    output["changed"] = dashboard.bars.spec
else:
    dashboard.role.value = "Pickup"
    dashboard.map.picked = {"choices": [dashboard.ids.index(87)]}
    output = {"changed": dashboard.chart.spec}
assert not dashboard.chart.selections
print(json.dumps({**output, "map": dashboard.map.spec,
                  "traits": {"pick": dashboard.map.pick, "picked": dashboard.map.picked,
                             "feature_tooltip": dashboard.map.feature_tooltip}}))
