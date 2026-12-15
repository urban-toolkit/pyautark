from __future__ import annotations

import datetime as dt
import unittest

import pyautark as ak


def _frames() -> ak.GeoParquet:
    return ak.GeoParquet("frames", url="https://example.org/frames.parquet")


class LayerFiltersTest(unittest.TestCase):
    def test_each_where_adds_a_condition(self) -> None:
        out = ak.Layer(_frames()).where("heading_deg", min=0, max=90).where("camera_slot", one_of=[3]).to_dict()
        self.assertEqual(out["filter"], [
            {"column": "heading_deg", "min": 0, "max": 90},
            {"column": "camera_slot", "oneOf": [3]},
        ])

    def test_a_layer_without_conditions_has_no_filter(self) -> None:
        self.assertNotIn("filter", ak.Layer(_frames()).to_dict())

    def test_times_become_iso_text(self) -> None:
        start = dt.datetime(2016, 6, 28, 14, tzinfo=dt.timezone.utc)
        out = ak.filter("captured_at", min=start, max=dt.date(2016, 6, 29))
        self.assertEqual(out, {"column": "captured_at", "min": "2016-06-28T14:00:00+00:00", "max": "2016-06-29"})

    def test_numpy_and_pandas_values(self) -> None:
        try:
            import numpy as np
            import pandas as pd
        except ImportError:
            self.skipTest("numpy and pandas not installed")
        out = ak.filter("x", min=np.float64(1.5), one_of=[np.int64(3)], max=pd.Timestamp("2016-06-28T14:00:00Z"))
        self.assertEqual(out, {"column": "x", "min": 1.5, "max": "2016-06-28T14:00:00+00:00", "oneOf": [3]})

    def test_refuses_a_filter_without_a_condition_and_a_value_of_another_kind(self) -> None:
        with self.assertRaises(ValueError):
            ak.filter("x")
        with self.assertRaises(TypeError):
            ak.filter("x", min=[1])

    def test_the_spec_validates_against_the_schema(self) -> None:
        source = _frames()
        layer = ak.Layer(source).where("captured_at", min="2016-06-28T14:00:00Z")
        try:
            ak.Spec(data=[source], views=[ak.Map(layers=[layer])]).validate()
        except ImportError:
            self.skipTest("jsonschema not installed")


class WidgetFiltersTest(unittest.TestCase):
    def setUp(self) -> None:
        try:
            import anywidget  # noqa: F401
        except ImportError:
            self.skipTest("anywidget not installed")

    def test_filters_is_synced_and_starts_empty(self) -> None:
        source = _frames()
        widget = ak.create_widget(ak.Spec(data=[source], views=[ak.Map(layers=[ak.Layer(source)])]))
        self.assertEqual(widget.filters, {})
        widget.filters = {"frames": [ak.filter("camera_slot", one_of=[3])]}
        self.assertTrue(widget.trait_metadata("filters", "sync"))
        self.assertEqual(widget.filters["frames"][0]["oneOf"], [3])


if __name__ == "__main__":
    unittest.main()
