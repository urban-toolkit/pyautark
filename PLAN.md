# pyautark Migration Plan

Tracking the retirement of spec v0.1 (Phase 0), the migration of legacy examples (under `.todo/`), and a curated port of
the upstream `@urban-toolkit/autk` gallery to the declarative Python API.

Status legend: `[ ]` todo · `[~]` in progress or covered elsewhere · `[x]` done · `[-]` dropped.

## Phase 0 — Retire spec v0.1; run on UrbanSpec (autk-grammar)

**Done** (branch `feat/urbanspec`, pushed to `urban-toolkit/pyautark`; the grammar changes were merged in autk-grammar
#20, #21 and #22 and released as `@urban-toolkit/autk-grammar` 5.0.0; pyautark now depends on `^5.6.0`)
- The Python builders emit an UrbanSpec (`AutarkSpec.to_dict()`); the widget runs it with `AutkGrammar`. Spec v0.1, its
  runtime, its schema and the throwaway compiler are deleted. `schema/urbanspec.json` is the grammar's generated schema.
- Grammar additions that pyautark needed: `layout`, `camera`, ids and `links[]`, a list of plot targets, `geotiff` and
  `layerType`, render compute and `outputTableName`, `useCentroid` on heatmaps, `pointSize`, `workspace`, `AutkGrammar.destroy()`;
  and the renames `wgslFunction` and `dataRef` / `joinDataRef` (breaking).
- Dropped from the Python API because the grammar has no field for them: `Workspace`, `JSON.flatten`, `GeoTIFF.band`,
  `OSM.coordinate_format`, `Aggregation.as_`, `Layer.type`, the `coordinate_format` of compute passes, `Histogram.y`,
  `to_html` and `runtime_url`. Stroke width has no autk-map support, so `strokeWidth` is reported and left out.
- Examples (`examples/specs`, `examples/python`, `examples/jupyter`) converted and fixed; they validate against the schema.
- The Python-to-UrbanSpec naming table is in `python/README.md`; the analysis notes were removed (see the git history).
- Two things found while writing the tutorial: the camera now turns around the point it looks at, and canvas ids are
  random per run (before, several widgets in one notebook drew into the first canvas).

**Open**
1. [x] **Release of the grammar.** Merged and released as 5.0.0; `autk-runtime/package.json` depends on `^5.6.0`, the latest
   release (5.1 to 5.6 only add options), and `schema/urbanspec.json` is its schema.
   5.0.0 refuses two plots known by one name (a plot without an id is known by its table), so `examples/specs/07-json-data.json`
   gives its plots ids and `AutarkSpec.to_dict()` raises the same error, asking for `name=`.
2. [x] **A browser smoke test in this repo**: `npm test` (Playwright, system Chrome with WebGPU) builds the UrbanSpec of every
   Python example and draws them and `examples/specs/*.json` (46 tests, about 4 minutes), fails on a console or page
   error or a blank map, draws several widgets in one page (the canvas-id regression), and brushes the histogram of
   `14-linked-map-histogram.json` with the real mouse, checking that the selection reaches the model and the same ids
   are highlighted on the map. The two Overpass examples are skipped. It found five examples with broken data paths
   (`/gallery/public/data/...`), a GeoTIFF example that fetched example.com, and a JSON example with no geometry; fixed.
   Since 5.x refuses a raster `getFnv` that names none of the bands, `geotiff_raster_example.py` now draws `band_24`
   (the summer of 2024; it had asked for a `value` band the file does not have). 48 tests pass.
3. [x] **Named areas in the OSM examples.** Only the Overpass examples need the network. `osm_pbf.py` names its area
   ("Financial District", "New York") on purpose, and autk-db finds it among the boundaries of the PBF, offline.
4. [~] **Exercised:** the native window (`make python EXAMPLE=layer_opacity.py` and `scatterplot_click.py`, checked by
   hand) and clicking a plot's marks (`npm test` clicks a scatter plot's point and a table's row, checks the selection
   that reaches Python and the features highlighted on the map, and clicks again to clear it). Clicking on the map is not
   reported to Python yet. **Open:** the two Overpass examples. `AUTARK_NETWORK=1 npm test` runs them; on 2026-11-21
   overpass-api.de answered "at capacity" until autk-db's retries ran out.

## Phase 1 — Loose scripts in `.todo/`

Migrate the modern scripts to `examples/python/`, normalize data paths (`examples/data/...`), reconcile with existing
examples, and decide on the canonical CLI-vs-`spec.window()` style.

**Canonical style decision** — Style A (terse `spec.window()`) is the default for all examples. A small Style B (CLI flags
+ `build_spec()`) subset stays as a teaching reference for users who want to generate JSON/HTML or validate from the
command line. The reusable `ak.cli(spec)` helper centralizes the CLI handling.

- [x] Decide canonical example style — Style A default, Style B subset for teaching
- [x] Add `ak.cli(spec)` helper to `python/pyautark/`
- [x] Document the two styles in `python/README.md`
- [x] `simple_geojson_map.py` (Style B), `csv_points_map.py`, `spatial_join.py`, `geopandas_workflow.py`,
      `osmnx_autark_workflow.py` (Style B), `osm_jupyter_example.ipynb`
- [x] Rewrite `json_data_example.py` and `geotiff_raster_example.py` against the current API
- [-] `test_html_output.py` — drop (hardcoded paths, superseded by smoke tests)

## Phase 2 — Port curated gallery TS examples to Python

`[x]` has an example script in `examples/python/`, built, validated and drawn in Chrome (the OSM ones read the local PBF,
so they need no network). `[~]` marks what the pyautark tutorial (`ctsilva/pyautark-tutorial`) already shows, with no
standalone script yet.

### Map examples

- [~] `geojson-vis` (tutorial 01, 02)
- [ ] `geojson-boundaries-vis`
- [x] `geojson-lines-vis` → `geojson_lines_vis.py`
- [~] `csv-wkt-vis` (tutorial 02)
- [ ] `json-wkt-vis` (see `examples/specs/13`)
- [x] `layer-opacity` → `layer_opacity.py` (OSM from the PBF, neighborhoods at 75%)
- [-] `osm-layers-api` (single area), `-chicago`, `-niteroi`, `-paris`, `-multi` — skipped for now: they query Overpass, which cannot be checked offline (the `bbox` and PBF route is in `osm_layers_workspaces.py` and the tutorial)
- [x] `osm-layers-api-workspaces` → `osm_layers_workspaces.py` (two areas from the PBF, one workspace and one map each; the
      grammar gained `workspace`)
- [~] `osm-layers-pbf` (tutorial 02, 04)
- [~] `spatial-join` (tutorial 03, 04); [x] `spatial-join-near` → `spatial_join_near.py`; `spatial-join-multi` → `spatial_join_multi.py` (two maps side by side, one per count); `spatial-join-buildings` → `spatial_join_buildings.py`
- [~] `heatmap-vis` (tutorial 03, 04); [x] `heatmap-vis-geojson` → `heatmap_geojson.py`
- [x] `compute-osm-function` → `compute_osm_function.py`
- [x] `standalone-geojson-vis` → `standalone_geojson_vis.py`; `standalone-points-geojson-vis` → `standalone_points_geojson_vis.py`

### Plot examples

- [~] `scatterplot-brush`, `histogram-brush` (tutorial 05)
- [x] `scatterplot-click` → `scatterplot_click.py`; `table-click` → `table_click.py`
- [x] `histogram-brush-landuse` → `histogram_brush_landuse.py`; `barchart-click` → `barchart_click.py`
- [-] `histogram-rebuild` — rebuilds a plot imperatively (new bins at runtime); a spec declares its bins

### Compute examples (unblocked: `Compute.render` takes the layer, viewpoint and sampling options)

- [x] `compute-render-osm-sky-exposure` → `sky_exposure.py` (and tutorial 06)
- [-] `compute-render-osm-visibility`, `compute-render-osm-view-score` — both are interactive pipelines: picking a building
      runs a render pass from it, and JavaScript then sums the per-object results into a score and recolors the layer
      (the view score also builds a window layer and a summary panel). A spec has no trigger on a pick and no step that
      combines the per-object results (`compute.render.objects` is an object keyed `layer:id`, which a layer cannot
      color by). What a spec can do is the sky-exposure example. Seen while checking: `building-windows` viewpoints failed
      on the PBF extract ("unsupported part geometry Point"), so that strategy is untested.

### Plots the grammar has and Python now builds

`Barchart`, `ParallelCoordinates`, `Heatmatrix`, `EventSeries` (events bucketed in time) and `Timeseries` (a series per
feature, reduced across features) join `Histogram`, `Scatterplot` and `Table`.

- [x] `heatmatrix-click` → `heatmatrix_click.py`; `parallel-coordinates` → `parallel_coordinates.py`
- [x] `timeseries-click` → `timeseries_click.py`; `temporal-events-click` → `temporal_events_click.py`

## Phase 3 — Data fixtures

Pull a subset of `.todo/gallery/public/data/` into `examples/data/`.

- [x] `mnt_neighs.geojson`, `mnt_neighs_proj.geojson`, `mnt_roads.geojson`, `mnt_pois_proj.geojson`, `noise.csv`,
      `noise_manhattan_clean.csv`, `nyc_neigs.csv`, `parking.csv`, `lower_mnt.osm.pbf`, `niteroi_lst_verao_2001_2024.tif`
- [x] `mnt_neighs_proj_landuse.geojson` (1.4 MB; used by `heatmatrix_click.py` and `histogram_brush_landuse.py`)
- [-] `nit_buildings.geojson` — skip (71 MB)

## Phase 4 — Notebooks + tests

- [ ] Add a matching `.ipynb` in `examples/jupyter/` for every migrated `.py` (or point to the tutorial)
- [ ] Extend `python/tests/test_notebooks.py` to execute new notebooks
- [x] A spec-builder unit test for the examples (`python/tests/test_examples.py` builds each one, checks that it raises no warning)
- [ ] Wire `make verify` to run the new tests

## Phase 5 — Cleanup

- [ ] Remove `.todo/` once Phases 1–4 land
- [ ] Decide what to do with `.todo/gallery/`: drop it, keep only the TS files used as porting references, or keep the
      full Vite app as a contributed gallery
- [ ] Update `README.md` and `python/README.md` to list the new examples

## Phase 6 — Parity with autk-grammar 5.7.0 (pyautark 0.3.0)

Source: the gap report `grammar-pyautark-gap-report.md` (2026-12), which audits the Autark guide, tutorial and gallery
against autk-grammar 5.7.0 and pyautark 0.2.0. Its section 2.2 lists what the grammar already runs and pyautark does
not expose; this phase closes it. Everything below maps to a field of the schema pyautark ships
(`python/pyautark/static/urbanspec.json`, grammar 5.7.0), so no grammar or bundle change is needed. Branch
`feat/grammar-parity`, from `origin/main`.

Each item gets: the builder, unit tests (exact UrbanSpec output, refusals, validation against the packaged schema), a
line in `CHANGELOG.md` and the naming table in `python/README.md`.

### 6.1 Spec and workspaces
- [x] `ak.Workspace(name=None, coordinate_format=..., precision_grid=...)` and `Spec(workspaces=[...])` → `workspaces`
      (fixes the guide's CRS example, which runs in `EPSG:3395` from Python today).
- [x] A spec with no views (load and transform only); `views` becomes optional.

### 6.2 Sources and transforms
- [x] `ak.Sql(name, query, layer_type=None)` → `type: 'sql'`.
- [x] `ak.Update(table, strategy='replace'|'update', rows=... | features=..., id_column=None)` → `type: 'update'`.
- [x] `ak.Drop(table)` → `type: 'drop'`.
- [x] `after='compute'` on `SpatialJoin`, `Heatmap`, `Sql`, `Update`, `Drop` (and sources). The `ValueError` for a join or
      heatmap that reads a compute output stays for the default phase, with a hint to pass `after='compute'`; with it,
      refuse a table whose last pass writes it without `write_back`, as the grammar does at run time.
- [x] `write_back=True` on `Compute.gpgpu` and `Compute.render`; new `Compute.windows` and `Compute.clusters` passes.
- [x] `Aggregation(normalize=True)` on `Heatmap` (5.7.0 takes it; drop the refusal).
- [x] `OSM(tag_sets=[ak.TagSet(name, type, tags)], force_refresh=...)`; refused with a PBF file, as the grammar does.

### 6.3 Maps and layers
- [x] `Map(show_ui=..., highlight_color=..., invalid_value_color=..., terrain=ak.Terrain(source, band=None))`.
- [x] `Map(style={...})`: a dict of the nine colors → `MapStyleColors` (today it is dropped with a warning).
- [x] `Camera(center=(lng, lat), motion=[ak.CameraStep(type, amount, seconds, pan=None)])`.
- [x] `Layer(layer_type=..., pick=..., picked=[...], skipped=[...], legend=..., osm_elements=...,
      buildings_zero_height=..., width_by=..., transfer_function=...)` and `style(stroke=False)`.
- [x] `Scale(catch_all=..., center=..., reverse=..., percentiles=(low, high))` → `catchAllCategory`, `colorMapCenter`,
      `colorMapReverse`, `normalization.lowerPercentile/upperPercentile`.
- [-] A map with only a basemap: checked in the browser, 5.7.0 draws nothing ("Grammar engine produced no data
      context", a blank canvas, with or without `camera.center`). `Map` still requires a layer; moved to upstream.

### 6.4 Plots
- [x] On every plot builder: `axis_labels`, `tick_formats`, `mark_color`, `highlight_color`, `selected` (rows selected
      when drawn, UrbanSpec `selection`), `osm_elements`.
- [x] `color=` and `scale=` (scheme, range or domain, percentile normalization) on `Scatterplot`, `Barchart` and
      `ParallelCoordinates`.

### 6.5 Examples and checks
- [x] Examples for the CRS workspace, SQL → update → drop, write-back then SQL, terrain from a GeoTIFF, camera motion,
      and picked/skipped features; built by `test_examples.py` and drawn by `npm test`.
- [x] `make test-python` and `npm test` pass: 67 browser tests and 109 Python tests (`python/tests/test_grammar_parity.py` validates every new
      field against the packaged schema); the seven new examples were also checked by screenshot.
- Found while drawing them:
  - **EPSG:4326 maps open empty** (upstream: autk-map, or the grammar's first view). The tables load, but the first view
    is fitted in meters, so a map in degrees shows nothing, with no error; `Camera(zoom=26)` shows Manhattan.
    `workspace_crs.py` sets it. Report it upstream; the guide's CRS example likely has the same problem.
  - autk-grammar refuses a layer's `pickedComps` together with a linked plot's `selection`; pyautark now refuses it
    when the spec is built.
  - autk-db moves the rows an `update` changed after the others (`update_drop.py` notes it).
  - The browser test counted the "Made with Autark" credit as a drawn map, so an empty map passed; it now skips it.

### Not in this phase (needs autk-grammar or Autark first)
From section 2.1 of the report; to raise with the grammar authors:
`smoothingSigma` on heatmaps; `tagSets` with a PBF file; streamed terrain tiles; hover events and tooltips in the spec
(the widget's `feature_tooltip` covers Jupyter); `showUi` as an object and the region editor; named selections and
flows; RGB and categorical rasters; plot-to-plot links and `action: 'filter'`; the 18 missing chart types, 7 missing
transforms, `series`, manual `scales`, `filter`, `topK` and annotations; declarative controls (`params`); per-feature
opacity, size and height (still dropped with a warning); a map with only a basemap; click-triggered compute pipelines; `selectFields`, which the
adapters ignore. The report also notes two errors in Autark's `guide/pyautark/index.md` (`max_raster_cells` is
`max_pixels`; `ak.selection()` is `ak.point()` / `ak.interval()` / `ak.multi()`); that page lives in the Autark repo.

## Known gaps

1. **Raster styling** — GeoTIFF layers draw (checked in the tutorial and in `examples/specs/08`). The options the
   grammar offers for rasters (transfer function, color range, center, reverse) are exposed in Phase 6.3.
2. **Stroke width and sizing by a field** — autk-map has no border width, and the grammar has no per-feature size.
3. **The first geometry source is the workspace extent, and later sources are clipped to it** — found 2026-11-06 while
   drawing one layer per class from separate sources. autk-db (`initializeSpatialMetadata`, `db.ts`) takes the first
   geometry-bearing table as the workspace bounds and crop layer, and constrains every table loaded after it. A layer
   that falls outside the first one's polygons is clipped to nothing and draws nothing; the only sign is
   `Invalid Polygon Layer` in the console. So the order of `data` decides what draws, and UrbanSpec has no field to
   name the extent source. Workaround: put a source that covers all the others first (and draw it as a base layer).
   Still to do: confirm that `applyWorkspaceConstraints` is the clip; ask autk-db to warn when constraining removes
   rows; have the grammar warn or throw when `getLayer` returns no features for a source that had some; decide with the
   grammar authors whether UrbanSpec needs an explicit extent marker (for example `workspaceExtent` on a source). Check
   whether `workspace` on sources and maps is a cleaner way to avoid it. Document the order rule in `python/README.md`.
   Example: `~/src/landuse/scripts/autark_pilot.py`.

## Suggested order

Finish Phase 0 (grammar released, smoke test, `bbox` examples), then Phase 3 → Phase 2 (plot builders first, then the
examples) → Phase 4 → Phase 5.
