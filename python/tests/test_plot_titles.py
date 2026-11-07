from __future__ import annotations

import unittest

import pyautark as ak


# The schema wants all four sides: a partial margins dict is refused by Spec.validate(), for Barchart too.
FULL_MARGINS = {"left": 60, "right": 20, "top": 50, "bottom": 70}


def _source() -> ak.GeoJSON:
    feature = {
        "type": "Feature",
        "properties": {"area": 1.0, "count": 2},
        "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [0, 0]]]},
    }
    return ak.GeoJSON("parcels", values={"type": "FeatureCollection", "features": [feature]}, layer_type="polygons")


class PlotTitlesTest(unittest.TestCase):
    def test_histogram_and_scatterplot_take_a_title_and_margins(self) -> None:
        source = _source()
        histogram = ak.Histogram(source, x="area", title="Polygon area (ha)", margins=FULL_MARGINS).to_dict()
        scatter = ak.Scatterplot(source, x="area", y="count", title="Area against count").to_dict()
        self.assertEqual(histogram["title"], "Polygon area (ha)")
        self.assertEqual(histogram["margins"], FULL_MARGINS)
        self.assertEqual(scatter["title"], "Area against count")
        self.assertNotIn("margins", scatter)

    def test_without_them_nothing_changes(self) -> None:
        source = _source()
        for plot in (ak.Histogram(source, x="area"), ak.Scatterplot(source, x="area", y="count")):
            out = plot.to_dict()
            self.assertNotIn("title", out)
            self.assertNotIn("margins", out)

    def test_the_workspace_is_still_written(self) -> None:
        self.assertEqual(ak.Histogram(_source(), x="area", workspace="w").to_dict()["workspace"], "w")

    def test_positional_arguments_keep_their_meaning(self) -> None:
        # title and margins were added at the end, so older positional calls are unaffected.
        histogram = ak.Histogram(_source(), "area", "hist", 12, None, 400, 200, "w")
        out = histogram.to_dict()
        self.assertEqual((out["id"] if "id" in out else None, out["width"], out["height"], out["workspace"]), ("hist", 400, 200, "w"))

    def test_a_partial_margins_dict_is_refused_by_the_schema(self) -> None:
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema is not installed")
        source = _source()
        spec = ak.Spec(data=[source], views=[ak.Map(layers=[ak.Layer(source, id="Parcels")]),
                                             ak.Histogram(source, x="area", margins={"left": 60})])
        with self.assertRaises(jsonschema.ValidationError):
            spec.validate()

    def test_the_spec_validates_against_the_schema(self) -> None:
        try:
            import jsonschema  # noqa: F401
        except ImportError:
            self.skipTest("jsonschema is not installed")
        source = _source()
        ak.Spec(data=[source], views=[
            ak.Map(layers=[ak.Layer(source, id="Parcels")]),
            # Two plots of one table need names (ids), or the grammar cannot tell them apart.
            ak.Histogram(source, x="area", name="hist", title="Polygon area (ha)", margins=FULL_MARGINS),
            ak.Scatterplot(source, x="area", y="count", name="scatter", title="Area against count"),
        ]).validate()


if __name__ == "__main__":
    unittest.main()
