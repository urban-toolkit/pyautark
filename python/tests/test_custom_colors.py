from __future__ import annotations

import unittest

import pyautark as ak


def _layer(scale: ak.Scale) -> dict:
    source = ak.GeoJSON("parcels", values={"type": "FeatureCollection", "features": []}, layer_type="polygons")
    layer = ak.Layer(source).encode(color=ak.field("land_use", scale))
    return layer.to_dict()


class CustomColorsTest(unittest.TestCase):
    def test_colors_pair_with_the_domain(self) -> None:
        out = _layer(ak.Scale(type="categorical", domain=["a", "b"], colors=["#ff0000", "#00ff00"]))
        self.assertEqual(out["colorMapDomain"], ["a", "b"])
        self.assertEqual(out["colorMapCategoryColors"], ["#ff0000", "#00ff00"])
        self.assertTrue(out["isColorMap"])
        self.assertNotIn("colorMapInterpolator", out)

    def test_a_named_scheme_alone_writes_no_colors(self) -> None:
        out = _layer(ak.Scale(type="categorical", scheme="tableau10", domain=["a", "b"]))
        self.assertNotIn("colorMapCategoryColors", out)

    def test_colors_and_a_scheme_are_refused_together(self) -> None:
        with self.assertRaisesRegex(ValueError, "a scheme or colors, not both"):
            _layer(ak.Scale(type="categorical", scheme="tableau10", domain=["a", "b"], colors=["#ff0000", "#00ff00"]))

    def test_colors_need_a_categorical_scale_with_a_domain(self) -> None:
        with self.assertRaises(ValueError):
            _layer(ak.Scale(colors=["#ff0000"]))
        with self.assertRaises(ValueError):
            _layer(ak.Scale(type="categorical", colors=["#ff0000"]))

    def test_colors_and_domain_pair_one_to_one(self) -> None:
        with self.assertRaises(ValueError):
            _layer(ak.Scale(type="categorical", domain=["a", "b"], colors=["#ff0000"]))

    def test_a_color_that_is_not_hex_is_refused_not_dropped(self) -> None:
        with self.assertRaises(ValueError):
            _layer(ak.Scale(type="categorical", domain=["a", "b"], colors=["#ff0000", "green"]))


if __name__ == "__main__":
    unittest.main()
