"""GeoParquet sources: the spec entry they write, and the file ``from_geopandas`` sends."""

from __future__ import annotations

import base64
import json
import unittest

import pyautark as ak
from pyautark.data import PARQUET_MEDIA_TYPE

try:
    import geopandas
    import pyarrow.parquet as pq
    from shapely.geometry import Point
except ModuleNotFoundError:  # pragma: no cover - optional
    geopandas = None


def _file_of(entry: dict) -> bytes:
    prefix = f"data:{PARQUET_MEDIA_TYPE};base64,"
    url = entry["geoparquetFileUrl"]
    assert url.startswith(prefix), url[:60]
    return base64.b64decode(url[len(prefix):])


class GeoParquetSpecTests(unittest.TestCase):
    def test_a_url_source_writes_its_fields(self) -> None:
        source = ak.GeoParquet(
            "frames", url="frames.parquet", coordinate_format="EPSG:2263", geometry_column="loc",
            columns=("heading_deg",), workspace="w",
        )
        self.assertEqual(source.to_dict(), {
            "type": "geoparquet", "outputTableName": "frames", "geoparquetFileUrl": "frames.parquet",
            "coordinateFormat": "EPSG:2263", "geometryColumn": "loc", "columns": ["heading_deg"], "workspace": "w",
        })

    def test_inline_bytes_become_a_data_url_and_the_spec_stays_json(self) -> None:
        entry = ak.GeoParquet("frames", values=b"PAR1\x00\xffPAR1").to_dict()
        self.assertEqual(_file_of(entry), b"PAR1\x00\xffPAR1")
        json.dumps(entry)

    def test_points_from_coordinate_columns(self) -> None:
        entry = ak.GeoParquet("f", url="f.parquet", geometry=ak.latlng("lat", "lon", "EPSG:4326")).to_dict()
        self.assertEqual(entry["geometryColumns"], {"latColumnName": "lat", "longColumnName": "lon", "coordinateFormat": "EPSG:4326"})

    def test_refuses_both_or_neither_source_and_two_geometries(self) -> None:
        with self.assertRaises(ValueError):
            ak.GeoParquet("f")
        with self.assertRaises(ValueError):
            ak.GeoParquet("f", url="f.parquet", values=b"x")
        with self.assertRaises(ValueError):
            ak.GeoParquet("f", url="f.parquet", geometry_column="wkb", geometry=ak.latlng("lat", "lon"))
        with self.assertRaises(TypeError):
            ak.GeoParquet("f", url="f.parquet", geometry=ak.wkt("w"))  # type: ignore[arg-type]

    def test_refuses_a_non_geodataframe(self) -> None:
        with self.assertRaises(TypeError):
            ak.GeoParquet.from_geopandas("f", {"a": 1})


@unittest.skipIf(geopandas is None, "geopandas and pyarrow not installed")
class FromGeopandasTests(unittest.TestCase):
    def frame(self, crs: str | None = "EPSG:2263"):
        return geopandas.GeoDataFrame(
            {"frame_id": ["b", "a", "c"], "heading_deg": [10.0, 95.5, 270.0], "camera_slot": [3, 4, 4]},
            geometry=[Point(987000, 205000), Point(987100, 205050), Point(985000, 205400)],
            crs=crs, index=[7, 3, 9],
        )

    def read(self, source):
        import io
        return geopandas.read_parquet(io.BytesIO(_file_of(source.to_dict())))

    def test_sends_the_frame_in_its_own_crs_in_row_order_without_the_index(self) -> None:
        gdf = self.frame()
        back = self.read(ak.GeoParquet.from_geopandas("frames", gdf))
        self.assertEqual(back.crs.to_epsg(), 2263)
        self.assertEqual(list(back.columns), ["frame_id", "heading_deg", "camera_slot", "geometry"])
        self.assertEqual(list(back["frame_id"]), ["b", "a", "c"])
        self.assertTrue(back.geometry.geom_equals(gdf.geometry.reset_index(drop=True)).all())

    def test_keeps_only_the_columns_asked_for_in_order(self) -> None:
        import io
        source = ak.GeoParquet.from_geopandas("frames", self.frame(), columns=["heading_deg", "frame_id"])
        self.assertEqual(pq.read_schema(io.BytesIO(_file_of(source.to_dict()))).names, ["heading_deg", "frame_id", "geometry"])
        with self.assertRaises(KeyError):
            ak.GeoParquet.from_geopandas("frames", self.frame(), columns=["nope"])
        with self.assertRaises(KeyError):
            ak.GeoParquet.from_geopandas("frames", self.frame(), columns=["geometry"])

    def test_refuses_a_frame_without_a_crs(self) -> None:
        with self.assertRaisesRegex(ValueError, "set_crs"):
            ak.GeoParquet.from_geopandas("frames", self.frame(crs=None))


if __name__ == "__main__":
    unittest.main()
