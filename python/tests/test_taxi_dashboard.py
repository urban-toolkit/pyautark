"""Kernel-side interactions for the taxi notebook."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


class TaxiDashboardTests(unittest.TestCase):
    def setUp(self):
        try:
            import anywidget  # noqa: F401
        except ImportError:
            self.skipTest("anywidget not installed")
        from examples.jupyter.taxi_dashboard import TaxiDashboard
        self.dashboard = TaxiDashboard

    def test_hours_pool_counts_and_route_resets_brush(self):
        d = self.dashboard()
        d.map_spec().validate()
        original = d.bars.spec
        d.chart.selections = {"hours": [0, 1]}
        rows = d.bars.spec["data"][0]["jsonObject"]
        self.assertEqual(len(rows), 8)
        self.assertEqual({row["airport"] for row in rows}, {"JFK"})
        counts = [a + b for a, b in zip(d.points[0]["counts"], d.points[1]["counts"])]
        self.assertEqual([row["share"] for row in rows], [value / sum(counts) for value in counts])
        d.chart.selections = {"hours": []}
        self.assertEqual(d.bars.spec, original)
        d.chart.selections = {"hours": [0]}
        d.map.picked = {"choices": [d.ids.index(162)]}
        self.assertEqual(d.destination.value, 162)
        self.assertEqual(d.chart.selections, {})
        self.assertNotEqual(d.bars.spec, original)
        self.assertIn("2,052 JFK", d.status.value)
        self.assertEqual(d.map.picked, d.active())

    def test_zone_roles_and_conflicting_endpoints(self):
        d = self.dashboard(airports=False)
        d.map_spec().validate()
        d.map.picked = {"choices": [d.ids.index(186)]}
        self.assertEqual(d.destination.value, 186)
        d.role.value = "Pickup"
        d.pickup.value = 186
        self.assertEqual(d.destination.value, 161)
        self.assertNotIn(186, dict(d.destination.options).values())
        d.map.picked = {"choices": [d.ids.index(87)]}
        self.assertEqual(d.pickup.value, 87)
        self.assertEqual(d.map.picked, d.active())
        self.assertEqual(len(d.chart.spec["data"][0]["geojsonObject"]["features"]), 298)
        self.assertIn(186, dict(d.destination.options).values())
        d.map.picked = {"choices": []}
        self.assertEqual(d.map.picked, d.active())
