from __future__ import annotations

import unittest

import pyautark as ak


def _spec() -> ak.Spec:
    feature = {
        "type": "Feature",
        "properties": {"name": "a"},
        "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [0, 0]]]},
    }
    source = ak.GeoJSON("parcels", values={"type": "FeatureCollection", "features": [feature]}, layer_type="polygons")
    return ak.Spec(data=[source], views=[ak.Map(layers=[ak.Layer(source, id="Parcels")])])


class WidgetTooltipTest(unittest.TestCase):
    def setUp(self) -> None:
        try:
            import anywidget  # noqa: F401
        except ImportError:
            self.skipTest("anywidget not installed")

    def test_no_table_has_a_tooltip_to_begin_with(self) -> None:
        self.assertEqual(ak.create_widget(_spec()).feature_tooltip, {})

    def test_feature_tooltip_is_synced_and_leaves_ipywidgets_tooltip_alone(self) -> None:
        widget = ak.create_widget(_spec())
        widget.feature_tooltip = {"parcels": {"name": "Name"}}
        self.assertEqual(widget.feature_tooltip, {"parcels": {"name": "Name"}})
        self.assertTrue(widget.trait_metadata("feature_tooltip", "sync"))
        # ipywidgets' own `tooltip` trait is a string, which the tooltip must not take the place of.
        self.assertIsNone(widget.tooltip)

    def test_a_tooltip_on_a_table_no_data_source_loads_warns_that_it_shows_nothing(self) -> None:
        widget = ak.create_widget(_spec())
        with self.assertWarnsRegex(UserWarning, "'zones', which no data source loads"):
            widget.feature_tooltip = {"zones": {"name": "Name"}}

    def test_a_tooltip_on_a_table_loaded_by_url_or_as_geoparquet_does_not_warn(self) -> None:
        import warnings
        zones = ak.GeoJSON("zones", url="https://example.org/zones.geojson")
        frames = ak.GeoParquet("frames", url="https://example.org/frames.parquet")
        spec = ak.Spec(data=[zones, frames], views=[ak.Map(layers=[ak.Layer(zones), ak.Layer(frames)])])
        widget = ak.create_widget(spec)
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            widget.feature_tooltip = {"zones": {"name": "Name"}, "frames": {"frame_id": "Frame"}}

    def test_a_tooltip_on_an_inline_table_does_not_warn(self) -> None:
        widget = ak.create_widget(_spec())
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            widget.feature_tooltip = {"parcels": {"name": "Name"}}

    def test_changing_feature_tooltip_does_not_touch_the_spec(self) -> None:
        widget = ak.create_widget(_spec())
        before = widget.spec
        widget.feature_tooltip = {"parcels": {"name": "Name"}}
        self.assertIs(widget.spec, before)


if __name__ == "__main__":
    unittest.main()
