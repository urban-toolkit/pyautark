# pyautark Migration Plan

Tracking the retirement of spec v0.1 (Phase 0), the migration of legacy examples (under `.todo/`), and a curated port of
the upstream `@urban-toolkit/autk` gallery to the declarative Python API.

Status legend: `[ ]` todo · `[~]` in progress or covered elsewhere · `[x]` done · `[-]` dropped.

## Current status · 2026-12-14

The goal is to close the gaps against Autark 5.0.0 and submit coordinated changes for maintainer review.
The earlier phases below record the migration history. Phases 8–12 track current verification and delivery.

| Area | Evidence | Remaining work |
| --- | --- | --- |
| Gallery | All 39 examples passed in one benchmark run (53 cases including variants). | Repeat on the released grammar before merging. |
| Fidelity | T04, P02 and P08 have automated visual comparisons against JS. D06 compares geometries and B03 compares raster values and RGBA buffers. | Other views and gestures remain unmeasured. |
| Tutorial and Guide | Six notebooks ran in order. The [inventory](parity.csv) identifies 50 tutorial figures and 105 Guide components. | Resolve substitute exercises and unverified operations. Guide browser behavior remains open. |
| Local builds | 135 Python tests and 93 offline widget browser tests passed. The grammar build passed schema and unit tests. | Run the full grammar browser suite and verify the release pin from a clean install. |

**Next up** is coordinated review (Phase 10). Request a grammar release from Fabio and copy Marcos. Fabio will choose the version.
Keep further feature expansion on hold.
Visual fidelity, live controls and the remaining chart types are separate work.

**Dependency status.** The Python branch uses the [local grammar build](README.md#testing-an-unreleased-grammar).
A fresh `npm ci` restores 5.7.3. The widget build rejects that version before touching packaged files.
[Grammar PR #53](https://github.com/urban-toolkit/autk-grammar/pull/53) and
[draft pyautark PR #11](https://github.com/urban-toolkit/pyautark/pull/11) are open for review.
See the [updated gap report in Portuguese](tests/parity/gap-report-pt.md).

## Phase 0 — Retire spec v0.1; run on UrbanSpec (autk-grammar)

**Done** (branch `feat/urbanspec`, pushed to `urban-toolkit/pyautark`; the grammar changes were merged in autk-grammar
#20, #21 and #22 and released as `@urban-toolkit/autk-grammar` 5.0.0; the current pin is in `autk-runtime/package.json`)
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
- [x] `layer-opacity` → `layer_opacity.py` (OSM from the PBF, adjustable building and neighborhood opacity)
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
not expose; this phase covers the supported builder options. Everything below maps to a field of the schema pyautark ships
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
- [x] `OSM(tag_sets=[ak.TagSet(name, type, tags)])` works with Overpass and, with the local grammar build,
      PBF extracts. `force_refresh` affects only the Overpass cache.

### 6.3 Maps and layers
- [x] `Map(show_ui=..., highlight_color=..., invalid_value_color=..., terrain=ak.Terrain(source, band=None))`.
- [x] `Map(style={...})`: a dict of the nine colors → `MapStyleColors`.
- [x] `Camera(center=(lng, lat), motion=[ak.CameraStep(type, amount, seconds, pan=None)])`.
- [x] `Layer(layer_type=..., pick=..., picked=[...], skipped=[...], legend=..., osm_elements=...,
      buildings_zero_height=..., width_by=..., transfer_function=...)` and `style(stroke=False)`.
- [x] `Scale(catch_all=..., center=..., reverse=..., percentiles=(low, high))` → `catchAllCategory`, `colorMapCenter`,
      `colorMapReverse`, `normalization.lowerPercentile/upperPercentile`.
- [x] B01 supports a basemap without data layers when the camera supplies its center and zoom.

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
  - **EPSG:4326** can open empty with the default fit. The local web map zoom adapter frames Manhattan
    at `Camera(zoom=11.6)` in `workspace_crs.py`.
  - autk-grammar refuses a layer's `pickedComps` together with a linked plot's `selection`; pyautark now refuses it
    when the spec is built.
  - autk-db moves the rows an `update` changed after the others (`update_drop.py` notes it).
  - The browser test counted the "Made with Autark" credit as a drawn map, so an empty map passed; it now skips it.

### Known gaps and workarounds

- **Workspace clipping.** The first polygon source can clip later layers. In the taxi examples this
  left only slivers of the selectable zones. [TaxiZones](examples/taxi/routes.py) loads an undrawn
  citywide extent first. Browser tests check visible fills and a double-click in Midtown Center.
  A general warning for clipped geometry and an explicit extent option remain open.
- **Styling and events.** Per-feature opacity, size and height, stroke width, declarative map tooltips,
  general selection SQL and `selectFields` still need work. Jupyter supports `feature_tooltip`.
- **Guide corrections.** The local website branch corrects the old `max_raster_cells` and
  `ak.selection()` names. The Python API uses `max_pixels` and `ak.point()`, `ak.interval()` or `ak.multi()`.

## Phase 7 — Consolidate the runtime for 0.3.0

- [x] Pin Autark 5.0.0 and grammar 5.7.3 in the runtime manifests. The local widget and schema
      include unreleased grammar changes. Only a later published pin can reproduce those artifacts.
- [x] Support independent menu and legend visibility and automatic plot width. Test a horizontal layout on resize.
- [x] Chrome on 5.7.3 still requests no basemap tiles with empty layerRefs, even with an explicit center.
      The local adapter supports basemap-only maps with a center and zoom. The workspace_crs
      example uses web map zoom with the local adapter.
- [x] Verify normalization in Chrome. The heatmap test compares all 900 cells with the min-max
      transform of the raw counts, with absolute error below 1e-6.
- [x] Run `make verify`, `make test-python` and `npm test` on the local grammar with Python 3.10+.
- [ ] Exercise the network-dependent examples separately with `AUTARK_NETWORK=1 npm test`.
- [ ] Review the branch against main and publish release notes after integration.

## Phase 8 — Measure parity against JavaScript

[parity.csv](parity.csv) tracks Python coverage. The reference is Autark 5.0.0
(`27750076fdacf02151cc8eb27947717d54d32c59`). Gallery IDs and paths come from `gallery/catalog.ts`.
Tutorial IDs with two-digit suffixes follow the order of the example figures in each HTML file.
The Gallery has 39 entries. Documentation at `autarkjs.org@0f3465d5` supplies 50 tutorial figures,
98 Guide playgrounds and seven API tab groups. Five figures retain section IDs from the gap report.
The [53 historical Guide assessments](tests/parity/guide-report.csv) are archived separately.

The report columns preserve historical assessments from sections 3 and 5. Blank means no individual rating.
Use the detailed Gallery lists when the summary totals disagree. The remaining columns track this branch.
Run `python3 tests/check_parity.py` to validate IDs, source counts and evidence paths.
Mark each dimension independently as `unknown`, `pass`, `partial`, `fail` or `n/a` and cite evidence for each assessment.

| Dimension | Evidence required |
| --- | --- |
| api | A Python builder or example expresses the requested operation. |
| execution | The corresponding example completes without errors in the browser. |
| data | Compare tables, rasters or feature values on identical input with documented tolerances. |
| visual | Compare against JS at the same viewport, camera, data and scale. |
| interaction | Replay the same gestures and compare selections and resulting state. |

- [ ] Start with the CRS, SQL, update/drop, picked/skipped, terrain and write-back examples.
      Match their input and output to the Guide before recording execution or fidelity.
- [x] Add all 39 Gallery examples to the [browser benchmark](tests/parity/README.md). The first 13 cover D03,
      I02–I03, S03–S04, T04, A04, P02 and P08–P12. D06 and B03 add five query and raster variants.
- [x] P01 and P03–P07 match plot data and linked feature IDs. P05 also matches formatted cells.
      P07 checks road widths and thematic values for roads and neighborhoods in separate runs.
      Reverse map events are simulated. Visual comparisons remain open.
- [x] D01, D02 and D04 cover projected points, lines and polygons, two Chicago projections
      and London CSV/JSON imports. Use planar radii and explicit camera fitting where the Gallery does.
- [x] I01 compares all building tooltips and multi-selection heights. The widget also passes a
      pointer test covering a double-click, hover and clear.
- [x] S01 matches the resolved palettes, domains and thematic values of four Berlin scales.
- [x] A01–A03 compare single, chained and proximity joins. A03 matches values by feature ID.
- [x] A05 and A06 match GPU results for neighborhood compactness, road lengths and sky exposure.
- [x] B01–B02 and T01–T03 match the initial center and rounded camera distance with local tile responses.
      All three vector cases match the five layer counts. Live providers and interactive view changes remain untested.
- [x] A07 and A08 match the Gallery scores and thematic buffers after two building picks. The benchmark
      sends click events. A separate browser test double-clicks a building and clears the pick.
- [x] A09 matches all selected trip rows against Gallery SQL. Moving Midtown changes 338 trips to 217.
      Removing the arrow selects 7,871 trips. Clearing both regions removes the overlays.
      The linked charts match totals, selected shares, average fares and durations. A separate offline
      test drags Midtown with the mouse, verifies the resulting trip and checks brush clearing.
- [x] D06 matches the Monaco extract for tags, named place and bounding box. The custom query returns
      27 cafés and 1,178 roads. A separate grammar test checks that no Overpass request is made.
- [x] B03 matches the population and land-cover rasters across 43,621 cells each. Compare the numeric
      values and RGBA buffers and check the opacity slider. A separate test checks direct RGB channels.
- [x] With the local smoothing adapter, A04 matches all 18,000 cells across the two Gallery resolutions.
- [ ] Pin a published grammar with web map zoom, camera fitting, planar point sizes, building summaries, smoothing, linked hover, camera routes, map controls, plot filtering, additional chart types, PBF tag sets, RGB rasters, streaming terrain, named selections, trip summaries and building analysis. Rebuild the widget before release.
- [x] Verify P02 hover in both directions, clearing and brush preservation against the Gallery.
- [x] Match the I03 drive, turn, rise and replay across nine sampled camera poses.
- [x] Check T04 terrain camera distance and sampled image differences against the Gallery at zoom 13.
- [x] Check P09 brush, hover and bin clicks against JS. Test intersecting filters and row identity separately.
- [ ] Compare the full Gallery UI separately.
- [x] Run six Python notebooks in order, preserving cell state within each lesson.
- [x] Record unmeasured examples separately from absent features. Keep each dimension unknown until tested.

## Phase 9 — Extend grammar and Python together

For each addition ship the schema, adapter, Python builder, example and regression test together.
Target versions below are provisional.

1. **0.4** — Direct plot links and selection filters are implemented locally. S03 and S04 support live style, opacity and
   border controls in the widget and exported HTML. General parameter bindings remain open.
2. **0.5** — Grouped series, domains, annotations, top-K, row filters and hexbins are implemented locally.
   P10 matches report membership, hourly rates and linked selections. P08 matches district statistics and plot-to-map gestures.
   P11 and P12 match the default chart data and one route change each. The notebook and standalone taxi pages
   support zone picking, route controls and P11 brushing. Full visual comparisons remain open.
3. **0.6** — Complete the remaining data, map and compute work in this order.
   - [x] D06 — [Local PBF tag sets](examples/python/monaco_pbf.py).
   - [x] B03 — [RGB images and categorical land cover](examples/python/lisbon_raster.py).
   - [x] B01 and T01–T03 — Imagery-only maps, elevation tiles and terrain with vectors or imagery.
   - [x] A09 — [Named regions and flows](examples/python/manhattan_flows.py). Verify membership and counts after edits.
   - [x] A09 — Link hourly brushing, duration bars and fare summaries to the selected trips. Verify editor gestures.
   - [x] A07–A08 — [Compute window scores and visibility on building picks](examples/python/building_analysis.py).
   - [x] Add [bubble, density, pie and donut charts](examples/python/chart_families.py).
         Verify bubble selection and sizes, density integral, category counts and weighted totals.
   - [ ] Review general controls and remaining chart types (area, calendar, chord, ECDF, Pareto,
         radar, Sankey, stacked bar, sunburst, treemap, violin and waffle).
4. **0.7** — Design a stateful session for inspection, SQL and incremental updates. Establish ownership and
   cleanup of browser resources and the cost of transferring results before committing to a public API.
5. **1.0** — Review compatibility and publish measured coverage with known limitations.

## Phase 10 — Prepare coordinated pull requests

Open PRs at the end of implementation. Keep the dependency order visible to reviewers.
Do not commit or push without explicit authorization.

### Review checklist

- [x] Record the grammar revision and working changes, reproduce the local archive and verify
      its schema and bundle. Prevent an install of published 5.7.3 from silently overwriting them.
- [x] Reconcile the changelog with the installed grammar. Document zoom migration, histogram
      point selection and filter links. Verify tag sets, annotation colors, filters and link collisions.
- [x] Trace new fixtures to upstream files. Record attribution, terms and any unresolved permissions.
- [x] Document both NYC TLC derivatives, their FOIL history, [NYC Open Data reuse terms](https://www.nyc.gov/opendata/get-started/FAQs) and [fixture preparation](examples/data/README.md#taxi-data-and-reuse).
      [Fixture provenance](examples/data/README.md) includes a reproducible check of all five inputs.
- [x] Document the external Gallery checkout and how to provision it in CI.

### Local reproduction evidence

The [snapshot helper](scripts/build_local_grammar.py) captured the dirty `feat/heatmap-smoothing`
worktree at `5359b9531e4cea85feed6128549aa2145cd5d9c4`, including six new adapter modules.
The same changes are now committed locally at `9487da9888e5aacc799ebfb25600204fa3da279c`.
The source patch SHA-256 is `3dae59f9647564b8cafdf167df2b286c7e02c5ac74eaf978477c93ad0e0a79b9`.
Replaying from the same base with Node 24.20.0 and npm 11.19.0 reproduced the archive
[documented here](README.md#testing-an-unreleased-grammar). A clean temporary pyautark
install refused published 5.7.3 before changing either asset. The replayed archive passed
`make verify` and reproduced the widget and schema byte for byte. The saved patches are
local and ignored by Git. They do not replace the upstream grammar review and release.

The grammar adapter built identically with Node 22.23.2 and 24.20.0. Both passed lint,
type checking, 65 Gallery schema cases and the unit suite. The original two-floor window
test lost the WebGPU device on Apple Metal, including on unmodified upstream `5359b95`.
A smaller Wall Street query retains roads and both floors and checks that windows belong
to multiple buildings. This test change left the adapter archive byte for byte identical.
The larger workload remains a separate issue for upstream investigation.

The complete pyautark run passed 135 Python tests, 93 offline browser tests, 17 example
schema checks and 53 Gallery cases. The pre-Phase 11 inventory covered 142 rows. At that point only T04
had an automated image comparison. The network-dependent Overpass tests were excluded.
A browser regression verifies that an object link to an unnamed plot filters the plot while
the map layer sharing its table name remains visible. A string target still selects the layer.

### Review units

1. The four Phase 6 commits through `4b1c7c1` passed `make verify` and 109 Python tests in
   isolation on Autark 5.0.0-rc.3 and grammar 5.7.0.
2. Changing only the runtime manifest and lockfile to published Autark 5.0.0 and grammar
   5.7.3 also passed both checks. Keep the old camera values in this unit.
3. In Chrome at 1000 × 760, zoom 15.5 in `simple_geojson_map` yielded camera distances of
   221 on the published grammar and 3,099 locally. In `workspace_crs`, zoom 11.6 yielded
   3,299 and 0.416 respectively, in degrees. Keep the new zoom values
   with the grammar-dependent Python and widget changes.
4. Review the benchmark, dashboards and taxi fixtures separately. Before this patch the
   isolated build passed `make verify` and 133 Python tests. Both taxi dashboard cases
   passed again after updating the attribution.

Local commits separate the generated grammar assets, Python feature families, taxi examples
and benchmark. Keep the local critique and draft files out of the PR. Replace the local
assets with a build from the released grammar before merging.

- [x] Review both diffs against their local `origin/main` bases (grammar `5359b95`, pyautark `ab5b3eb`). Check for unrelated files, generated artifacts,
      fixture provenance, licensing and compatibility with existing specs, particularly camera zoom.
- [x] Run grammar builds, lint, schema and unit checks plus focused browser tests. Verify pyautark
      using the matching archive with `make verify`, `make test-python`, `npm test`,
      `npm run test:parity` and `python3 tests/check_parity.py`.
- [~] The full grammar browser run passed 192 of 193 cases. The revised window test
      passed individually. The second full run stopped after 80 passes.
- [x] Open the **autk-grammar** PR first with schema, adapter, examples, tests and migration notes.
- [x] Submit the **pyautark** changes in the review units above. Link the grammar PR and
      document how to reproduce the local build while its release is pending.
- [ ] Coordinate the adapter release with Fabio, copying Marcos. The upstream publish workflow runs after
      successful CI on a push to main and skips an already published version such as 5.7.3.
- [ ] Before merging pyautark, pin the released grammar, refresh the lockfile, rebuild the bundled widget
      and schema together, and repeat verification from a clean install. Record any remaining limitations.

## Phase 11 — Measure linked views and tutorial coverage

See the [measurements and reproduction steps](tests/parity/phase11.md) and [inventory](parity.csv).

- [x] Verify the five report-only figures and replace grouped Guide ratings with individual source references.
- [x] Run the six [Python lessons](https://github.com/ctsilva/pyautark-tutorial) in order.
      Across 37 widgets, check the revised table layouts and document differences from the website.
- [x] Build and validate all 56 Guide playgrounds with Python tabs. Leave browser execution unknown.
- [x] Compare P02 and P08 after interaction in JS, grammar and Python. Fix camera fitting and
      widget sizing. Both sampled maps matched exactly and both chart errors were below 0.011.

Phase 12 adds a fixed region query and native editor. Series selection shares and Guide
browser comparisons remain open. A missing Python tab alone says nothing about API support.
The grammar release
and clean-install verification remain tracked in Phase 10.

## Phase 12 — Reconcile the gap report and the user-facing examples

- [x] Map the 23 shared findings, nine Python findings and original recommendations to
      [current evidence](tests/parity/gap-report-pt.md). Preserve execution and fidelity as separate measures.
- [x] Add mixed WKT input, GeoTIFF tags, a named workspace, a spatial query and the native
      region editor in the tutorial. Align the noise heatmap settings. The six lessons now contain
      39 widgets. Of 50 reference exercises, 25 ran directly, 17 partially and eight remain unverified.
- [x] Update 17 pages on the website branch `docs/pyautark-parity`. The embedded
      runtime stays on pyautark 0.2.0 and grammar 5.7.0. Two separate preview examples validate locally.
- [x] Correct the two type errors in map selection validation. Python 3.12 mypy passed all 13 files locally.
- [x] Prepare the [tutorial preview](https://github.com/ctsilva/pyautark-tutorial/tree/preview/grammar-parity) and Guide against the revised widget.
- [ ] After the package release, replace the preview Git pins with the released dependency.
- [ ] Finish the Phase 10 release steps. Grammar PR #53 passed its three CI checks.
      The schema comparison on draft PR #11 needs a matching grammar dependency.
      Keep the check enabled and let Fabio choose the release version.
