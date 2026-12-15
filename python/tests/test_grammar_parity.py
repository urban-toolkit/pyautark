"""What autk-grammar 5.7.0 runs and pyautark 0.2.0 did not expose: workspaces, sql/update/drop, sources after compute,
terrain, camera center and motion, map and layer options, and the plot options. Each spec is checked against the
packaged schema as well as for its exact UrbanSpec."""

from __future__ import annotations

import unittest
import warnings

import pyautark as ak

try:
    import jsonschema  # noqa: F401
except ModuleNotFoundError:  # pragma: no cover - the validation extra is optional
    jsonschema = None


def points() -> ak.GeoJSON:
    return ak.GeoJSON(
        "pts",
        values={
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "properties": {"v": 1, "kind": "a"}, "geometry": {"type": "Point", "coordinates": [0, 0]}},
            ],
        },
        layer_type="points",
    )


class Validated(unittest.TestCase):
    def build(self, spec: ak.Spec) -> dict:
        with warnings.catch_warnings():
            warnings.simplefilter("error")  # nothing new may be dropped with a warning
            out = spec.to_dict()
        if jsonschema is not None:
            spec.validate()
        return out


class WorkspaceTests(Validated):
    def test_workspaces(self) -> None:
        spec = ak.Spec(
            data=[points()],
            views=[ak.Map([ak.Layer("pts")])],
            workspaces=[ak.Workspace("EPSG:4326", 1e-7), ak.Workspace("EPSG:3857", 0.01, name="web")],
        )
        self.assertEqual(
            self.build(spec)["workspaces"],
            [
                {"coordinateFormat": "EPSG:4326", "precisionGrid": 1e-7},
                {"coordinateFormat": "EPSG:3857", "precisionGrid": 0.01, "name": "web"},
            ],
        )

    def test_workspace_refusals(self) -> None:
        with self.assertRaisesRegex(ValueError, "greater than 0"):
            ak.Workspace("EPSG:4326", 0)
        with self.assertRaisesRegex(ValueError, "the default workspace"):
            ak.Spec(data=[points()], workspaces=[ak.Workspace("EPSG:4326", 1), ak.Workspace("EPSG:3857", 1)])

    def test_a_spec_without_views(self) -> None:
        out = self.build(ak.Spec(data=[points()]))
        self.assertNotIn("map", out)
        with self.assertRaisesRegex(ValueError, "at least one view, or data"):
            ak.Spec()


class SourceTests(Validated):
    def test_sql_update_drop(self) -> None:
        spec = ak.Spec(
            data=[points()],
            transforms=[
                ak.Sql("big", "SELECT * FROM pts WHERE v > 0", layer_type="points"),
                ak.Update("pts", "update", rows=[{"v": 2}], id_column="v"),
                ak.Update("big", "replace", features={"type": "FeatureCollection", "features": [
                    {"type": "Feature", "properties": {}, "geometry": {"type": "Point", "coordinates": [1, 1]}},
                ]}),
                ak.Drop("pts"),
            ],
            views=[ak.Map([ak.Layer("big")])],
        )
        data = self.build(spec)["data"]
        self.assertEqual(
            data[1:],
            [
                {"type": "sql", "outputTableName": "big", "query": "SELECT * FROM pts WHERE v > 0", "layerType": "points"},
                {"type": "update", "dataRef": "pts", "strategy": "update", "jsonObject": [{"v": 2}], "idColumn": "v"},
                {"type": "update", "dataRef": "big", "strategy": "replace", "geojsonObject": {
                    "type": "FeatureCollection",
                    "features": [{"type": "Feature", "properties": {}, "geometry": {"type": "Point", "coordinates": [1, 1]}}],
                }},
                {"type": "drop", "dataRef": "pts"},
            ],
        )

    def test_sql_and_update_refusals(self) -> None:
        with self.assertRaisesRegex(ValueError, "'delete'"):
            ak.Sql("t", "DELETE FROM pts")
        with self.assertRaisesRegex(ValueError, "needs id_column"):
            ak.Update("t", "update", rows=[{"a": 1}])
        with self.assertRaisesRegex(ValueError, "takes no id_column"):
            ak.Update("t", "replace", rows=[{"a": 1}], id_column="a")
        with self.assertRaisesRegex(ValueError, "exactly one"):
            ak.Update("t", "replace")
        with self.assertRaisesRegex(ValueError, "after must be 'compute'"):
            ak.Drop("t", after="load").to_dict()  # type: ignore[arg-type]

    def test_update_rows_from_a_dataframe(self) -> None:
        class Frame:
            def to_dict(self, orient: str) -> list[dict]:
                assert orient == "records"
                return [{"month": 1, "n": float("nan")}]

        self.assertEqual(ak.Update("t", "replace", rows=Frame()).to_dict()["jsonObject"], [{"month": 1, "n": None}])

    def test_after_compute_needs_write_back(self) -> None:
        def spec(write_back: bool | None, after: str | None) -> ak.Spec:
            return ak.Spec(
                data=[points()],
                transforms=[
                    ak.Compute.gpgpu("pts", output="scored", variable_mapping={"x": "v"}, wgsl_body="return x;",
                                     result_field="s", write_back=write_back),
                    ak.Sql("top", "SELECT * FROM scored", after=after),  # type: ignore[arg-type]
                    ak.SpatialJoin("scored", "pts", after=after),  # type: ignore[arg-type]
                ],
                views=[ak.Map([ak.Layer("pts")])],
            )

        out = self.build(spec(True, "compute"))
        self.assertTrue(out["compute"][0]["writeBack"])
        self.assertEqual([item.get("after") for item in out["data"][1:]], ["compute", "compute"])
        with self.assertRaisesRegex(ValueError, "without write_back=True"):
            spec(None, "compute").to_dict()
        with self.assertRaisesRegex(ValueError, "give it after='compute'"):
            spec(True, None).to_dict()

    def test_heatmap_smoothing(self) -> None:
        def heat(**kwargs):
            return ak.Heatmap("pts", output="h", near=ak.Near(10), grid=ak.HeatmapGrid(4, 4), **kwargs)

        self.assertNotIn("smoothingSigma", heat().to_dict())
        for sigma in (0, 1.5, 32):
            with self.subTest(sigma=sigma):
                spec = ak.Spec(data=[points()], transforms=[heat(smoothing_sigma=sigma)])
                self.assertEqual(self.build(spec)["data"][-1]["smoothingSigma"], sigma)
        for sigma in (-0.01, 32.01, True, False, "1", float("nan"), float("inf")):
            with self.subTest(sigma=sigma), self.assertRaisesRegex(ValueError, "smoothing_sigma"):
                heat(smoothing_sigma=sigma)

    def test_heatmap_after_compute_and_normalize(self) -> None:
        heatmap = ak.Heatmap("pts", output="h", near=ak.Near(10), grid=ak.HeatmapGrid(4, 4),
                             group_by=[ak.count(normalize=True)], after="compute")
        out = heatmap.to_dict()
        self.assertEqual(out["after"], "compute")
        self.assertTrue(out["groupBy"][0]["normalize"])

    def test_windows_and_clusters_passes(self) -> None:
        spec = ak.Spec(
            data=[points()],
            transforms=[
                ak.Compute.windows("pts", output="windows", floors=3, write_back=True),
                ak.Compute.clusters("pts", result_field="cluster", output="clustered", layer_type="points"),
            ],
            views=[ak.Map([ak.Layer("pts")])],
        )
        self.assertEqual(
            self.build(spec)["compute"],
            [
                {"type": "windows", "dataRef": "pts", "floors": 3, "outputTableName": "windows", "writeBack": True},
                {"type": "clusters", "dataRef": "pts", "outputColumnName": "cluster", "outputTableName": "clustered",
                 "layerType": "points"},
            ],
        )

    def test_osm_tag_sets(self) -> None:
        osm = ak.OSM("nyc", layers=["roads"], bbox=(-74.01, 40.70, -74.00, 40.71), force_refresh=True,
                     tag_sets=[ak.TagSet("cafes", "points", ["amenity=cafe", ("shop", "coffee"), "cuisine"])])
        out = osm.to_dict()
        self.assertEqual(out["tagSets"], [{"name": "cafes", "type": "points", "tags": [
            {"key": "amenity", "value": "cafe"}, {"key": "shop", "value": "coffee"}, {"key": "cuisine"},
        ]}])
        self.assertTrue(out["forceRefresh"])
        self.assertEqual(osm.tag_set_source("cafes"), "nyc_cafes_points")
        self.build(ak.Spec(data=[osm]))
        # Tag sets alone, without the default layers.
        self.assertNotIn("autoLoadLayers", ak.OSM("o", layers=[], bbox=(0, 0, 1, 1),
                                                   tag_sets=[ak.TagSet("t", "points", ["amenity"])]).to_dict())

    def test_pbf_tag_sets(self) -> None:
        for layers in ([], ["roads"]):
            osm = ak.OSM("o", layers=layers, bbox=(0, 0, 1, 1), source="pbf", pbf_file_url="x.pbf",
                         tag_sets=[ak.TagSet("cafes", "points", ["amenity=cafe"])])
            source = self.build(ak.Spec(data=[osm]))["data"][0]
            self.assertEqual(source["pbfFileUrl"], "x.pbf")
            self.assertEqual(source["tagSets"][0]["tags"], [{"key": "amenity", "value": "cafe"}])
            self.assertEqual(osm.tag_set_source("cafes"), "o_cafes_points")

    def test_osm_tag_set_refusals(self) -> None:
        tag_set = ak.TagSet("cafes", "points", ["amenity=cafe"])
        with self.assertRaisesRegex(ValueError, "share a name"):
            ak.OSM("o", layers=[], bbox=(0, 0, 1, 1), tag_sets=[tag_set, tag_set])
        with self.assertRaisesRegex(ValueError, "lowercase letter"):
            ak.TagSet("Cafes", "points", ["amenity"])
        with self.assertRaisesRegex(ValueError, "not an OSM tag key"):
            ak.TagSet("cafes", "points", ["=cafe"])


class MapTests(Validated):
    def test_planar_points(self) -> None:
        dots = ak.Layer("dots", point_size_units="planar").style(size=160)
        spec = self.build(ak.Spec(views=[ak.Map([dots])]))
        self.assertEqual(spec["map"]["layerRefs"][0]["pointSizeUnits"], "planar")
        with self.assertRaisesRegex(ValueError, "point_size_units"):
            ak.Layer("dots", point_size_units="planar").to_dict()

    def test_building_summary(self) -> None:
        summary = ak.BuildingAnalysis("summary", "blocks")
        view = ak.Map([ak.Layer("blocks", pick=True)], building_analysis=summary)
        spec = self.build(ak.Spec(views=[view]))
        self.assertEqual(spec["map"]["buildingAnalysis"], {"type": "summary", "buildings": "blocks"})
        with self.assertRaisesRegex(ValueError, "only buildings"):
            ak.BuildingAnalysis("summary", "blocks", parks="parks")

    def test_building_analysis(self) -> None:
        buildings = ak.Layer("blocks", id="city", pick=True)
        layers = [buildings, ak.Layer("park"), ak.Layer("river")]
        analysis = ak.BuildingAnalysis("view_score", "city", "park", "river")
        spec = self.build(ak.Spec(views=[ak.Map(layers, building_analysis=analysis)]))
        self.assertEqual(spec["map"]["buildingAnalysis"], {
            "type": "viewScore", "buildings": "city", "parks": "park", "water": "river",
        })
        with self.assertRaisesRegex(ValueError, "unknown layer"):
            ak.Map([buildings], building_analysis=analysis)
        with self.assertRaisesRegex(ValueError, "parks and water"):
            ak.BuildingAnalysis("view_score", "city")
        visibility = ak.BuildingAnalysis("visibility", "city")
        with self.assertRaisesRegex(ValueError, "pick=True"):
            ak.Map([ak.Layer("city")], building_analysis=visibility)
        self.assertEqual(visibility.to_dict(), {"type": "visibility", "buildings": "city"})

    def test_trip_summary(self) -> None:
        trips = ak.FlowData("rides", ("x", "y"), ("u", "v"))
        self.assertNotIn("tripSummary", trips.to_dict())
        summary = ak.TripSummary("hour", "seconds", "fare")
        rides = ak.FlowData("rides", ("x", "y"), ("u", "v"), trip_summary=summary)
        view = ak.Map([ak.Layer("zones")], flow_data=rides)
        result = self.build(ak.Spec(views=[view]))["map"]["flowData"]
        self.assertEqual(result["tripSummary"], {
            "hour": "hour", "durationSeconds": "seconds", "fareUsd": "fare",
        })
        with self.assertRaisesRegex(ValueError, "nonempty"):
            ak.TripSummary("hour", "seconds", " ")

    def test_named_regions_and_flows(self) -> None:
        start = ak.NamedRegion("A", [(0, 0), (1, 0), (1, 1), (0, 0)])
        end = ak.NamedRegion("B", [(2, 0), (3, 0), (3, 1), (2, 0)])
        flow = ak.NamedFlow("route", "A", "B", (0.5, 0.2), (2.5, 0.2))
        layers = [ak.Layer("zones")]
        view = ak.Map(layers, regions=[start, end], flows=[flow], show_ui={"selection": True},
                      flow_data=ak.FlowData("trips", ("x", "y"), ("u", "v"), limit=1))
        result = self.build(ak.Spec(views=[view]))["map"]
        self.assertEqual(result["flows"][0]["from"], "A")
        self.assertEqual(result["flowData"]["dataRef"], "trips")
        self.assertTrue(result["showUi"]["selection"])
        with self.assertRaisesRegex(ValueError, "unknown region"):
            ak.Map(layers, regions=[start], flows=[flow])
        with self.assertRaisesRegex(ValueError, "unique"):
            ak.Map(layers, regions=[start, start])
        with self.assertRaisesRegex(ValueError, "closed"):
            ak.NamedRegion("bad", [(0, 0), (1, 0), (1, 1), (0, 1)])
        with self.assertRaisesRegex(ValueError, "longitude"):
            ak.NamedRegion("bad", [(0, 0), (200, 0), (1, 1), (0, 0)])
        with self.assertRaisesRegex(ValueError, "positive"):
            ak.FlowData("trips", ("x", "y"), ("u", "v"), limit=0).to_dict()

    def test_tile_only_map(self) -> None:
        camera = ak.Camera(center=(-43.1, -22.9), zoom=13)
        for terrain in (None, ak.TerrainTiles()):
            view = ak.Map(camera=camera, basemap="osmLight", terrain=terrain)
            spec = self.build(ak.Spec(views=[view]))
            self.assertNotIn("data", spec)
            self.assertEqual(spec["map"]["layerRefs"], [])
            if terrain:
                self.assertEqual(spec["map"]["terrain"], {"tileSource": "awsTerrarium"})
        with self.assertRaisesRegex(ValueError, "center and zoom"):
            ak.Map(terrain=ak.TerrainTiles(), camera=ak.Camera(zoom=13))
        with self.assertRaisesRegex(ValueError, "center and zoom"):
            ak.Map(basemap="osmLight", camera=ak.Camera(center=(-43.1, -22.9)))


    def test_rgb_raster(self) -> None:
        source = ak.GeoTIFF("rgb", "land.tif", resample_method="nearest")
        bands = ("band_1", "band_2", "band_3")
        for palette in (None, {"Water": "#0000ff", "Grass": "#00aa00"}):
            layer = ak.Layer(source, rgb_bands=bands, rgb_palette=palette)
            ref = self.build(ak.Spec(data=[source], views=[ak.Map([layer])]))["map"]["layerRefs"][0]
            self.assertEqual(ref["rgbBands"], list(bands))
            if palette:
                self.assertEqual(ref["colorMapDomain"], list(palette))
                self.assertEqual(ref["colorMapCategoryColors"], list(palette.values()))
        with self.assertRaisesRegex(ValueError, "distinct"):
            ak.Layer(source, rgb_bands=("x", "y", "x")).to_dict()
        with self.assertRaisesRegex(ValueError, "unique"):
            ak.Layer(source, rgb_bands=bands, rgb_palette={"a": "#aaaaaa", "b": "#AAAAAA"}).to_dict()
        with self.assertRaisesRegex(ValueError, "scalar"):
            ak.Layer(source, rgb_bands=bands).encode(color="band_1").to_dict()

    def test_camera_fit_bounds(self) -> None:
        camera = ak.Camera(fit_bounds=True, pitch=15)
        view = ak.Map([ak.Layer("areas")], camera=camera)
        self.assertEqual(self.build(ak.Spec(views=[view]))["map"]["camera"], {"fitBounds": True, "pitch": 15})
        with self.assertRaisesRegex(ValueError, "fit_bounds"):
            ak.Camera(fit_bounds=True, zoom=10)
        with self.assertRaisesRegex(ValueError, "flat map"):
            ak.Map([ak.Layer("areas")], camera=camera, terrain=ak.TerrainTiles())

    def test_camera_route(self) -> None:
        route = ak.CameraRoute([(0, 0), (1, 1)], bbox=(-1, -1, 2, 2), drive_seconds=3, turn_seconds=1,
                               rise_seconds=2, eye_height=5, look_ahead=20)
        view = ak.Map([ak.Layer("pts")], camera=ak.Camera(route=route))
        spec = self.build(ak.Spec(data=[points()], views=[view]))
        self.assertEqual(spec["map"]["camera"], {"route": {
            "path": [[0, 0], [1, 1]], "bbox": [-1, -1, 2, 2], "driveSeconds": 3, "turnSeconds": 1,
            "riseSeconds": 2, "eyeHeight": 5, "lookAhead": 20,
        }})
        with self.assertRaises(ValueError):
            ak.Camera(route=route, pitch=0)
        for path in [[], [(1, 2)], [(1, 2), (1, 2)], [(0, 0), (0, 91)]]:
            with self.assertRaises(ValueError):
                ak.CameraRoute(path)
        for options in [{"turn_seconds": 0}, {"eye_height": float("nan")}, {"bbox": (1, 0, 0, 1)}]:
            with self.assertRaises(ValueError):
                ak.CameraRoute(route.path, **options)


    def test_map_options(self) -> None:
        style = {key: "#101010" for key in ak.views.MAP_STYLE_KEYS}
        dem = ak.GeoTIFF("dem", url="dem.tif")
        spec = ak.Spec(
            data=[points(), dem],
            views=[ak.Map(
                [ak.Layer("pts")],
                show_ui=False,
                style=style,
                highlight_color="#ff0000",
                invalid_value_color="#cccccc",
                terrain=ak.Terrain(dem, band="band_1"),
                camera=ak.Camera(pitch=45, center=(-73.98, 40.75), motion=[
                    ak.CameraStep("bearing", 90, 4), ak.CameraStep("pitch", -20, 2, pan=100),
                ]),
            )],
        )
        out = self.build(spec)["map"]
        self.assertEqual(out["style"], style)
        self.assertIs(out["showUi"], False)
        self.assertEqual(out["highlightColor"], "#ff0000")
        self.assertEqual(out["invalidValueColor"], "#cccccc")
        self.assertEqual(out["terrain"], {"dataRef": "dem", "band": "band_1"})
        self.assertEqual(out["camera"], {
            "pitch": 45, "center": [-73.98, 40.75],
            "motion": [{"type": "bearing", "amount": 90, "seconds": 4},
                       {"type": "pitch", "amount": -20, "seconds": 2, "pan": 100}],
        })

    def test_independent_controls_and_responsive_plot(self) -> None:
        for ui in ({"legend": False}, {"menu": False, "legend": True}):
            with self.subTest(ui=ui):
                spec = ak.Spec(data=[points()], views=[
                    ak.Map([ak.Layer("pts")], show_ui=ui),
                    ak.Scatterplot("pts", x="v", y="v2", width="auto"),
                ])
                out = self.build(spec)
                self.assertEqual(out["map"]["showUi"], ui)
                self.assertEqual(out["plot"]["width"], "auto")
        for invalid in ({"selection": 1}, {"menu": 1}, {"legend": "no"}):
            with self.assertRaisesRegex(ValueError, "show_ui"):
                ak.Map([ak.Layer("pts")], show_ui=invalid)

    def test_hidden_legend_conflict(self) -> None:
        layer = ak.Layer("pts", legend=True).encode(color="v")
        for ui in (False, {"legend": False}):
            with self.assertRaisesRegex(ValueError, "show_ui hides the legend"):
                ak.Map([layer], show_ui=ui)
        self.assertTrue(ak.Map([layer], show_ui={"menu": False}).to_dict()["layerRefs"][0]["legend"])

    def test_map_params(self) -> None:
        layers = [ak.Layer("pts", id="Trees")]
        opacity = ak.MapParam("Fill", "opacity", 0, layer="Trees")
        view = ak.Map(layers, params=[ak.MapParam("Style", "style", "osm"), opacity,
                                     ak.MapParam("Outline", "showBorders", False, layer="Trees")])
        self.assertEqual(self.build(ak.Spec(data=[points()], views=[view]))["map"]["params"], [
            {"name": "Style", "target": "style", "value": "osm"},
            {"name": "Fill", "target": "opacity", "value": 0, "layer": "Trees"},
            {"name": "Outline", "target": "showBorders", "value": False, "layer": "Trees"},
        ])
        for args in [("Fill", "opacity", True, "Trees"), ("Fill", "opacity", -1, "Trees"),
                     ("Style", "style", "blue"), ("Edges", "showBorders", 1, "Trees")]:
            with self.assertRaises(ValueError):
                ak.MapParam(*args)
        for other in [ak.MapParam("Fill", "style", "osm"), ak.MapParam("More", "opacity", 1, "Trees"),
                      ak.MapParam("Other", "opacity", 0.5, "pts")]:
            with self.assertRaises(ValueError):
                ak.Map(layers, params=[opacity, other])

    def test_web_map_zoom(self) -> None:
        for zoom in (0, 11.6, 30):
            view = ak.Map([ak.Layer("pts")], camera=ak.Camera(zoom=zoom))
            spec = self.build(ak.Spec(data=[points()], views=[view]))
            self.assertEqual(spec["map"]["camera"], {"zoom": zoom})
        for zoom in (-0.1, 30.1, float("nan"), float("inf"), True, "13"):
            with self.assertRaisesRegex(ValueError, "zoom"):
                ak.Camera(zoom=zoom)

    def test_map_refusals(self) -> None:
        with self.assertRaisesRegex(ValueError, "missing water"):
            ak.Map([ak.Layer("pts")], style={key: "#101010" for key in ak.views.MAP_STYLE_KEYS if key != "water"})
        with self.assertRaisesRegex(ValueError, "not '#rrggbb'"):
            ak.Map([ak.Layer("pts")], highlight_color="red")
        with self.assertRaisesRegex(ValueError, "one layer of a map picks"):
            ak.Map([ak.Layer("a", pick=True), ak.Layer("b", picked=[0])])
        with self.assertRaisesRegex(ValueError, "legend"):
            ak.Map([ak.Layer("a", legend=True), ak.Layer("b", legend=True)])
        with self.assertRaisesRegex(ValueError, "pitch"):
            ak.Camera(pitch=90)
        with self.assertRaisesRegex(ValueError, "longitude, latitude"):
            ak.Camera(center=(40.75, -173.98))
        with self.assertRaisesRegex(ValueError, "pan goes with a pitch step"):
            ak.CameraStep("zoom", 1, 1, pan=5)

    def test_layer_options(self) -> None:
        layer = ak.Layer(
            "pts", layer_type="points", picked=[0, 2], skipped=[1], legend=True, osm_elements=False,
            buildings_zero_height=True, transfer_function=ak.TransferFunction(opacity_min=1, opacity_max=1),
        ).style(stroke=False)
        out = layer.to_dict()
        self.assertEqual(out["layerType"], "points")
        self.assertIs(out["isPick"], True)
        self.assertEqual(out["pickedComps"], [0, 2])
        self.assertEqual(out["skippedComps"], [1])
        self.assertIs(out["stroke"], False)
        self.assertEqual(out["transferFunction"], {"opacityMin": 1, "opacityMax": 1})
        self.assertTrue(out["buildingsZeroHeight"])
        self.build(ak.Spec(data=[points()], views=[ak.Map([layer])]))

        roads = ak.Layer("roads", width_by="properties.lanes").to_dict()
        self.assertEqual(roads["widthBy"], "lanes")
        with self.assertRaisesRegex(ValueError, "not both"):
            ak.Layer("roads", width_by="lanes").style(width=3).to_dict()
        with self.assertRaisesRegex(ValueError, "drop pick=False"):
            ak.Layer("pts", pick=False, picked=[1])
        with self.assertRaisesRegex(ValueError, "positions"):
            ak.Layer("pts", skipped=[-1])

    def test_scale_options(self) -> None:
        categorical = ak.Layer("pts").encode(color=ak.field("kind", ak.Scale(
            type="categorical", domain=["a", "b"], catch_all="other",
        ))).to_dict()
        self.assertEqual(categorical["catchAllCategory"], "other")
        raster = ak.Layer("dem").encode(color=ak.field("band_1", ak.Scale(
            scheme="RdBu", center=0, reverse=True, percentiles=(5, 95),
        ))).to_dict()
        self.assertEqual(raster["colorMapCenter"], 0)
        self.assertIs(raster["colorMapReverse"], True)
        self.assertEqual(raster["normalization"], {"mode": "percentile", "lowerPercentile": 5, "upperPercentile": 95})
        with self.assertRaisesRegex(ValueError, "needs type='categorical'"):
            ak.Layer("pts").encode(color=ak.field("v", ak.Scale(catch_all="x"))).to_dict()
        with self.assertRaisesRegex(ValueError, "percentiles must be"):
            ak.Layer("pts").encode(color=ak.field("v", ak.Scale(percentiles=(90, 10)))).to_dict()


class PlotTests(Validated):
    def test_table_formats_and_road_widths(self) -> None:
        table = ak.Table("roads", columns=["length"], column_formats={"length": ",.0f"})
        roads = ak.Map([ak.Layer("roads", width_scale=2.5)])
        out = self.build(ak.Spec(views=[roads, table]))
        self.assertEqual(out["map"]["layerRefs"][0]["widthScale"], 2.5)
        self.assertEqual(out["plot"]["columnFormats"], {"length": ",.0f"})
        with self.assertRaisesRegex(ValueError, "column_formats"):
            ak.Table("roads", columns=["length"], column_formats={"missing": ".2f"}).to_dict()
        for layer in [ak.Layer("roads", width_scale=0), ak.Layer("roads", width_scale=True),
                      ak.Layer("roads", width_scale=2, width_by="lanes"), ak.Layer("roads", width_scale=2).style(width=4)]:
            with self.assertRaisesRegex(ValueError, "width_scale"):
                layer.to_dict()

    def test_additional_charts(self) -> None:
        plots = [
            ak.Bubble("t", "a", "b", "size", group_by="city", name="b"),
            ak.Density("t", "a", group_by="city", bandwidth=2, points=24, name="d"),
            ak.Pie("t", "city", top_k=2, name="p"),
            ak.Donut("t", "city", "size", name="ring"),
        ]
        b, d, p, ring = self.build(ak.Spec(views=plots))["plot"]
        self.assertEqual(b["axis"], ["a", "b", "size"])
        self.assertEqual(b["series"], "city")
        self.assertEqual(d["axis"], ["city", "a", "@transform"])
        self.assertNotIn("series", d)
        self.assertEqual(p["transform"]["options"], {"reducer": "count"})
        self.assertEqual(ring["transform"]["options"], {"reducer": "sum", "value": "size"})
        for invalid in [ak.Density("t", "a", points=1), ak.Density("t", "a", bandwidth=float("nan")),
                        ak.Donut("t", "city", selection=ak.interval("brush"))]:
            with self.assertRaises(ValueError):
                invalid.to_dict()

    def test_boxplot(self) -> None:
        chart = ak.Boxplot("pts", "kind", "v", selection=ak.point("boxes"), hover=True)
        plot = self.build(ak.Spec(data=[points()], views=[chart]))["plot"]
        self.assertEqual(plot["axis"], ["kind", "v", "@transform"])
        self.assertEqual(plot["transform"], {"preset": "box-stats"})
        self.assertEqual(plot["events"], ["click", "hover"])

    def test_plot_fields(self) -> None:
        conditions = [{"attribute": "v", "op": ">=", "value": 0}, {"attribute": "kind", "op": "in", "value": ["a"]}]
        bars = ak.Barchart("pts", x="kind", y="v", name="rank", top_k={"k": 2, "others": "Rest"}, filter=conditions)
        lines = ak.Timeseries("pts", series="hourly", group_by="kind", name="lines", scales={"y": (0, 2)},
                              annotations=[{"type": "line", "y": "mean", "id": "avg"}])
        hexes = ak.Hexbin("pts", "v", "v", radius=7, name="cells")
        a, b, c = self.build(ak.Spec(data=[points()], views=[bars, lines, hexes]))["plot"]
        self.assertEqual(a["topK"], {"k": 2, "others": "Rest"})
        self.assertEqual(a["filter"], conditions)
        self.assertEqual((b["series"], b["axis"][0]), ("kind", "hourly"))
        self.assertEqual(b["scales"], {"y": {"domain": [0, 2]}})
        self.assertEqual(b["annotations"], lines.annotations)
        self.assertEqual(c["transform"], {"preset": "binning-hex", "options": {"radius": 7}})

    def test_plot_filter_tuples_and_annotation_colors(self) -> None:
        clause = {"attribute": "kind", "op": "in", "value": ("a", "b")}
        line = {"id": "zero", "type": "line", "y": 0, "color": "#Ab12cd"}
        bars = ak.Barchart("pts", "kind", "v", filter=(clause,), annotations=[line])
        plot = self.build(ak.Spec(data=[points()], views=[bars]))["plot"]
        self.assertEqual(plot["filter"], [{**clause, "value": ["a", "b"]}])
        self.assertEqual(clause["value"], ("a", "b"))
        self.assertEqual(plot["annotations"], [line])
        with self.assertRaisesRegex(ValueError, "rrggbb"):
            ak.Barchart("pts", "kind", "v", annotations=[{**line, "color": "red"}]).to_dict()

    def test_unnamed_plot_and_layer_share_table(self) -> None:
        select = ak.point("source")
        source = ak.Scatterplot("pts", "v", "v", selection=select)
        detail = ak.Table("pts", columns=["v"])
        views = [ak.Map([ak.Layer("pts")]), source, detail]
        for target, expected in [(detail, {"target": "pts"}), ("pts", {"target": "map1", "layer": "pts"})]:
            spec = ak.Spec(data=[points()], views=views, links=[ak.Link(select, target, action="filter")])
            self.assertEqual(self.build(spec)["links"], [{"source": "source", "action": "filter", **expected}])

    def test_bad_plot_fields(self) -> None:
        for opts in [{"top_k": True}, {"top_k": 0}, {"group_by": "city", "color": "kind"},
                     {"group_by": "city", "top_k": 2}, {"scales": {"x": ["a", "a"]}},
                     {"scales": {"y": [2, 1]}}, {"filter": {"attribute": "v", "op": "in", "value": 1}},
                     {"annotations": [{"type": "point", "id": "p", "x": 1}]}]:
            with self.subTest(opts=opts), self.assertRaises(ValueError):
                ak.Barchart("pts", "kind", "v", **opts).to_dict()
        with self.assertRaises(ValueError):
            ak.Hexbin("pts", "x", "y", radius=0).to_dict()


    def test_direct_plot_links_and_filters(self) -> None:
        brush = ak.interval("brush")
        click = ak.point("bin")
        dot = ak.Scatterplot("pts", x="v", y="kind", selection=brush)
        bars = ak.Histogram("pts", x="v", selection=click)
        for target in (bars, click, "bin"):
            out = self.build(ak.Spec(data=[points()], views=[dot, bars], links=[
                ak.Link(brush, target, action="filter"), ak.Link(click, dot),
            ]))
            self.assertEqual(out["links"], [{"source": "brush", "target": "bin", "action": "filter"},
                                            {"source": "bin", "target": "brush"}])
            self.assertEqual(out["plot"][1]["events"], ["click"])
        view = ak.Map([ak.Layer("pts", id="trees", skipped=[0])])
        out = self.build(ak.Spec(data=[points()], views=[view, dot], links=[ak.Link(brush, "trees", "filter")]))
        self.assertEqual(out["links"], [{"source": "brush", "target": "map1", "layer": "trees", "action": "filter"}])
        with self.assertRaisesRegex(ValueError, "same table"):
            ak.Spec(views=[dot, ak.Table("other", columns=["v"], name="t")], links=[ak.Link(brush, "t")]).to_dict()
        with self.assertRaisesRegex(ValueError, "target"):
            ak.Spec(views=[dot], links=[ak.Link(brush, dot)]).to_dict()


    def test_hover_preserves_selection_events(self) -> None:
        for options, events in [
            ({}, ["click"]),
            ({"hover": True}, ["click", "hover"]),
            ({"hover": True, "selection": ak.interval("brush")}, ["brush", "hover"]),
        ]:
            plot = ak.Scatterplot("pts", x="v", y="kind", **options)
            spec = ak.Spec(data=[points()], views=[plot])
            self.assertEqual(self.build(spec)["plot"]["events"], events)


    def test_plot_options(self) -> None:
        scatter = ak.Scatterplot(
            "pts", x="v", y="v2", name="s", color="kind", scale=ak.Scale(scheme="Set2", type="categorical", domain=["a"]),
            axis_labels=["Value", "Other"], tick_formats=(",d", ".0%"), selected=[0], mark_color="#999999",
            highlight_color="#ff8800", osm_elements=False,
        )
        out = scatter.to_dict()
        self.assertEqual(out["color"], "kind")
        self.assertEqual(out["categoricalColorMapInterpolator"], "schemeSet2")
        self.assertEqual(out["colorMapDomain"], ["a"])
        self.assertEqual(out["axisLabels"], ["Value", "Other"])
        self.assertEqual(out["tickFormats"], [",d", ".0%"])
        self.assertEqual(out["selection"], [0])
        self.assertEqual(out["markColor"], "#999999")
        self.assertEqual(out["highlightColor"], "#ff8800")

        bars = ak.Barchart("pts", x="kind", y="v", name="b", color="v",
                           scale=ak.Scale(scheme="Viridis", domain=[0, 10]), highlight_color="#ff8800").to_dict()
        self.assertEqual(bars["colorMapInterpolator"], "interpolateViridis")
        self.assertEqual(bars["colorMapRange"], [0, 10])
        lines = ak.ParallelCoordinates("pts", columns=["v", "v2"], name="p", color="v",
                                       scale=ak.Scale(percentiles=(2, 98))).to_dict()
        self.assertEqual(lines["normalization"], {"mode": "percentile", "lowerPercentile": 2, "upperPercentile": 98})
        table = ak.Table("pts", columns=["kind", "v"], name="t", title="Rows", axis_labels=["Kind", "Value"]).to_dict()
        self.assertEqual((table["title"], table["axisLabels"]), ("Rows", ["Kind", "Value"]))
        histogram = ak.Histogram("pts", x="v", name="h", axis_labels=["Value"], tick_formats=[".1f"]).to_dict()
        self.assertEqual(histogram["axisLabels"], ["Value"])

        self.build(ak.Spec(data=[points()], views=[
            scatter,
            ak.Barchart("pts", x="kind", y="v", name="b", color="v", highlight_color="#ff8800"),
            ak.Table("pts", columns=["kind", "v"], name="t", axis_labels=["Kind", "Value"]),
        ]))

    def test_picked_layer_and_selected_plot_cannot_be_linked(self) -> None:
        picked = ak.point("picked")
        spec = ak.Spec(
            data=[points()],
            views=[
                ak.Map([ak.Layer("pts", id="pts", picked=[0])]),
                ak.Scatterplot("pts", x="v", y="v", selection=picked, selected=[0]),
            ],
            links=[ak.Link(picked, target="pts")],
        )
        with self.assertRaisesRegex(ValueError, "set one of them"):
            spec.to_dict()

    def test_plot_refusals(self) -> None:
        with self.assertRaisesRegex(ValueError, "3 axis_labels for 2 axes"):
            ak.Scatterplot("pts", x="a", y="b", axis_labels=["x", "y", "z"]).to_dict()
        with self.assertRaisesRegex(ValueError, "give color= too"):
            ak.Barchart("pts", x="a", y="b", scale=ak.Scale(scheme="Reds")).to_dict()
        with self.assertRaisesRegex(ValueError, "takes no colors"):
            ak.Scatterplot("pts", x="a", y="b", color="k", scale=ak.Scale(
                type="categorical", domain=["x"], colors=["#000000"])).to_dict()
        with self.assertRaisesRegex(ValueError, "one for the page"):
            ak.Spec(data=[points()], views=[
                ak.Histogram("pts", x="v", name="a", mark_color="#000000"),
                ak.Histogram("pts", x="v", name="b", mark_color="#111111"),
            ]).to_dict()


if __name__ == "__main__":
    unittest.main()
