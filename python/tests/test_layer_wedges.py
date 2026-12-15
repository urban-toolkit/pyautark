from __future__ import annotations

import unittest

import pyautark as ak


def _frames() -> ak.GeoParquet:
    return ak.GeoParquet("frames", url="https://example.org/frames.parquet")


class LayerWedgesTest(unittest.TestCase):
    def test_a_heading_column_draws_wedges(self) -> None:
        out = ak.Layer(_frames()).wedges("heading_deg").to_dict()
        self.assertEqual(out["headingBy"], "heading_deg")
        self.assertNotIn("spread", out)
        self.assertNotIn("spreadBy", out)

    def test_a_number_gives_every_wedge_one_spread_and_a_column_each_its_own(self) -> None:
        self.assertEqual(ak.Layer(_frames()).wedges("heading_deg", spread=90).to_dict()["spread"], 90)
        out = ak.Layer(_frames()).wedges(ak.field("heading_deg"), spread=ak.field("fov_deg")).to_dict()
        self.assertEqual((out["headingBy"], out["spreadBy"]), ("heading_deg", "fov_deg"))

    def test_refuses_a_spread_that_is_not_an_angle(self) -> None:
        for spread in (0, -10, 400):
            with self.assertRaises(ValueError):
                ak.Layer(_frames()).wedges("h", spread=spread)
        with self.assertRaises(TypeError):
            ak.Layer(_frames()).wedges("h", spread=True)

    def test_keeps_the_other_settings_of_the_layer(self) -> None:
        out = ak.Layer(_frames()).encode(color="camera_slot").style(size=6).wedges("heading_deg", spread=60).to_dict()
        self.assertEqual(out["getFnv"], "camera_slot")
        self.assertEqual(out["pointSize"], 6)
        self.assertEqual(out["spread"], 60)

    def test_the_spec_validates_against_the_schema(self) -> None:
        source = _frames()
        spec = ak.Spec(data=[source], views=[ak.Map(layers=[ak.Layer(source).wedges("heading_deg", spread=90)])])
        try:
            spec.validate()
        except ImportError:
            self.skipTest("jsonschema not installed")


if __name__ == "__main__":
    unittest.main()
