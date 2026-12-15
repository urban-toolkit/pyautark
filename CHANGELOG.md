# Changelog

Notable changes to pyautark, newest first. Versions follow [Semantic Versioning](https://semver.org/); while the
version is below 1.0, a minor release may change the API.

## Unreleased

### Added

- Fit flat maps to their layers, choose planar point radii and scale road widths with the local grammar build.
- Summarize heights across multiple buildings and clear the selection with the local grammar build.
- Add Bubble, Density, Pie and Donut views and table column formats with the local grammar build.
- Add `trip_summary=ak.TripSummary("hour", "duration_sec", "fare_usd")` to `FlowData` to link
  an hourly brush to trip endpoints, duration bars and average fares with the local grammar build.
- `Map(building_analysis=...)` runs `BuildingAnalysis` on picked buildings with the local grammar
  build. Choose `view_score` for individual windows or `visibility` for surrounding buildings.
- Use `NamedRegion`, `NamedFlow` and `FlowData` with the local grammar build to edit regions and
  filter trip endpoints on a map. Enable the editor with `show_ui={"selection": True}`.
- Maps can start with only a basemap and a camera center and zoom. Add `ak.TerrainTiles()`
  for streaming AWS Terrarium elevation. Both features require the local grammar build.
- Filter local OSM extracts with `tag_sets`. Draw GeoTIFFs with `Layer(rgb_bands=...)` and decode
  categorical images with `rgb_palette`. Both features require the local grammar build.
- Generate standalone airport and fare comparisons with `python examples/taxi/export.py dist/taxi`.
  Map picks, route menus and chart selections work in the browser without a Python kernel.
- Explore all 35 Gallery taxi routes in `examples/jupyter/taxi_routes.ipynb`. Choose zones on
  the map or with dropdowns and brush pickup hours to update airport duration shares.
- Compare distributions with `ak.Boxplot(source, x, y)` using the local grammar build.
  New examples cover district area statistics, airport travel times and weekday versus weekend taxi fares.
- Group bars, scatterplots and time series with `group_by`. Set axis domains with `scales`, add
  `annotations`, filter rows with `filter` and rank bars with `top_k`. Use `ak.Hexbin` for
  two-dimensional counts. These features require the local grammar build.
- Link plots directly with `ak.Link(selection, target_plot)`. Choose `action="filter"` for a plot or vector
  layer to show matching rows. Earlier versions rejected filter links. Requires the local grammar build.
- `Map(params=[...])` accepts `MapParam` controls for style presets, layer opacity and borders in the widget
  and standalone HTML. Requires the local grammar build.
- `Camera(route=ak.CameraRoute(...))` follows a street path, turns and rises to an overview. The widget offers Replay.
  This requires the local grammar build.
- Plots accept `hover=True` for temporary highlighting in both directions on linked maps with the local grammar build.
- `Heatmap(smoothing_sigma=...)` smooths every band in grid-cell units. Requires the local grammar build.
- Map controls can be configured independently with `show_ui={"legend": False, "menu": True}`.
- Plots accept `width="auto"` to follow the width of their container.
- Compare all 39 Autark Gallery examples with the Python implementations in 53 benchmark cases.

What autk-grammar 5.7.0 runs and pyautark did not expose (the gap report's section 2.2):

- `Spec(workspaces=[ak.Workspace(coordinate_format, precision_grid, name)])`: a workspace's CRS and grid.
- A spec without views, to load and transform tables only.
- `ak.Sql`, `ak.Update` and `ak.Drop` sources; `after="compute"` on them and on `SpatialJoin` and `Heatmap`;
  `write_back=True` on compute passes; `Compute.windows` and `Compute.clusters`.
- `OSM(tag_sets=[ak.TagSet(...)], force_refresh=...)` works with Overpass. Local PBF tag sets require the local grammar build.
- `Map(show_ui, highlight_color, invalid_value_color, terrain=ak.Terrain(...))` and `Map(style={...})` with a style's
  nine colors; `Camera(center=..., motion=[ak.CameraStep(...)])`.
- `Layer(layer_type, pick, picked, skipped, legend, osm_elements, buildings_zero_height, width_by,
  transfer_function=ak.TransferFunction(...))` and `style(stroke=False)`.
- `Scale(percentiles, catch_all, center, reverse)`.
- On every plot: `axis_labels`, `tick_formats`, `selected`, `mark_color`, `highlight_color`, `osm_elements`;
  `color` and `scale` on `Barchart` and `ParallelCoordinates`, `scale` on `Scatterplot`, `title` and `margins` on
  `Table`.
- Examples: `workspace_crs`, `sql_tables`, `update_drop`, `write_back_sql`, `terrain_raster`, `camera_tour`,
  `picked_hidden`.

### Changed

- A histogram with `ak.point()` now emits `click` instead of `brushX`. Use `ak.interval()` for range brushing.
- Plot annotation colors require `#rrggbb`. Filter tuples serialize as lists.
- `Camera(zoom=...)` now matches `AutkMap.setView` at levels 0 through 30 with the local grammar build.
  Choose new zoom levels for existing views. For example, `simple_geojson_map` moved from 13 to 15.5
  and `workspace_crs` from 26 to 11.6. See the [camera notes](python/README.md#names-and-rules).
- `Aggregation(normalize=True)` is accepted on a `Heatmap` (it was refused).
- A `Map(style={...})` is written to the spec instead of dropped with a warning.
- A source that reads a compute pass's table is checked against every pass, wherever it is listed, and the error says
  to use `after="compute"`.
- The browser test no longer counts the "Made with Autark" credit as a drawn map.
- The widget uses Autark `5.0.0` and an [unreleased local grammar](README.md#testing-an-unreleased-grammar).
  Published grammar `5.7.3` remains the npm pin. A build with that version now stops before overwriting the widget.

## 0.2.0 (2026-12-04)

Runs on Autark 5 (`5.0.0-rc.2`) and autk-grammar `5.7.0`, the grammar release built on it.

### Added

- `Map(basemap=...)` and `Basemap`: web map tiles under the layers, from a preset or a custom tile URL with its
  attribution.
- `Scale(colors=...)`: a categorical layer's own colors, one per domain entry.
- `hidden` widget trait: hide features of a table without rebuilding the map.
- `feature_tooltip` widget trait: a tooltip beside the pointer for the features of a table.

### Changed

- The widget bundle is built on Autark `5.0.0-rc.2` and autk-grammar `5.7.0`.
- `Scale` takes a `scheme` or `colors`, not both.
- A basemap needs a title, and its title cannot be that of a layer.

### Fixed

- A link that names a layer present on several maps resolves to the layer of one map.
- Generated map ids no longer collide with explicit map names.
- The UrbanSpec schema ships inside the package, taken from the grammar the widget is built with.
- The native window serves only the datasets a spec declares, relative paths included.

## 0.1.0 (2026-11-29)

First release on PyPI.

### Added

- Python builders that emit an UrbanSpec, run in the browser by autk-grammar, in Jupyter (anywidget), a standalone
  HTML file, or a native window (pywebview).
- Plot builders for bar charts, parallel coordinates, heat matrices, event series and time series.
- `Layer(visible=False)`: a layer that is loaded but not drawn.
- `title` and `margins` on `Histogram` and `Scatterplot`.
- `pick` and `picked` widget traits, to report what is picked on the map.

### Changed

- The Python package is imported as `pyautark` (`import pyautark as ak`); it was `autark`.
- Spec v0.1 and its runtime are gone; UrbanSpec is the only specification.
