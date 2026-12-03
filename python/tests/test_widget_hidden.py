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


class WidgetHiddenTest(unittest.TestCase):
    def setUp(self) -> None:
        try:
            import anywidget  # noqa: F401
        except ImportError:
            self.skipTest("anywidget not installed")

    def test_nothing_is_hidden_to_begin_with(self) -> None:
        self.assertEqual(ak.create_widget(_spec()).hidden, {})

    def test_hidden_is_a_synced_table_to_positions_trait(self) -> None:
        widget = ak.create_widget(_spec())
        widget.hidden = {"parcels": [0, 2, 5]}
        self.assertEqual(widget.hidden, {"parcels": [0, 2, 5]})
        self.assertTrue(widget.trait_metadata("hidden", "sync"))

    def test_changing_hidden_does_not_touch_the_spec(self) -> None:
        widget = ak.create_widget(_spec())
        before = widget.spec
        widget.hidden = {"parcels": [1]}
        self.assertIs(widget.spec, before)

    def test_observers_hear_a_change_of_hidden_and_not_of_spec(self) -> None:
        widget = ak.create_widget(_spec())
        heard: list[str] = []
        widget.observe(lambda change: heard.append(change["name"]), names=["hidden", "spec"])
        widget.hidden = {"parcels": [3]}
        self.assertEqual(heard, ["hidden"])


if __name__ == "__main__":
    unittest.main()
