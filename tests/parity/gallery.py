"""Build matching Gallery inputs for the browser benchmark. Run from the repository root."""
import json
import os
import re
import runpy
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path("python").resolve()))
import pyautark as ak

cities = [
    ("paris", "arrondissements", "paris-arrondissements.geojson"),
    ("new_york", "neighborhoods", "mnt_neighs.geojson"),
    ("chicago", "community_areas", "chi-community-areas.geojson"),
]
sources = [ak.GeoJSON(table, url="/data/" + file, workspace=city) for city, table, file in cities]
specs = {"D03": ak.Spec(data=sources, views=[
    ak.Map([ak.Layer(source)], workspace=source.workspace, show_ui=False) for source in sources
])}

manhattan = [-74.019, 40.700, -74.003, 40.714]
for case, file, bbox in [
    ("I02", "boston-harbor", [-71.09, 42.34, -71.035, 42.377]),
    ("I03", "lower_mnt", manhattan),
    ("T04", "niteroi", [-43.14, -22.97, -43.03, -22.85]),
    ("A04", "lower_mnt", manhattan),
]:
    names = ["surface", "parks", "water", "roads"]
    if case != "A04":
        names.append("buildings")
    osm = ak.OSM("table_osm", bbox=bbox, layers=names, source="pbf", pbf_file_url=f"/data/{file}.osm.pbf")
    layers = [ak.Layer(osm.layer_source(name), buildings_zero_height=True if case == "T04" else None)
              for name in names]
    if case == "I02":
        specs[case] = ak.Spec(data=[osm], views=[ak.Map(layers)])
    elif case == "I03":
        source = subprocess.check_output([
            "git", "-C", os.getenv("AUTARK_REPO", "../autark"), "show",
            "27750076fdacf02151cc8eb27947717d54d32c59:gallery/src/autk-map/camera-tour-route.ts",
        ], text=True)
        path = [(float(x), float(y)) for x, y in re.findall(r"\[([-0-9.]+),\s*([-0-9.]+)\]", source)]
        # The first drawn layer establishes the origin for local camera coordinates.
        layers.insert(0, layers.pop(names.index("roads")))
        camera = ak.Camera(route=ak.CameraRoute(path, bbox=tuple(bbox)))
        specs[case] = ak.Spec(data=[osm], views=[ak.Map(layers, camera=camera, show_ui=False)])
    elif case == "T04":
        dem = ak.GeoTIFF("niteroi_elevation", url="/data/niteroi-elevation.tif", coordinate_format="EPSG:3395")
        specs[case] = ak.Spec(data=[osm, dem], views=[ak.Map(
            layers, camera=ak.Camera(center=(-43.1, -22.9), zoom=13), terrain=ak.Terrain(dem, band="band_1")
        )])
    else:
        noise = ak.CSV("noise", url="/data/noise_manhattan_clean.csv", geometry=ak.latlng("latitude", "longitude"))
        for size in (60, 120):
            heat = ak.Heatmap(noise, output="heatmap", near=ak.Near(200), grid=ak.HeatmapGrid(size, size),
                              group_by=[ak.count("key")], smoothing_sigma=size / 40)
            specs[f"A04-{size}"] = ak.Spec(data=[osm, noise], transforms=[heat], views=[ak.Map(layers + [
                ak.Layer(noise).style(size=12, color="#2e4174"),
                ak.Layer("heatmap").encode(color="band_1").style(opacity=0.5),
            ])])

for case, city, bbox in [
    ("S03", "venice", [12.300, 45.420, 12.360, 45.450]),
    ("S04", "salzburg", [13.030, 47.790, 13.065, 47.815]),
]:
    osm = ak.OSM("table_osm", bbox=bbox, layers=["surface", "parks", "water", "roads", "buildings"],
                 source="pbf", pbf_file_url=f"/data/{city}.osm.pbf")
    data = [osm]
    layers = [ak.Layer(osm.layer_source(name), buildings_zero_height=True) for name in osm.layers]
    params = [ak.MapParam("Style", "style", "google")]
    if case == "S04":
        districts = ak.GeoJSON("districts", url="/data/salzburg-districts.geojson", coordinate_format="EPSG:4326")
        data.append(districts)
        layers.append(ak.Layer(districts, id="salzburg-districts").style(stroke="#193675"))
        params = [
            ak.MapParam("Building opacity", "opacity", 0.75, layer="table_osm_buildings"),
            ak.MapParam("District opacity", "opacity", 0.30, layer="salzburg-districts"),
            ak.MapParam("Show district borders", "showBorders", True, layer="salzburg-districts"),
        ]
    specs[case] = ak.Spec(data=data, views=[ak.Map(layers, params=params)])

areas = ak.GeoJSON("neighborhoods", url="/data/mnt_neighs_proj.geojson", coordinate_format="EPSG:3395")
brush = ak.interval("brush")
specs["P02"] = ak.Spec(data=[areas], views=[
    ak.Map([ak.Layer(areas, id="neighborhoods")], camera=ak.Camera(fit_bounds=True)),
    ak.Scatterplot(areas, x="shape_area", y="shape_leng", selection=brush, hover=True, width=760, title="Scatterplot"),
], links=[ak.Link(brush, target="neighborhoods")])
for key, example in [("P01", "barchart_click"), ("P05", "table_click"), ("P06", "parallel_coordinates")]:
    specs[key] = runpy.run_path(f"examples/python/{example}.py")["spec"]
distribution = runpy.run_path("examples/python/neighborhood_distribution.py")["distribution_spec"]
specs["P03"] = distribution()
specs["P04"] = distribution(matrix=True)
temporal = runpy.run_path("examples/python/temporal_events_click.py")["temporal_spec"]
for variant in ("roads", "neighborhoods"):
    specs[f"P07-{variant}"] = temporal(roads=variant == "roads")
specs["P08"] = runpy.run_path("examples/python/boxplot_district.py")["spec"]
specs["P09"] = runpy.run_path("examples/python/two_linked_plots.py")["spec"]
specs["P10"] = runpy.run_path("examples/python/noise_series.py")["spec"]
specs["P11"] = runpy.run_path("examples/python/airport_trips.py")["spec"]
specs["P12"] = runpy.run_path("examples/python/taxi_cohorts.py")["spec"]
monaco = runpy.run_path("examples/python/monaco_pbf.py")["monaco_spec"]
for variant in ("tags", "place", "bbox"):
    specs[f"D06-{variant}"] = monaco(variant)
lisbon = runpy.run_path("examples/python/lisbon_raster.py")["lisbon_spec"]
for variant in ("rgb", "population"):
    specs[f"B03-{variant}"] = lisbon(variant, gallery=True)
for case in ("B01", "T02", "T01", "T03", "B02"):
    data = []
    layers = []
    if case in ("T01", "T03", "B02"):
        osm = ak.OSM("table_osm", bbox=[-43.14, -22.97, -43.03, -22.85],
                     layers=["surface", "parks", "water", "roads", "buildings"],
                     source="pbf", pbf_file_url="/data/niteroi.osm.pbf")
        data.append(osm)
        layers = [ak.Layer(osm.layer_source(name), buildings_zero_height=True,
                           visible=case not in ("T03", "B02") or name != "surface") for name in osm.layers]
    specs[case] = ak.Spec(data=data, views=[ak.Map(
        layers, camera=ak.Camera(center=(-43.1, -22.9), zoom=13),
        basemap=None if case == "T01" else ak.Basemap(
            "osmLight" if case in ("T03", "B02") else "esriWorldImagery", title="imagery"),
        terrain=None if case in ("B01", "B02") else ak.TerrainTiles(),
    )])

building_spec = runpy.run_path("examples/python/building_analysis.py")["building_spec"]
specs["A07"] = building_spec("view_score")
specs["A08"] = building_spec("visibility")
specs["A09"] = runpy.run_path("examples/python/manhattan_flows.py")["manhattan_flows"](gallery=True)
fit = ak.Camera(fit_bounds=True)
for variant, file, geometry, style in [
    ("polygons", "mnt_neighs_proj", "polygons", {}),
    ("lines", "mnt_neigh_boundaries", "polylines", {"width": 120}),
    ("points", "mnt_neigh_centers", "points", {"size": 160}),
]:
    source = ak.GeoJSON("features", url=f"/data/{file}.geojson", coordinate_format="EPSG:3395", layer_type=geometry)
    specs[f"D01-{variant}"] = ak.Spec(data=[source], views=[
        ak.Map([ak.Layer(source, point_size_units="planar" if geometry == "points" else None).style(**style)], camera=fit, show_ui=False)
    ])

for crs in ("EPSG:3395", "EPSG:3857"):
    chicago = ak.GeoJSON("areas", url="/data/chi-community-areas.geojson", coordinate_format="EPSG:4326")
    specs[f"D02-{crs}"] = ak.Spec(data=[chicago], workspaces=[ak.Workspace(crs, 0.01)], views=[
        ak.Map([ak.Layer(chicago)], camera=ak.Camera(center=(-87.665, 41.855), zoom=11), show_ui=False)
    ])

districts = ak.GeoJSON("neighborhoods", url="/data/mnt_neighs.geojson")
for key, tables in [("A01", ["noise"]), ("A02", ["noise", "parking"])]:
    reports = [ak.CSV(t, url=f"/data/{t}.csv", geometry=ak.latlng("Latitude", "Longitude")) for t in tables]
    for target in tables:
        layers = [ak.Layer(districts).encode(color=f"sjoin.count.{target}")]
        if key == "A02":
            layers.extend(ak.Layer(t, visible=False) for t in reports)
        specs[f"{key}-{target}"] = ak.Spec(data=[districts, *reports], transforms=[
            ak.SpatialJoin(districts, t, group_by=[ak.count("Unique Key")]) for t in reports
        ], views=[ak.Map(layers, camera=fit)])

for key, target, variables, body in [
    ("polygons", "neighborhoods", {"x": "shape_area", "y": "shape_leng"}, "return (4 * 3.1415927 * x) / (y * y);"),
    ("roads", "table_osm_roads", {"road": "geometry"}, """var total = 0.0;
for (var n = road.index; n < road.next; n++) {
    let line = road_node(n);
    if line.kind != 3u { continue; }
    for (var i = line.pointStart; i + 1u < line.pointEnd; i++) {
        total += distance(road_points[i].xy, road_points[i + 1u].xy);
    }
}
return total;"""),
]:
    base = ak.OSM("table_osm", bbox=manhattan, layers=["surface", "parks", "water", "roads"],
                  source="pbf", pbf_file_url="/data/lower_mnt.osm.pbf")
    layers = [ak.Layer(base.layer_source(name)) for name in base.layers[:-1]] if key == "roads" else []
    specs[f"A05-{key}"] = ak.Spec(data=[base if key == "roads" else districts], transforms=[
        ak.Compute.gpgpu(target, variable_mapping=variables, wgsl_body=body, result_field="result")
    ], views=[ak.Map(layers + [ak.Layer(target).encode(color="compute.result")], camera=fit)])

base = ak.OSM("table_osm", bbox=manhattan, layers=["surface", "parks", "water", "roads", "buildings"],
              source="pbf", pbf_file_url="/data/lower_mnt.osm.pbf")
noise = ak.CSV("noise", url="/data/noise_manhattan_clean.csv", geometry=ak.latlng("latitude", "longitude"))
for target in ("roads", "buildings"):
    layers = [ak.Layer(base.layer_source(name)) for name in base.layers]
    pos = base.layers.index(target)
    layers[pos] = layers[pos].encode(color="sjoin.count.noise")
    specs[f"A03-{target}"] = ak.Spec(data=[base, noise], transforms=[
        ak.SpatialJoin(base.layer_source(target), noise, near=ak.Near(200), group_by=[ak.count("key")])
    ], views=[ak.Map(layers + [ak.Layer(noise, point_size_units="planar").style(size=12, color="#2e4174")], camera=fit)])

sky = ak.Compute.render(
    output="sky", layers=[{"id": "table_osm_buildings", "source": "table_osm_buildings", "type": "buildings"}],
    viewpoints={"source": "table_osm_roads", "sampling": {"directions": 1}},
    aggregation={"type": "classes", "includeBackground": True, "backgroundLayerType": "sky"}, tile_size=64,
)
specs["A06"] = ak.Spec(data=[base], transforms=[sky], views=[ak.Map([
    *[ak.Layer(base.layer_source(name)) for name in base.layers[:3]],
    ak.Layer("sky", id="table_osm_roads").encode(color=ak.field("compute.render.classes.sky", ak.Scale(percentiles=(5, 95)))),
    ak.Layer("table_osm_buildings").style(opacity=0.85),
], camera=fit)])


boroughs = ak.CSV("boroughs", url="/data/london-boroughs.csv", geometry=ak.wkt("wkt"), workspace="london")
lines = ak.JSON("tube_lines", url="/data/london-tube-lines.json", geometry=ak.wkt("wkt"), workspace="london")
entries = ak.CSV("tube_entrances", url="/data/london-tube-entrances.csv",
                 geometry=ak.latlng("lat", "lon"), workspace="london")
access = ak.Scale(type="categorical", scheme="Set1", domain=["no", "limited", "yes", "unmapped"], catch_all="unmapped")
specs["D04"] = ak.Spec(data=[boroughs, lines, entries], views=[ak.Map([
    ak.Layer(boroughs, layer_type="polygons").style(opacity=0.25, stroke="#333333"),
    ak.Layer(lines, layer_type="polylines").style(width=900).encode(
        color=ak.field("name", ak.Scale(type="categorical", scheme="Paired"))),
    ak.Layer(entries, layer_type="points", point_size_units="planar").style(size=450).encode(color=ak.field("wheelchair", access)),
], workspace="london", camera=fit)])

berlin = ak.GeoJSON("ortsteile", url="/data/berlin-ortsteile.geojson")
borough_names = ["Mitte", "Friedrichshain-Kreuzberg", "Pankow", "Charlottenburg-Wilmersdorf", "Spandau",
                 "Steglitz-Zehlendorf", "Tempelhof-Schöneberg", "Neukölln", "Treptow-Köpenick",
                 "Marzahn-Hellersdorf", "Lichtenberg", "Reinickendorf"]
# Equal areas share the first rank. Restore source order after the window sort.
ranked = ak.Sql("ranked", """
    WITH areas AS (SELECT geometry, row_number() OVER () AS idx,
        CAST(json_extract_string(properties, '$.area_km2') AS DOUBLE) AS area FROM ortsteile)
    SELECT geometry, json_object('size_class', CAST(1 + CAST(floor(
        8 * (rank() OVER (ORDER BY area) - 1) / count(*) OVER ()) AS INTEGER) AS VARCHAR)) AS properties
    FROM areas ORDER BY idx""", layer_type="polygons")
for variant, column, scale in [
    ("category", "bezirk", ak.Scale(type="categorical", scheme="Paired", domain=borough_names)),
    ("category-short", "size_class", ak.Scale(type="categorical", scheme="Paired", domain=list("12345678"))),
    ("sequential", "area_km2", ak.Scale(scheme="Blues", domain_strategy="percentile")),
    ("diverging", "area_km2", ak.Scale(scheme="RdBu", domain_strategy="percentile")),
]:
    grouped = column == "size_class"
    layer = ak.Layer("ranked" if grouped else berlin, legend=True).encode(color=ak.field(column, scale))
    specs[f"S01-{variant}"] = ak.Spec(data=[berlin], transforms=[ranked] if grouped else [],
                                     views=[ak.Map([layer], camera=fit, show_ui={"legend": True})])

specs["I01"] = building_spec("summary")

for spec in specs.values():
    spec.validate()
cases = {key: spec.to_dict() for key, spec in specs.items()}
cases["P08"]["data"][0]["geojsonFileUrl"] = "/data/mnt_neighs_proj.geojson"
cases["P09"]["data"][0]["geojsonFileUrl"] = "/data/mnt_neighs_proj.geojson"
for name, case in cases.items():
    if name[:3] in ("P01", "P03", "P04", "P05", "P06", "P07"):
        for source in case["data"]:
            for key in ("geojsonFileUrl", "csvFileUrl"):
                if key in source:
                    source[key] = "/data/" + Path(source[key]).name
    if name in ("I01", "A07", "A08"):
        case["data"][0]["pbfFileUrl"] = "/data/lower_mnt.osm.pbf"
    if name.startswith("D06-"):
        case["data"][0]["pbfFileUrl"] = "/data/monaco.osm.pbf"
print(json.dumps(cases))
