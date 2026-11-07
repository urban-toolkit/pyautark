from __future__ import annotations

import unittest

import autark as ak


def _spec(**map_kwargs) -> ak.Spec:
    feature = {
        "type": "Feature",
        "properties": {},
        "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [0, 1], [1, 1], [0, 0]]]},
    }
    source = ak.GeoJSON("parcels", values={"type": "FeatureCollection", "features": [feature]}, layer_type="polygons")
    return ak.Spec(data=[source], views=[ak.Map(layers=[ak.Layer(source, id="Parcels")], **map_kwargs)])


class BasemapTest(unittest.TestCase):
    def test_a_preset_name_is_enough(self) -> None:
        out = _spec(basemap="esriWorldImagery").to_dict()
        self.assertEqual(out["map"]["basemap"], {"source": "esriWorldImagery"})

    def test_options_are_written(self) -> None:
        out = _spec(basemap=ak.Basemap("cartoLight", opacity=0.5, title="Streets")).to_dict()
        self.assertEqual(out["map"]["basemap"], {"source": "cartoLight", "opacity": 0.5, "title": "Streets"})

    def test_a_source_of_your_own(self) -> None:
        source = {"urlTemplate": "https://tiles.example/{z}/{x}/{y}.png", "attribution": "Example", "maxZoom": 18}
        out = _spec(basemap=ak.Basemap(source)).to_dict()
        self.assertEqual(out["map"]["basemap"]["source"], source)

    def test_no_basemap_writes_none(self) -> None:
        self.assertNotIn("basemap", _spec().to_dict()["map"])

    def test_bad_input_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            ak.Basemap("googleSatellite")
        with self.assertRaises(ValueError):
            ak.Basemap(opacity=1.5)
        with self.assertRaises(ValueError):
            ak.Basemap({"urlTemplate": "https://tiles.example/{z}/{x}/{y}.png"})

    def test_the_spec_validates_against_the_schema(self) -> None:
        try:
            import jsonschema  # noqa: F401
        except ImportError:
            self.skipTest("jsonschema is not installed")
        _spec(basemap=ak.Basemap("esriWorldImagery", opacity=0.8, title="Imagery")).validate()


if __name__ == "__main__":
    unittest.main()
