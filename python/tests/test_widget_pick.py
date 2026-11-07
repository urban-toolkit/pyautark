from __future__ import annotations

import unittest

import pyautark as ak


def _spec() -> ak.Spec:
    feature = {
        "type": "Feature",
        "properties": {},
        "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [0, 0]]]},
    }
    source = ak.GeoJSON("parcels", values={"type": "FeatureCollection", "features": [feature]}, layer_type="polygons")
    return ak.Spec(data=[source], views=[ak.Map(layers=[ak.Layer(source, id="Parcels")])])


class WidgetPickTest(unittest.TestCase):
    def setUp(self) -> None:
        try:
            import anywidget  # noqa: F401
        except ImportError:
            self.skipTest("anywidget not installed")

    def test_nothing_is_pickable_or_picked_to_begin_with(self) -> None:
        widget = ak.create_widget(_spec())
        self.assertEqual(widget.pick, [])
        self.assertEqual(widget.picked, {})

    def test_pick_and_picked_are_synced(self) -> None:
        widget = ak.create_widget(_spec())
        widget.pick = ["parcels"]
        widget.picked = {"parcels": [4, 9]}
        self.assertEqual((widget.pick, widget.picked), (["parcels"], {"parcels": [4, 9]}))
        self.assertTrue(widget.trait_metadata("pick", "sync"))
        self.assertTrue(widget.trait_metadata("picked", "sync"))

    def test_an_observer_hears_a_pick_made_in_the_page(self) -> None:
        widget = ak.create_widget(_spec())
        heard: list[dict] = []
        widget.observe(lambda change: heard.append(change["new"]), names="picked")
        widget.picked = {"parcels": [2]}          # what the frontend does through the model
        self.assertEqual(heard, [{"parcels": [2]}])


if __name__ == "__main__":
    unittest.main()
