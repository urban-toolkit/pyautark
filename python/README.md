# Autark Python API

Declarative Python API for creating urban visual analytics views. You describe the data, the tables derived from it, the maps and the plots with Python objects. Each object writes its part of an **UrbanSpec**, the JSON specification of [autk-grammar](https://github.com/urban-toolkit/autk-grammar), and a bundled browser runtime runs that spec with the Autark modules.

## Quick Example

```python
import pyautark as ak

# Load GeoJSON data
neighborhoods = ak.GeoJSON(
    "neighborhoods",
    url="/data/neighborhoods.geojson",
    coordinate_format="EPSG:4326",
)

# Create a map with styled layers
spec = ak.Spec(
    metadata=ak.Metadata(title="Neighborhood Map"),
    data=[neighborhoods],
    views=[
        ak.Map(
            camera=ak.Camera(zoom=12),
            layers=[
                ak.Layer(neighborhoods)
                    .style(color="#3498db", opacity=0.7)
            ]
        )
    ]
)

# The UrbanSpec, as plain Python
spec.to_dict()

# Export
spec.save_json("spec.json")
spec.save_html("map.html")

# Validate against the UrbanSpec schema shipped in the package (requires pyautark[validation])
spec.validate()

# Display in Jupyter without any local server (requires pyautark[widget])
spec.widget()

# Open the same bundled runtime in a native window from a Python script
# (requires: pip install -e ".[desktop]")
spec.window(height="760px")
```

## Features

- **Declarative specs** - Python objects that serialize as an UrbanSpec, which the browser bundle runs as it is
- **Data sources** - `GeoJSON`, `CSV` and `JSON` (latitude/longitude or WKT geometry), `OSM` (a place or a `bbox`, from Overpass or a PBF extract) and `GeoTIFF`
- **Spatial operations** - `SpatialJoin` and `Heatmap`
- **Compute transforms** - `Compute.gpgpu` (a WGSL function per feature) and `Compute.render` (render-based analysis such as sky exposure)
- **Interactive visualizations** - `Map`; plots (`Histogram`, `Barchart`, `Scatterplot`, `Boxplot`, `Hexbin`, `Table`, `ParallelCoordinates`, `Heatmatrix`, `EventSeries`, `Timeseries`); and linked selections
- **Jupyter integration** - bundled anywidget rendering
- **Script window display** - Open the bundled runtime in a native window via pywebview
- **Selections back in Python** - observe `widget.selections` for brushes
- **pandas/GeoPandas input** - `GeoJSON.from_dataframe()` / `from_geopandas()`
- **Standalone HTML export** - No Python runtime required

## Installation

```bash
pip install pyautark
pip install "pyautark[widget]"      # Optional: zero-server Jupyter widget (anywidget)
pip install "pyautark[validation]"  # Optional: JSON Schema validation
pip install "pyautark[desktop]"     # Optional: native window (pywebview)
```

Python 3.10 or later. To work on pyautark itself, install it from a clone of the
[repository](https://github.com/urban-toolkit/pyautark):

```bash
cd python
pip install -e ".[dev]"
```

Package builds use Hatch and `hatch-jupyter-builder` to run
`npm run build:widget` in `autk-runtime` and include
`autark/static/autark-widget.js` automatically.

### Displaying specs in Jupyter

`spec.widget()` renders with the runtime bundled inside the Python package. No local server needed; works in Jupyter, JupyterLab, VS Code, and Colab. DuckDB sidecar assets are packaged next to the widget bundle and used when the host exposes sibling files. Data sources must use absolute URLs or inline `values` (in JupyterLab started from a folder, `/files/<path>` URLs also work).

Plot selections sync back to the kernel, keyed by plot id (the name of the plot's selection):

```python
brush = ak.interval("latitude_brush")
w = spec.widget()
w  # display; brush the plot, then:
w.selections  # {'latitude_brush': [0, 2]}
w.observe(lambda change: print(change["new"]), names="selections")
```

With the [local grammar build](../README.md#testing-an-unreleased-grammar), add `hover=True` to a plot such as
`ak.Scatterplot(areas, x="area", y="perimeter", selection=brush, hover=True)`. Link the brush to a map layer
with `ak.Link(brush, target="neighborhoods")`. Moving over a point highlights its neighborhood and moving over
a neighborhood highlights its point. Leaving clears the temporary highlight. The brush stays selected and
hover produces no kernel writes. A map tracks hover on one layer at a time.

Features picked on a map sync back too. `w.pick = [table, ...]` switches picking on for those tables (a double click on the
map, as autk-map does), and `w.picked` then reports what is picked as `{table: [position, ...]}`, positions in the row order
of the data sent. Picking a feature again takes it out, and a double click away from every feature clears them. Observe it
with `w.observe(handler, names="picked")`, and set it from Python to highlight exactly those features (an empty list
clears them). A new `spec` keeps the selection, so clear `picked` yourself when the data changes, because positions then
mean other features.

Two more traits work on a drawn map without rebuilding it:

- `w.hidden = {table: [position, ...]}` hides features, in the same positions as `picked`. It takes effect at once, keeps
  the map's pan and zoom, and is applied again after every new `spec`. Hidden features are neither drawn nor picked. A
  table left out is drawn in full.
- `w.feature_tooltip = {table: {property: label, ...}}` shows a tooltip beside the pointer for the features of a table,
  listing those properties, in order, under the labels given. The values come from the table's inline GeoJSON
  (`GeoJSON.from_geopandas` sends the properties), else from the table the browser loaded (a GeoParquet source, a file
  by URL), read once for every feature drawn; a table a transform made or changed has none. They are shown as text,
  never HTML, a time as ISO 8601. It switches hover on for the table's
  layer, which also highlights the feature under the pointer; a map hovers one layer at a time, and hovering does not pick.
  Format a value in Python first (a column holding `"0.90 ha"`) if it needs units.
- `w.filters = {table: [ak.filter(column, min=..., max=..., one_of=[...]), ...]}` hides the features of a table whose
  rows fail any of the conditions, with those `hidden` names. The browser evaluates them in its database, so a slider
  can drive them without sending the data again:

  ```python
  slider = ipywidgets.FloatRangeSlider(min=0, max=360, value=(0, 360), description="heading")
  slider.observe(lambda change: setattr(w, "filters", {"frames": [ak.filter("heading_deg", min=change.new[0], max=change.new[1])]}), names="value")
  ```

  `Layer.where(column, min=..., max=..., one_of=[...])` writes the same conditions into the spec, which the trait
  replaces for that table.

DataFrames can be passed directly as inline data:

```python
trees = ak.GeoJSON.from_dataframe("trees", df, latitude="lat", longitude="lon")
neighborhoods = ak.GeoJSON.from_geopandas("neighborhoods", gdf)  # reprojects to EPSG:4326
frames = ak.GeoParquet.from_geopandas("frames", frames_gdf, columns=["frame_id", "heading_deg"])
```

`GeoParquet.from_geopandas` sends the frame as a GeoParquet file inside the spec (a `data:` URL), in its own CRS, which
autk-db reads from the file. For many rows it is several times smaller than GeoJSON and keeps column types; it needs
geopandas with pyarrow, and a frame with a CRS. `ak.GeoParquet("frames", url="frames.parquet")` loads a file instead.
A GeoParquet source needs a widget built on autk-grammar and autk-db with GeoParquet loading, and its tooltip one with
`rowValues`.

`Layer.wedges(heading, spread=None)` draws each point of a points layer as a wedge, its disc cut to the sector centred
on its heading (a column, degrees clockwise from north) and as wide as `spread`: a number of degrees for every point, or
a column for each its own, such as a camera's field of view; 60 degrees when omitted. Picking hits the wedge alone:

```python
ak.Layer(frames).encode(color="camera_slot").wedges("heading_deg", spread=90).style(size=8)
```

`Layer.aggregate(below_zoom=None, pixels=None, colors=None, opacity=None)` draws, below a web map zoom (16 when
omitted, about a city block a cell), the counts of a points layer's points per square cell in place of the points, and
the points again when zoomed in. The browser counts them in its database with the layer's conditions (`Layer.where`,
the widget's `filters`), and the cells, about `pixels` wide on screen (24 when omitted), follow the zoom:

```python
ak.Layer(frames).wedges("heading_deg").aggregate(below_zoom=16, pixels=24)
```

`Layer.image(url, caption=None)` shows, beside the map, the picture of each feature picked on the layer (a double
click), such as a frame's photo, with its caption. Both are templates over the columns of the layer's table: `{name}`
stands for the row's value in the column `name`. A template that is one placeholder (`"{image_url}"`) takes the value
as it is; any other escapes each value as part of a path and keeps its slashes. A relative address is read against the
page that shows the map, so in an HTML file written beside an `images` folder `"images/{path}"` reads the photos there.
The layer picks, and must be the only layer of its map that does. The panel needs no trait, so an HTML export has it.

```python
ak.Layer(frames).wedges("heading_deg").image("images/{path}", caption="{frame_id} · {captured_at}")
```

A notebook kernel keeps the widget bundle it loaded. After rebuilding the bundle, restart the kernel and reload the page.

## Names and rules

Python keeps its own words, and each builder writes the UrbanSpec fields:

| Python | UrbanSpec |
|---|---|
| a source's `name` | `outputTableName` |
| a source's `url` / `values` | `geojsonFileUrl` / `geojsonObject` (`csvFileUrl`, `csvObject`, `jsonFileUrl`, ...) |
| `ak.latlng(lat, lon)`, `ak.wkt(col)` | `geometryColumns` |
| `OSM(area=..., layers=[...])`, `OSM(bbox=...)` | `queryArea`, `autoLoadLayers` |
| `OSM(tag_sets=[ak.TagSet(name, type, ["amenity=cafe"])], force_refresh=True)` | `tagSets` (Overpass or local PBF with the local grammar build, tables `<osm>_<set>_<type>`, `osm.tag_set_source(name)`), `forceRefresh` |
| `Spec(workspaces=[ak.Workspace("EPSG:4326", 1e-7, name=None)])` | `workspaces[]`: `coordinateFormat`, `precisionGrid`, `name` |
| a layer's source (name or object) | `dataRef` |
| `Layer(id=...)` | `title` |
| `Layer(visible=False)` | `isSkip`: the layer is loaded but not drawn; the map's layer list can show it |
| `Layer(layer_type, pick, picked=[...], skipped=[...], legend, osm_elements, buildings_zero_height, width_by, width_scale, transfer_function)` | `layerType`, `isPick`, `pickedComps`, `skippedComps`, `legend`, `osmElements`, `buildingsZeroHeight`, `widthBy`, `widthScale`, `transferFunction` (`ak.TransferFunction`) |
| `.encode(color=ak.field(path, scale))` | `getFnv`, `isColorMap`, `colorMapInterpolator`, ... |
| `ak.Scale(type="categorical", domain=[...], colors=[...])` | `colorMapDomain`, `colorMapCategoryColors`: one `#rrggbb` per category, in order |
| `ak.Scale(percentiles=(2, 98), catch_all="other", center=0, reverse=True)` | `normalization` (`percentile`, `lowerPercentile`, `upperPercentile`), `catchAllCategory`, `colorMapCenter`, `colorMapReverse` |
| `.style(color, opacity, strokeColor, width, size)` | `color`, `opacity`, `stroke` (`stroke=False` draws no outline), `width`, `pointSize` |
| `SpatialJoin(root, join)` | a `join` entry of `data`: `dataRef`, `joinDataRef` |
| `Heatmap(..., smoothing_sigma=1.5)` | `smoothingSigma` applies Gaussian smoothing to each raster band after aggregation and normalization. Use 0–32 grid cells. Omit or use 0 to disable. |
| `Heatmap(source, output)` | a `heatmap` entry of `data`: `joinDataRef`, `outputTableName` |
| `Sql(name, query, layer_type)` | a `sql` entry of `data`: `outputTableName`, `query` |
| `Update(table, strategy, rows=... \| features=..., id_column)`, `Drop(table)` | `update` (`jsonObject` / `geojsonObject`, `idColumn`) and `drop` entries of `data` |
| `after="compute"` on `SpatialJoin`, `Heatmap`, `Sql`, `Update`, `Drop` | `after: 'compute'` |
| `Compute.gpgpu(source, variable_mapping, wgsl_body, result_field)` | an entry of `compute`: `dataRef`, `attributes`, `wgslFunction`, `outputColumnName` |
| `Compute.render(output, ...)` | a `compute` entry with `type: 'render'` |
| `Compute.windows(source, output, floors)`, `Compute.clusters(source, result_field)` | `compute` entries with `type: 'windows'` and `'clusters'` |
| `write_back=True` on a compute pass | `writeBack` |
| `Map(name=...)`, `Camera(pitch, bearing, zoom, center=(lng, lat), motion=[ak.CameraStep(...)])` | `map` with `id`, `camera` (`center`, `motion`) |
| `Map(show_ui={"legend": False})` | Hide the legend and keep the layer menu. Use `{"menu": False}` for the reverse, or `False` to hide both. Omit `Layer(legend=True)` when hiding the legend. |
| `width="auto"` on a plot | Follow the available width as the widget resizes. Numeric widths stay fixed. |
| `Map(show_ui, highlight_color, invalid_value_color, terrain=ak.Terrain(source, band), style={...})` | `showUi`, `highlightColor`, `invalidValueColor`, `terrain`, `style` (a name, or the nine colors of a style of your own) |
| `Map(basemap="esriWorldImagery")`, `Basemap(source, opacity, title)` | `map.basemap`: web map tiles under the layers |
| `Histogram`, `Barchart`, `Scatterplot`, `Table`, `ParallelCoordinates`, `Heatmatrix`, `EventSeries`, `Timeseries` | `plot` with `mark` `bar`, `scatter`, `table`, `parallel-coordinates`, `heatmatrix`, `linechart` and the matching `transform` |
| `Bubble`, `Density`, `Pie`, `Donut` | `bubble`, `density`, `pie`, `donut` |
| `Boxplot(source, x, y)` | `boxplot` with the `box-stats` transform |
| `Hexbin(source, x, y, radius=10)` | `hexbin` with the `binning-hex` transform |
| `group_by` on bars, scatterplots and time series | `series` (group field). `Timeseries(series="hourly")` still names the nested observations. |
| `scales`, `filter`, `annotations`, `top_k` | `scales`, `filter`, `annotations`, `topK` (bars, histograms, pies and donuts) |
| On every plot: `axis_labels`, `tick_formats`, `selected=[...]`, `mark_color`, `highlight_color`, `osm_elements` | `axisLabels` (a table's headers), `tickFormats`, `selection`, `markColor`, `highlightColor`, `osmElements` |
| `color=..., scale=ak.Scale(...)` on `Scatterplot`, `Barchart`, `ParallelCoordinates` | `color`, `colorMapInterpolator` / `categoricalColorMapInterpolator`, `colorMapRange` / `colorMapDomain`, `normalization` |
| `Link(selection, target, action="highlight")` | `links[]` from a plot to another plot or a map layer. Actions are `highlight` and `filter`. |

Rules worth knowing:

- **The first source sets the workspace.** Autark cuts every later source to the extent of the first one, so a table that lies outside it comes out empty. Put the source that covers the area of interest first.
- **Workspaces keep areas apart.** `workspace="name"` on a source, a join, a heatmap, a compute pass, a map or a plot puts it in a named workspace, with its own extent; the entries without one share the default workspace. Two areas that must not clip each other go in two workspaces, and each workspace may hold a table of the same name (see `examples/python/osm_layers_workspaces.py`).
- **A table defaults to its geometry type.** Use `Layer(layer_type=...)` to override how it is drawn. A collection that mixes types goes in as one source per type.
- **A plot with a selection takes the selection's name as its id**, which is also the key of `widget.selections`. A link points to a layer by its `id` (else its table), by the `Layer` itself, or by a `(map, layer)` pair, where the map is a `Map` or its name. A layer id that two maps draw (two workspaces may each have a `roads`) is refused with the names of both maps; name the map then. An unnamed map gets `map1`, `map2`, ... when a link needs it.
- **Sources run before compute passes, unless `after="compute"`.** A source that reads a table a compute pass made is refused without it. With it, the source reads what autk-db holds, so the pass that last writes each table it reads needs `write_back=True`, or it is refused.
- **A spec may have no views**: one that only loads and transforms tables.
- **`picked` on a layer and `selected` on a plot linked by highlighting are refused together**: both say what the two show first.
- **Plots share one mark color and one highlight color per page**: plots that set different ones are refused.
- **Camera zoom** follows `AutkMap.setView` in the [local grammar build](../README.md#testing-an-unreleased-grammar).
  Use levels 0 through 30, including fractional levels. Each level doubles the scale. The map uses 256 CSS pixel
  tiles and takes the viewport height and field of view into account. To frame a flat map automatically,
  use `ak.Camera(fit_bounds=True)`. The map fits the first layer before applying pitch and bearing.
  Leave out zoom, center and route when fitting.
  For a workspace in degrees (`EPSG:4326`), set an explicit zoom. Try `ak.Camera(zoom=11.6)` for Manhattan.
  The old workaround of zoom 26 now gives a close-up. For a Mercator map 600 CSS pixels high with the default
  field of view, adding about 3.5 to the old level preserves framing. Keep relative tour steps unchanged.
- **`Compute.gpgpu` without `output` adds its result to the source table** (`properties.compute.<name>`); with `output`, it makes a new table and leaves the source as it was. `Compute.render` always makes a new table.
- **Links highlight by default.** Use `action="filter"` to restrict the target to matching rows in the local grammar build.
- **Give plots in a grid a `width` and `height`** (pixels) so they fit their cells.
- **What the grammar has no field for is reported with a `UserWarning` and left out**, for example `strokeWidth`, or sizing or opacity driven by a field.
- `metadata` (title, ...) is for the page that shows the spec and is not serialized.

## Point radius units

With the local grammar build, `ak.Layer(stops, point_size_units="planar").style(size=450)`
passes a radius of 450 workspace units directly to autk-map. By default `size` is a radius
in meters on the ground. Mercator maps convert that radius at the latitude of the layer's center.

## Bubble, density, pie and donut charts

The [four-chart example](../examples/python/chart_families.py) uses the local grammar build.
Each bubble represents a park, with tree count controlling size. The density curve estimates
the distribution of park areas. Pie slices count parks and donut slices sum visits.

```python
ak.Bubble(parks, "area", "visits", "trees")
ak.Density(parks, "area", bandwidth=2, points=48)
ak.Pie(parks, "district")
ak.Donut(parks, "district", "visits")
```

For [linked tables](../examples/python/table_click.py), pass
`column_formats={"shape_area": ",.0f"}` to `ak.Table` to round displayed values and group
thousands. Use the original column name even when changing the header with `axis_labels`.
For [roads](../examples/python/temporal_events_click.py), `ak.Layer(roads, width_scale=2.5)`
multiplies each road's native width. Use it alone, without `width` or `width_by`.

## Grouping, ranking and annotations

These examples use the [local grammar build](../README.md#testing-an-unreleased-grammar).
In [plot_options.py](../examples/python/plot_options.py), the first chart groups stores by city
and explicitly orders the days. The second removes zero sales before ranking stores.

```python
grouped = ak.Barchart(sales, "day", "amount", group_by="city", name="grouped",
                      scales={"x": ["Tue", "Mon"], "y": [0, 50]})
ranked = ak.Barchart(sales, "store", "amount", selection=ak.point("ranked"),
                     filter={"attribute": "amount", "op": ">", "value": 0},
                     top_k={"k": 1, "others": "Rest"})
```

Clicking **Rest** selects the original rows behind that bar. Use an integer such as `top_k=5`
to keep only the highest bars. Supply a list or tuple of filter clauses to combine conditions.
Membership filters accept lists or tuples for `value`. Tuples serialize as JSON arrays.
For annotation colors, supply six hex digits after `#`, for example `"color": "#384859"`.
Grouping cannot be combined with `color` or `top_k` on the same plot.

[noise_series.py](../examples/python/noise_series.py) links a time series to a hexbin chart.
It reads hourly observations with `series="hourly"`, separates weekdays and weekends with
`group_by="group"` and marks the overnight period, mean and weekend peak with a band, line and point.
For a scatterplot, use `annotations=[{"id": "trend", "type": "line", "fit": "linear"}]`
to fit a regression line.

## Local PBF filters and RGB rasters

With the [local grammar build](../README.md#testing-an-unreleased-grammar), combine
`pbf_file_url` with `tag_sets=[ak.TagSet("cafes", "points", ["amenity=cafe"])]`.
Use `osm.tag_set_source("cafes")` to name the layer. See [Monaco](../examples/python/monaco_pbf.py).

Use `ak.Layer(image, rgb_bands=("band_1", "band_2", "band_3"))` for a true-color image.
To decode classes, set `resample_method="nearest"` on the GeoTIFF and add a dictionary of class
names to distinct source colors such as `rgb_palette={"Water": "#0000ff", "Park": "#00aa00"}`.
[Lisbon](../examples/python/lisbon_raster.py) demonstrates both modes and a scalar population grid.

## District and taxi examples

With the [local grammar build](../README.md#testing-an-unreleased-grammar), use
`ak.Boxplot(neighborhoods, "cdta2020", "shape_area", selection=ak.point("districts"), hover=True)`
to compare areas by district. [The complete example](../examples/python/boxplot_district.py)
links each box to neighborhoods on the map.

[Airport trips](../examples/python/airport_trips.py) compares median durations by pickup hour and
15-minute duration shares for two airports. The last bin includes trips lasting 120 minutes or more.
[Taxi cohorts](../examples/python/taxi_cohorts.py) uses a shared table for weekday and weekend plots
so clicking an hour highlights trips in both. Both scripts open on the Gallery’s default routes.
Use `airport_spec(destination=162)` or `route_spec(pickup=87, destination=230)` to switch routes
by numeric TLC zone ID. The bundled CSV covers all 35 Gallery routes.

For interactive maps and route controls, open [taxi_routes.ipynb](../examples/jupyter/taxi_routes.ipynb)
with the widget dependencies installed and run the cells in order. The notebook uses the local
grammar build, a live Python kernel and WebGPU for the maps. Double-click a selectable zone or
use the dropdowns. Brush the airport timeline to recompute duration shares from the trips in the
selected hours. Clearing the brush restores all trips. Changing the route clears the selection.
### Standalone taxi dashboards

From the repository root with the [local grammar build](../README.md#testing-an-unreleased-grammar),
generate two pages with the same route menus, zone picking and linked plots.

```sh
python examples/taxi/export.py dist/taxi
```

Open `dist/taxi/taxi-airports.html` or `dist/taxi/taxi-cohorts.html` in a WebGPU browser.
The pages embed the chart data, map boundaries and widget bundle. They need network access for
DuckDB runtime assets. No Jupyter kernel or local web server is required after generation.

The [taxi exporter](../examples/taxi/export.py) builds specs for the available routes and includes
browser handlers for these particular dashboards. The ordinary `ak.to_embedded_html` function
continues to export one spec without Python widget observers.

## Linked plots and filters

With the [local grammar build](../README.md#testing-an-unreleased-grammar), a brush can filter a table and
a map together. Use a GeoJSON source with the fields shown below.

```python
brush = ak.interval("area_brush")
points = ak.Scatterplot(areas, x="shape_area", y="shape_leng", selection=brush)
details = ak.Table(areas, columns=["ntaname", "shape_area"], name="details")
layer = ak.Layer(areas, id="districts")
spec = ak.Spec(
    data=[areas],
    views=[ak.Map([layer]), points, details],
    links=[ak.Link(brush, details, action="filter"), ak.Link(brush, layer, action="filter")],
)
```

Filters on the same target intersect. Clearing a brush removes only its filter. Independently hidden
map features stay hidden. Even when a table shows a subset, its selections report original row positions.

Omit `action` to highlight. Pass the target plot, its selection, or its id. A layer wins a name collision,
so pass the plot object to disambiguate. Direct plot links and filters require the same table and workspace.
Each gesture travels one link. For two-way highlighting, add a link in each direction. Enable `hover=True`
on the source to forward temporary highlights. Hover leaves filters unchanged. See
[two_linked_plots.py](../examples/python/two_linked_plots.py) for a scatterplot and clickable histogram.

## Live map controls

With the [local grammar build](../README.md#testing-an-unreleased-grammar), add controls to a map
as in [layer_opacity.py](../examples/python/layer_opacity.py).

```python
view = ak.Map(
    layers=[ak.Layer(neighborhoods, id="areas").style(stroke="#193675")],
    params=[
        ak.MapParam("Style", "style", "google"),
        ak.MapParam("Area opacity", "opacity", 0.30, layer="areas"),
        ak.MapParam("Show borders", "showBorders", True, layer="areas"),
    ],
)
```

Each name labels one control. Choose a unique name and one control per property on each layer.
Use the layer id or, when omitted, the source table name. Style affects the whole map and accepts
`google`, `apple`, `osm`, `light` and `dark`. Opacity ranges from 0 to 1. A parameter's initial value
takes precedence over a static setting. Edits stay in the browser, preserving the map's camera and
selection without writing to Python. Replacing the spec restores the new spec's initial settings.
The same controls work in exported HTML with inline data or accessible absolute URLs.

## Example styles

Examples come in two flavors. Both build the same `Spec`; they differ in what
the script does when run from the command line.

**Style A (default) — terse `spec.window()`.** The spec is built at module
scope and `spec.window()` opens a native window when the script is run. Best
for small didactic examples; the spec is also importable from a REPL or
notebook.

```python
import pyautark as ak

spec = ak.Spec(
    data=[ak.OSM("osm", geocode_area="New York", area="Financial District",
                 layers=["roads", "buildings"])],
    views=[ak.Map(layers=[ak.Layer("osm_roads"),
                          ak.Layer("osm_buildings")])],
)

if __name__ == "__main__":
    spec.window(height="760px")
```

**Style B — CLI flags via `ak.cli(spec)`.** Use this when the example should
also be runnable from CI to regenerate JSON, validate against the schema, or
emit standalone HTML without needing the `desktop` extra installed.

```python
import pyautark as ak

spec = ak.Spec(...)  # same builder

if __name__ == "__main__":
    ak.cli(spec)
```

Resulting CLI:

```bash
python ex.py                       # opens a window (same as Style A)
python ex.py --output spec.json    # write the UrbanSpec as JSON
python ex.py --html out.html       # write standalone HTML
python ex.py --validate            # validate against the packaged UrbanSpec schema
python ex.py --json                # print JSON to stdout
python ex.py --height 800px        # override window/HTML height
```

Action flags suppress the window. `--validate` can be combined with `--output`
or `--html`.

## Documentation

- **[examples/](../examples/)** - Working examples
  - [simple_geojson_map.py](../examples/python/simple_geojson_map.py) - Basic map
  - [csv_points_map.py](../examples/python/csv_points_map.py) - CSV points + histogram
  - [spatial_join.py](../examples/python/spatial_join.py) - Spatial join workflow
  - [geopandas_workflow.py](../examples/python/geopandas_workflow.py) - GeoPandas workflow
  - [specs/](../examples/specs/) - the same kind of views as UrbanSpec JSON files
- The **pyautark tutorial** (https://github.com/ctsilva/pyautark-tutorial): six notebooks, from data formats to GPU computing
- The UrbanSpec itself: [autk-grammar](https://github.com/urban-toolkit/autk-grammar)

## Design

The Autark Python API follows the Vega-Lite/Altair pattern:

1. Python authors **structured specifications**
2. Specifications **serialize to an UrbanSpec** (JSON)
3. The browser bundle **runs the UrbanSpec with `AutkGrammar`** (autk-db, autk-compute, autk-map, autk-plot)
4. All rendering/compute happens in **WebGPU/DuckDB-WASM**

Benefits:
- Shareable as JSON or HTML
- Jupyter-friendly
- LLM/agent-friendly
- No Python runtime needed for visualization
- One specification and one engine: the UrbanSpec runs in any autk-grammar host

## Testing

```bash
# Run Python tests
python -m unittest discover -s tests

# Type check (pip install -e ".[dev]")
python -m mypy

# Validate examples
python ../examples/python/simple_geojson_map.py --validate
python ../examples/python/csv_points_map.py --validate
python ../examples/python/spatial_join.py --validate
```

## License

MIT License

### Building analysis

The [Lower Manhattan example](../examples/python/building_analysis.py) uses a bundled OSM extract
and the local grammar build. Double-click a building to run the analysis, then double-click empty
space to clear it. The map requires WebGPU. Pass the names of the displayed layers, using the
layer ID when set and the table name otherwise.

```python
analysis = ak.BuildingAnalysis("view_score", "city", "parks", "water")
view = ak.Map(
    [ak.Layer("parks"), ak.Layer("water"), ak.Layer("city", pick=True)],
    building_analysis=analysis,
)
```

The selected building is excluded from the rendered scene. The window mesh uses ten floors
and scores each window by its view of water (20%), parks (35%) and sky (45%). The summary
reports the mean across windows. Use `ak.BuildingAnalysis("visibility", "city")` to color
surrounding buildings by their average visible share from vertical viewpoints instead.
A later pick supersedes an earlier one. Results stay in the browser.

To inspect heights across a selection, use `ak.BuildingAnalysis("summary", "city")`
with a pickable buildings layer. Hover to see its name, height and source. Double-click to
toggle buildings, or use **Clear selection**. The panel reports the share with height data,
the tallest tagged building and the average display height. The calculation includes building
parts, estimates three meters per floor when only levels are available, and uses a 20 m display
height when no tags are available. Try `building_spec("summary")` in the example above.

### Named regions and flows

The [Manhattan example](../examples/python/manhattan_flows.py) uses four illustrative trips offline.
Use the local grammar build and set `show_ui={"selection": True}` to enable the map editor.

- `ak.NamedRegion(name, ring, color)` takes a closed ring of longitude and latitude pairs in degrees.
- `ak.NamedFlow(name, origin, destination, a, b, color)` links two regions by name. The coordinates
  `a` and `b` anchor the arrow. Use a distinct name for each region and flow.
- `ak.FlowData(trips, ("pickup_lon", "pickup_lat"), ("dropoff_lon", "dropoff_lat"))` reads the
  endpoint columns once when the map loads. Pass it as `flow_data` alongside `regions` and `flows` on `ak.Map`.

With arrows present, trips must follow at least one arrow from origin to destination. Remove all arrows
to show trips with either endpoint in a region. Boundary points count. Clear the regions to remove the
point layers. The map draws up to `limit` matching pairs (2,500 by default). Rebuild the map if the
source changes. Editing happens in the browser and leaves the Python spec unchanged.

To link a pickup-hour chart and a duration chart to the map, supply the names of the local hour
(0–23), elapsed seconds and US dollar fare columns in the same table.

```python
flow_data = ak.FlowData(
    trips, ("pickup_lon", "pickup_lat"), ("dropoff_lon", "dropoff_lat"),
    trip_summary=ak.TripSummary("hour", "duration_sec", "fare_usd"),
)
```

The bars show all trips and highlight the share matching your selection. Drag across pickup hours
to narrow the map points, duration highlights and averages. The display limit applies only to
point pairs. Click outside the brush to restore the spatial selection. Moving a region resets
the brush and moves its attached arrows. Without a region or flow, brushing filters the duration
chart and averages across the full table and leaves the map without trip points.

### Basemaps

With the local grammar build, a center and zoom let you open a map without any data tables.
Omit `terrain` for imagery alone. Use `ak.TerrainTiles()` to stream AWS Terrarium elevation
with imagery or vector layers. These providers require network access.

```python
import pyautark as ak

view = ak.Map(
    camera=ak.Camera(center=(-43.1, -22.9), zoom=13),
    basemap="esriWorldImagery",
    terrain=ak.TerrainTiles(),
)
spec = ak.Spec(views=[view])
```

With the [local grammar build](../README.md#testing-an-unreleased-grammar), a flat map can follow a route.
Pass the resulting camera to `ak.Map(layers, camera=camera)` on a Lower Manhattan map.

```python
camera = ak.Camera(route=ak.CameraRoute(
    path=[(-74.0169951, 40.704975), (-74.0164673, 40.7063299), (-74.015177, 40.7099828)],
    bbox=(-74.019, 40.700, -74.003, 40.714),
    drive_seconds=12, turn_seconds=3, rise_seconds=5,
))
```

Use longitude and latitude in degrees. The optional overview bounds run west, south, east, north.
The camera drives, turns and rises over 42, 8 and 20 seconds by default. `eye_height` and `look_ahead`
default to 12 and 45 workspace units. The route sets the whole view, so omit other camera fields.
Dragging, scrolling or using the keyboard on the map stops playback. Select **Replay** to restart.

`Map(basemap=...)` draws web map tiles under the layers, fetched as the camera moves: a preset (`"esriWorldImagery"` for
satellite and aerial imagery, `"openStreetMap"`, `"osmLight"`, `"osmDark"`) or
`Basemap({"urlTemplate": ..., "attribution": ...})`. The first layer, raster terrain or camera sets the origin. The basemap is a row of the layer list (`Basemap(title=...)`), where it can be hidden. Its
title, `Basemap` by default, must differ from the map's layers. Its attribution is shown on the map and must stay
visible; each provider sets its own terms of use. Imagery is the provider's own, with its own capture dates, not the
date of your data.
