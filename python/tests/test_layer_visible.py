from __future__ import annotations

import unittest

import pyautark as ak


def _source() -> ak.GeoJSON:
    feature = {
        "type": "Feature",
        "properties": {},
        "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [0, 0]]]},
    }
    return ak.GeoJSON("parcels", values={"type": "FeatureCollection", "features": [feature]}, layer_type="polygons")


class LayerVisibleTest(unittest.TestCase):
    def test_a_hidden_layer_is_loaded_and_skipped(self) -> None:
        self.assertTrue(ak.Layer(_source(), visible=False).to_dict()["isSkip"])

    def test_a_visible_layer_writes_nothing(self) -> None:
        self.assertNotIn("isSkip", ak.Layer(_source()).to_dict())
        self.assertNotIn("isSkip", ak.Layer(_source(), visible=True).to_dict())

    def test_visible_keeps_the_other_layer_fields(self) -> None:
        out = ak.Layer(_source(), id="Parcels", visible=False).style(opacity=0.5).to_dict()
        self.assertEqual((out["title"], out["opacity"], out["isSkip"]), ("Parcels", 0.5, True))

    def test_the_spec_validates_against_the_schema(self) -> None:
        try:
            import jsonschema  # noqa: F401
        except ImportError:
            self.skipTest("jsonschema is not installed")
        source = _source()
        ak.Spec(data=[source], views=[ak.Map(layers=[ak.Layer(source, id="Shown"), ak.Layer(source, id="Hidden", visible=False)])]).validate()


if __name__ == "__main__":
    unittest.main()
