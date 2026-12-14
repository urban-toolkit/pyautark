from __future__ import annotations

import json
import unittest
import warnings

import pyautark as ak


def points_source() -> ak.GeoJSON:
    return ak.GeoJSON(
        "points",
        values={
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"id": 1, "name": "A", "value": 10},
                    "geometry": {"type": "Point", "coordinates": [0, 0]},
                }
            ],
        },
        layer_type="points",
    )


class DataSourceTests(unittest.TestCase):
    def test_sources_require_url_or_values(self) -> None:
        with self.assertRaisesRegex(ValueError, "exactly one"):
            ak.GeoJSON("bad")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            ak.CSV("bad", url="a.csv", values=[["x"]])
        with self.assertRaisesRegex(ValueError, "exactly one"):
            ak.JSON("bad")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            ak.JSON("bad", url="a.json", values=[{"id": 1}])

    def test_geojson(self) -> None:
        self.assertEqual(
            ak.GeoJSON("n", url="n.geojson", layer_type="parks", coordinate_format="EPSG:3395").to_dict(),
            {
                "type": "geojson",
                "outputTableName": "n",
                "geojsonFileUrl": "n.geojson",
                "layerType": "parks",
                "coordinateFormat": "EPSG:3395",
            },
        )

    def test_csv_with_latlng_and_wkt(self) -> None:
        self.assertEqual(
            ak.CSV("t", url="t.csv", delimiter=";", geometry=ak.latlng("lat", "lon", "EPSG:4326")).to_dict(),
            {
                "type": "csv",
                "outputTableName": "t",
                "csvFileUrl": "t.csv",
                "delimiter": ";",
                "geometryColumns": {"latColumnName": "lat", "longColumnName": "lon", "coordinateFormat": "EPSG:4326"},
            },
        )
        self.assertEqual(
            ak.CSV("t", values=[["wkt"], ["POINT(0 0)"]], geometry=ak.wkt("wkt")).to_dict()["geometryColumns"],
            {"wktColumnName": "wkt"},
        )

    def test_json_wraps_a_single_object(self) -> None:
        self.assertEqual(
            ak.JSON("e", values={"id": 1}).to_dict(),
            {"type": "json", "outputTableName": "e", "jsonObject": [{"id": 1}]},
        )
        self.assertEqual(
            ak.JSON("e", url="e.json").to_dict(), {"type": "json", "outputTableName": "e", "jsonFileUrl": "e.json"}
        )

    def test_geotiff(self) -> None:
        self.assertEqual(
            ak.GeoTIFF("lst", url="lst.tif", coordinate_format="EPSG:4326", max_pixels=5000, resample_method="nearest").to_dict(),
            {
                "type": "geotiff",
                "outputTableName": "lst",
                "geotiffFileUrl": "lst.tif",
                "coordinateFormat": "EPSG:4326",
                "maxRasterCells": 5000,
                "resampleMethod": "nearest",
            },
        )

    def test_osm_by_area_and_by_box(self) -> None:
        osm = ak.OSM(
            "nyc",
            area="Battery Park City",
            geocode_area="New York",
            areas=["Battery Park City", "Financial District"],
            layers=["buildings", "roads"],
        )
        self.assertEqual(osm.layer_source("roads"), "nyc_roads")
        self.assertEqual(
            osm.to_dict(),
            {
                "type": "osm",
                "outputTableName": "nyc",
                "queryArea": {"geocodeArea": "New York", "areas": ["Battery Park City", "Financial District"]},
                "autoLoadLayers": {"layers": ["buildings", "roads"]},
            },
        )
        self.assertEqual(
            ak.OSM("box", bbox=(-74.01, 40.70, -74.00, 40.71), layers=["roads"], source="pbf", pbf_file_url="a.pbf").to_dict(),
            {
                "type": "osm",
                "outputTableName": "box",
                "queryArea": {"bbox": [-74.01, 40.70, -74.0, 40.71]},
                "autoLoadLayers": {"layers": ["roads"]},
                "pbfFileUrl": "a.pbf",
            },
        )
        with self.assertRaisesRegex(ValueError, "either bbox or area"):
            ak.OSM("x", area="A", bbox=(0, 0, 1, 1), layers=["roads"])
        with self.assertRaisesRegex(ValueError, "area or bbox"):
            ak.OSM("x", layers=["roads"])


class TransformTests(unittest.TestCase):
    def test_spatial_join(self) -> None:
        join = ak.SpatialJoin(
            root="neighborhoods",
            join=points_source(),
            near=ak.Near(100, use_centroid=False),
            group_by=[ak.count(), ak.avg("value", normalize=True)],
        )
        self.assertEqual(
            join.to_dict(),
            {
                "type": "join",
                "dataRef": "neighborhoods",
                "joinDataRef": "points",
                "near": {"distance": 100, "useCentroid": False},
                "groupBy": [
                    {"column": "*", "aggregateFn": "count"},
                    {"column": "value", "aggregateFn": "avg", "normalize": True},
                ],
            },
        )

    def test_heatmap(self) -> None:
        heatmap = ak.Heatmap(
            points_source(),
            output="heat",
            near=ak.Near(250, use_centroid=True),
            grid=ak.HeatmapGrid(rows=32, columns=24),
            group_by=[ak.count("*")],
        )
        self.assertEqual(
            heatmap.to_dict(),
            {
                "type": "heatmap",
                "outputTableName": "heat",
                "joinDataRef": "points",
                "near": {"distance": 250, "useCentroid": True},
                "grid": {"rows": 32, "columns": 24},
                "groupBy": [{"column": "*", "aggregateFn": "count"}],
            },
        )
        grid = ak.HeatmapGrid(rows=2, columns=2)
        with self.assertRaisesRegex(ValueError, "does not support collect"):
            ak.Heatmap("p", output="h", near=ak.Near(1), grid=grid, group_by=[ak.collect("name")])
        normalized = ak.Heatmap("p", output="h", near=ak.Near(1), grid=grid, group_by=[ak.count(normalize=True)])
        self.assertEqual(normalized.to_dict()["groupBy"], [{"column": "*", "aggregateFn": "count", "normalize": True}])

    def test_gpgpu_in_place_and_into_a_new_table(self) -> None:
        in_place = ak.Compute.gpgpu(
            "points", variable_mapping={"v": "value"}, wgsl_body="return v;", result_field="score"
        )
        self.assertEqual(
            in_place.to_dict(),
            {"dataRef": "points", "attributes": {"v": "value"}, "wgslFunction": "return v;", "outputColumnName": "score"},
        )
        self.assertIsNone(in_place.output)

        new_table = ak.Compute.gpgpu(
            "points",
            output="scored",
            layer_type="points",
            variable_mapping={"v": "value"},
            uniforms={"k": 2},
            wgsl_body=["let a = v * k;", "return a;"],
            output_columns=["a", "b"],
        )
        self.assertEqual(
            new_table.to_dict(),
            {
                "dataRef": "points",
                "attributes": {"v": "value"},
                "wgslFunction": ["let a = v * k;", "return a;"],
                "outputTableName": "scored",
                "layerType": "points",
                "uniforms": {"k": 2},
                "outputColumns": ["a", "b"],
            },
        )
        self.assertEqual(new_table.output, "scored")
        # Naming the source as the output is the same as writing in place.
        self.assertIsNone(ak.Compute.gpgpu("points", output="points", variable_mapping={"v": "v"}, wgsl_body="return v;", result_field="r").output)

    def test_gpgpu_validation(self) -> None:
        with self.assertRaisesRegex(ValueError, "exactly one"):
            ak.Compute.gpgpu("p", variable_mapping={"v": "v"}, wgsl_body="return v;")
        with self.assertRaisesRegex(ValueError, "at least one variable"):
            ak.Compute.gpgpu("p", variable_mapping={}, wgsl_body="return 1.0;", result_field="r")

    def test_render(self) -> None:
        render = ak.Compute.render(
            output="visibility",
            layers=[{"id": "b", "source": "buildings", "type": "buildings", "objectIdProperty": "id"}],
            viewpoints={"source": "points", "sampling": {"directions": 8}},
            aggregation={"type": "classes", "includeBackground": False},
            tile_size=64,
        )
        self.assertEqual(
            render.to_dict(),
            {
                "type": "render",
                "outputTableName": "visibility",
                "layers": [{"id": "b", "dataRef": "buildings", "type": "buildings", "objectIdProperty": "id"}],
                "viewpoints": {"dataRef": "points", "sampling": {"directions": 8}},
                "aggregation": {"type": "classes", "includeBackground": False},
                "tileSize": 64,
            },
        )
        self.assertEqual(render.inputs(), ["buildings", "points"])
        with self.assertRaisesRegex(ValueError, "multiple of 8"):
            ak.Compute.render(
                output="x",
                layers=[{"id": "p", "source": "p", "type": "points"}],
                viewpoints={"source": "p"},
                aggregation={"type": "objects"},
                tile_size=10,
            )


class ViewTests(unittest.TestCase):
    def test_layer_encoding_and_style(self) -> None:
        layer = (
            ak.Layer("neighborhoods", id="hoods")
            .encode(color=ak.field("properties.sjoin.count.trees", ak.Scale(type="quantile", scheme="greens")))
            .style(opacity=0.8, strokeColor="#333333", width=2)
        )
        self.assertEqual(
            layer.to_dict(),
            {
                "dataRef": "neighborhoods",
                "title": "hoods",
                "getFnv": "sjoin.count.trees",
                "isColorMap": True,
                "colorMapInterpolator": "interpolateGreens",
                "normalization": {"mode": "percentile"},
                "opacity": 0.8,
                "stroke": "#333333",
                "width": 2,
            },
        )
        self.assertEqual(ak.Layer("p").style(color="#00ff00").to_dict(), {"dataRef": "p", "color": "#00ff00"})

    def test_what_the_grammar_cannot_draw_is_reported(self) -> None:
        with self.assertWarnsRegex(UserWarning, "strokeWidth.*dropped"):
            ak.Layer("p").style(strokeWidth=3).to_dict()
        self.assertEqual(ak.Layer("p").style(size=30).to_dict(), {"dataRef": "p", "pointSize": 30})
        with self.assertWarnsRegex(UserWarning, "not '#rrggbb'"):
            ak.Layer("p").style(color="red").to_dict()

    def test_map_with_camera(self) -> None:
        view = ak.Map(layers=[ak.Layer("a")], name="main", camera=ak.Camera(zoom=12, pitch=45), style="dark")
        self.assertEqual(
            view.to_dict(),
            {"layerRefs": [{"dataRef": "a"}], "id": "main", "style": "dark", "camera": {"pitch": 45, "zoom": 12}},
        )

    def test_plots(self) -> None:
        brush = ak.interval("brush", fields=["id"])
        scatter = ak.Scatterplot("points", x="id", y="value", color=ak.field("name"), selection=brush)
        table = ak.Table("points", columns=["id", ak.field("name")], sort={"column": "id", "direction": "desc"})
        histogram = ak.Histogram("points", x="value", bins=10, name="hist", width=400, height=300)
        self.assertEqual(
            scatter.to_dict(),
            {
                "dataRef": "points",
                "mark": "scatter",
                "axis": ["id", "value"],
                "id": "brush",
                "events": ["brush"],
                "selectFields": ["id"],
                "color": "name",
            },
        )
        self.assertEqual(
            table.to_dict(),
            {
                "dataRef": "points",
                "mark": "table",
                "axis": ["id", "name"],
                "events": ["click"],
                "transform": {"preset": "sort", "options": {"column": "id", "direction": "desc"}},
            },
        )
        self.assertEqual(
            histogram.to_dict(),
            {
                "dataRef": "points",
                "mark": "bar",
                "axis": ["value", "@transform"],
                "width": 400,
                "height": 300,
                "id": "hist",
                "events": ["brushX"],
                "transform": {"preset": "binning-1d", "options": {"bins": 10}},
            },
        )
        with self.assertRaisesRegex(ValueError, "at least one column"):
            ak.Table("points", columns=[])

    def test_other_plots(self) -> None:
        self.assertEqual(
            ak.Barchart("n", x="name", y="area", title="Areas", margins={"left": 60, "right": 20, "top": 50, "bottom": 200}).to_dict(),
            {
                "dataRef": "n",
                "mark": "bar",
                "axis": ["name", "area"],
                "events": ["click"],
                "title": "Areas",
                "margins": {"left": 60, "right": 20, "top": 50, "bottom": 200},
            },
        )
        brush = ak.interval("pc")
        self.assertEqual(
            ak.ParallelCoordinates("n", ["a", "b", "c"], selection=brush).to_dict(),
            {"dataRef": "n", "mark": "parallel-coordinates", "axis": ["a", "b", "c"], "id": "pc", "events": ["brushY"]},
        )
        self.assertEqual(
            ak.Heatmatrix("n", "area", "use", bins_x=5, reducer="avg", value="v").to_dict(),
            {
                "dataRef": "n",
                "mark": "heatmatrix",
                "axis": ["area", "use"],
                "events": ["click"],
                "color": "@transform",
                "transform": {"preset": "binning-2d", "options": {"binsX": 5, "reducer": "avg", "value": "v"}},
            },
        )
        self.assertEqual(
            ak.EventSeries("roads", "sjoin.collect.noise", timestamp="date", resolution="day", reducer="count").to_dict(),
            {
                "dataRef": "roads",
                "mark": "linechart",
                "axis": ["sjoin.collect.noise", "@transform"],
                "events": ["brushX"],
                "transform": {"preset": "binning-events", "options": {"timestamp": "date", "resolution": "day", "reducer": "count"}},
            },
        )
        self.assertEqual(
            ak.Timeseries("n", "series").to_dict()["transform"], {"preset": "reduce-series"}
        )
        with self.assertRaisesRegex(ValueError, "at least two columns"):
            ak.ParallelCoordinates("n", ["a"])


class SpecTests(unittest.TestCase):
    def test_sections_and_single_views_collapse(self) -> None:
        points = points_source()
        spec = ak.Spec(
            data=[points],
            transforms=[
                ak.Heatmap(points, output="heat", near=ak.Near(10), grid={"rows": 2, "columns": 2}),
                ak.Compute.gpgpu(points, variable_mapping={"v": "value"}, wgsl_body="return v;", result_field="r"),
            ],
            views=[ak.Map([ak.Layer(points)]), ak.Table(points, columns=["id"])],
            layout=ak.Layout(type="grid", columns=2, gap=8),
            metadata=ak.Metadata(title="T"),
        )
        out = spec.to_dict()
        self.assertEqual([d["type"] for d in out["data"]], ["geojson", "heatmap"])
        self.assertEqual(len(out["compute"]), 1)
        self.assertEqual(out["map"], {"layerRefs": [{"dataRef": "points"}]})
        self.assertEqual(out["plot"]["mark"], "table")
        self.assertEqual(out["layout"], {"type": "grid", "columns": 2, "gap": 8})
        self.assertNotIn("metadata", out)
        self.assertEqual(spec.title, "T")
        json.dumps(out)

    def test_two_maps_and_two_plots_are_lists(self) -> None:
        out = ak.Spec(
            views=[ak.Map([ak.Layer("a")]), ak.Map([ak.Layer("b")]), ak.Table("a", columns=["x"]), ak.Table("b", columns=["x"])]
        ).to_dict()
        self.assertEqual(len(out["map"]), 2)
        self.assertEqual(len(out["plot"]), 2)

    def test_two_plots_of_one_table_need_names(self) -> None:
        with self.assertRaisesRegex(ValueError, "have no name"):
            ak.Spec(views=[ak.Table("a", columns=["x"]), ak.Histogram("a", x="x")]).to_dict()
        with self.assertRaisesRegex(ValueError, "also the table"):
            ak.Spec(views=[ak.Table("a", columns=["x"]), ak.Histogram("b", x="x", name="a")]).to_dict()
        out = ak.Spec(views=[ak.Table("a", columns=["x"], name="t"), ak.Histogram("a", x="x", name="h")]).to_dict()
        self.assertEqual([p["id"] for p in out["plot"]], ["t", "h"])

    def test_workspaces_reach_every_part_of_the_spec(self) -> None:
        osm = ak.OSM("osm", bbox=(0, 0, 1, 1), layers=["roads"], workspace="west")
        out = ak.Spec(
            data=[osm, ak.CSV("c", url="c.csv", workspace="west")],
            transforms=[
                ak.SpatialJoin(root="osm_roads", join="c", workspace="west"),
                ak.Compute.gpgpu("osm_roads", variable_mapping={"a": "a"}, wgsl_body="return a;", result_field="r", workspace="west"),
            ],
            views=[ak.Map([ak.Layer("osm_roads")], workspace="west"), ak.Table("osm_roads", columns=["a"], workspace="west")],
        ).to_dict()
        self.assertEqual(out["data"][0]["workspace"], "west")
        self.assertEqual(out["data"][1]["workspace"], "west")
        self.assertEqual(out["data"][2]["workspace"], "west")  # the join
        self.assertEqual(out["compute"][0]["workspace"], "west")
        self.assertEqual(out["map"]["workspace"], "west")
        self.assertEqual(out["plot"]["workspace"], "west")
        self.assertNotIn("workspace", ak.GeoJSON("g", url="g.json").to_dict())

    def test_a_join_cannot_read_a_compute_output(self) -> None:
        spec = ak.Spec(
            transforms=[
                ak.Compute.gpgpu("a", output="b", variable_mapping={"v": "v"}, wgsl_body="return v;", result_field="r"),
                ak.SpatialJoin(root="b", join="c"),
            ],
            views=[ak.Map([ak.Layer("b")])],
        )
        with self.assertRaisesRegex(ValueError, "runs before the passes; give it after='compute'"):
            spec.to_dict()

    def test_links_resolve_to_plot_and_map_ids(self) -> None:
        brush = ak.interval("brush")
        spec = ak.Spec(
            views=[
                ak.Map([ak.Layer("hoods", id="hoods_layer")]),
                ak.Map([ak.Layer("other")], name="second"),
                ak.Histogram("hoods", x="v", selection=brush),
            ],
            links=[ak.Link(brush, target="hoods_layer")],
        )
        out = spec.to_dict()
        self.assertEqual(out["links"], [{"source": "brush", "target": "map1", "layer": "hoods_layer"}])
        self.assertEqual([m["id"] for m in out["map"]], ["map1", "second"])
        self.assertEqual(out["plot"]["id"], "brush")

    def test_bad_links_are_refused(self) -> None:
        brush = ak.interval("brush")
        views = [ak.Map([ak.Layer("a", id="la")]), ak.Histogram("a", x="v", selection=brush)]
        with self.assertRaisesRegex(ValueError, "layer 'nope'"):
            ak.Spec(views=views, links=[ak.Link(brush, target="nope")]).to_dict()
        with self.assertRaisesRegex(ValueError, "selection 'other'"):
            ak.Spec(views=views, links=[ak.Link("other", target="la")]).to_dict()
        with self.assertRaisesRegex(NotImplementedError, "filter"):
            ak.Spec(views=views, links=[ak.Link(brush, target="la", action="filter")]).to_dict()

    def test_examples_build_without_warnings(self) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("error")
            ak.Spec(views=[ak.Map([ak.Layer("a")])]).to_dict()


if __name__ == "__main__":
    unittest.main()
