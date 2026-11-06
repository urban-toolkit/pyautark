# pyautark Migration Plan

Tracking the migration of legacy examples (under `.todo/`) into the main repo,
plus a curated port of the upstream `@urban-toolkit/autk` gallery to the
declarative Python API.

Status legend: `[ ]` todo · `[~]` in progress · `[x]` done · `[-]` dropped.

## Phase 0 — Retire spec v0.1; run on UrbanSpec (autk-grammar)

**Goal:** delete spec v0.1 and pyautark's own runtime. The Python builders emit an
UrbanSpec directly, and the widget runs it with `AutkGrammar`. One spec, one engine.

**Rules** (from the maintainer): no conversion layers in the final code (no
envelope, no side channel, no compiler in the runtime path); what UrbanSpec lacks
is added to the grammar, not kept next to it; nothing is committed or pushed until
asked. The grammar changes are assumed accepted by Fabio (the message was sent;
no answer yet). Each change stays independent so one can be dropped if refused.

The Python-to-UrbanSpec naming table is in `python/README.md`. The earlier analysis notes (mapping, the 4.1.1 upgrade
run, the messages to the grammar authors) were removed once the work was done; they are in the git history of this branch.

**Done** (all local and uncommitted; branch `chore/autark-4.1.1`)
- [x] Map v0.1 to UrbanSpec field by field
- [x] Bump the runtime to Autark 4.1.1; checked in Chrome with WebGPU: no example regressed
- [x] Runtime shell on `AutkGrammar` (`autk-runtime/src/grammar-widget.ts`, ~70 lines): takes a plain UrbanSpec,
      creates one canvas per map and one div for plots. `widget.ts` picks it when the spec has no `version`.
      Verified in Chrome on specs 03, 04, 05, 07, 09, 10, 11, 12, 13 (09 and 10 after declaring their CRS)
- [x] A throwaway compiler, `python/autark/urbanspec.py` (+ 28 tests), only to convert the old example JSON once

**To do, in order**
1. **Grammar additions** (autk-grammar, one commit each, additive unless marked):
   - [x] `layout` (top level) and `camera` (on a map), so the shell reads them from the spec itself.
         Local branch `feat/pyautark-additions` in `~/src/autk-grammar` (uncommitted): types, adapter (`camera`),
         schema tests. Shell reads `layout`; checked in Chrome (two maps side by side; camera tilt and rotation).
         Camera framing is crude: pitch pivots around the eye, so the data drifts out of view at high pitch
         (same as the old pyautark code); pivot around the look-at point instead.
   - [x] optional `id` on maps and plots, and explicit `links[]` of `{source: plot, target: map, layer?}`
         (`mapRef` stays as shorthand; both share one wiring function). Two plots of one table now coexist.
         Same grammar branch (types, `main.ts`, `plot.ts`, schema tests, 2 e2e tests; the full e2e suite,
         27 tests, passes). Plot selections reach Python keyed by plot id; the shell still reports the table name.
         Known limit: `mapLayer(dataRef)` and `highlightOnMap(dataRef)` still find a layer by table name.
   - [x] `plot` target may be a list, like `map`, so each plot gets its own container. This fixes a real limit:
         with one target a later plot replaces the earlier one. `PlotAdapter.resolvePlot` takes the plot's index.
         The shell now makes one container per plot (checked: map + two plots in a 2-column grid). Plots keep their
         fixed default width (800 px), so a plot can overflow a narrow grid cell; size them with `width` for now.
         Full e2e suite (28 tests), schema and unit tests pass.
   - [x] `geotiff` data source (`geotiffFileUrl`, `coordinateFormat`, `maxRasterCells`, `resampleMethod`); `layerType` on
         `geojson`. Rasters are read with `getRaster` (a raster table has no geometry column, so `getLayer` fails).
         A raster does not frame the map: put a vector layer over the same area. `layerType: 'buildings'` on plain
         polygons draws nothing (buildings need autk-db's own format); `parks`/`water` work. Python's `band` option
         has no counterpart (autk-db has no band selection). Tests: schema + 2 e2e (30 pass).
   - [x] render compute as a variant of `compute` entries (`type: 'render'`, with `layers[].dataRef`, `viewpoints.dataRef`,
         `aggregation`, `camera`, `tileSize`); optional `outputTableName` (+ `layerType`) on GPGPU passes, required on
         render passes. `ComputeSpec = GpgpuComputeSpec | RenderComputeSpec`; GPGPU `type` is optional (`'gpgpu'`).
         The output is a copy kept in the compute cache with its layer type (from `layerType`, else the source's);
         maps, plots and `grammar.data` read it by name. Plots now read compute results too (before they read the
         original table). Render needs `outputTableName` because its result is a copy of the viewpoints table.
         Python's `coordinateFormat` on transforms has no counterpart: results stay in workspace coordinates.
         Tests: schema + 2 e2e (render over an OSM box; GPGPU into a new table).
   - [x] small fields, decided against two of three: heatmap `near.useCentroid` added (autk-db's NearConfig; join had it
         already). `groupBy[].as` NOT added: autk-db names result keys itself (`sjoin.<fn>.<table>`) and the v0.1
         runtime never applied `as` either, so the Python builders drop it. Heatmap `groupBy[].normalize` NOT added:
         autk-db 4.1.1 accepts it but ignores it for heatmaps (checked: same 0..90 values), so the field would lie.
         Join `groupBy[].normalize` already exists. Tests: schema + e2e (useCentroid accepted).
   - [x] **breaking, batched for 5.0.0** (no aliases): `wglsFunction` to `wgslFunction`; table references are `dataRef`
         everywhere: a join is `{dataRef: root, joinDataRef: joined}` (was `tableRootName`/`tableJoinName`) and a heatmap
         reads its rows from `joinDataRef`. Gallery, tests and READMEs updated; full e2e suite (33 tests) passes.
2. [x] **Builders emit UrbanSpec** (`python/autark/`): every builder's `to_dict()` is its UrbanSpec fragment, and
   `AutarkSpec.to_dict()` assembles `data` (sources, then joins and heatmaps), `compute`, `map`, `plot`, `links`,
   `layout`. Python names stay (`name`, `source`, `Link`, `Compute.gpgpu`). Rules: a plot with a selection takes the
   selection's name as its id (also the key of the widget's `selections`); an unnamed map gets `map1`, `map2`...
   only when a link needs it; a join or heatmap that reads a compute output is refused (the engine runs data
   first). Dropped from the Python API because the grammar has no field: `Workspace`, `JSON.flatten`,
   `GeoTIFF.band`, `OSM.coordinate_format`, `Aggregation.as_`, `Layer.type`, `Compute.*coordinate_format`,
   `Histogram.y`, `to_html`/`runtime_url` (dev-server mode). `Metadata` stays for the page title but is not
   serialized. Lossy encodings (point `size`, `strokeWidth`, opacity/size/height by field, bad colors, unknown schemes)
   raise a `UserWarning`. Added: `OSM(bbox=...)`, `GeoTIFF(resample_method=...)`, `wgsl_body` may be a list of lines.
   Point size was added to the grammar (`pointSize` on a layer ref, Python `style(size=...)`, in planar units, default 64); stroke width was not: autk-map has no border width.
3. [x] **Examples**: `examples/specs/*.json` are UrbanSpecs (converted once, then fixed: CRS declared for 09/10;
   08 is now a GeoTIFF over Niteroi; the three incomplete specs have a default `geojsonFileUrl` that their `_spec.py`
   replaces with inline data). Python examples and notebooks updated. All specs and all buildable Python examples
   validate against the grammar schema. Still TODO: `bbox` areas in the OSM examples.
4. [x] **v0.1 deleted**: the legacy runtime files, the `version` branch, `schema/autark-spec-v0.1.json`, the
   compiler and its tests. `schema/urbanspec.json` is a copy of the grammar's generated schema (regenerate with
   `npm run schema` in `adapters/autk` after grammar changes). `validate:specs` points at it. The widget bundle is
   1.8 MB (was 3.8): the second copy of the Autark packages was the legacy runtime.
5. **Browser test in the repo**: a Playwright smoke test (system Chrome, WebGPU) that runs every example spec, plus
   a linked-selection test on local data (the only linked example uses Overpass). The repo has none today.
6. **Remaining**: switch `autk-runtime/package.json` to the released grammar; real mouse picking/linking not yet
   exercised; five old specs with wrong `$schema` are gone with the rewrite; `python/tests` now passes (39 tests).

**Added while writing the tutorial** (`~/src/pyautark-tutorial`, notebooks that mirror the Autark tutorial):
- grammar: the camera now turns around the point it looks at (before, `pitch`/`bearing` pivoted around the eye and the data
  drifted out of view); e2e test `turns the camera around the point it looks at`.
- pyautark: `Histogram`, `Scatterplot` and `Table` take `width` and `height` (pixels), so plots fit a grid cell.
- widget: ids of the canvases and plot divs were `autark-1-map-0` in every widget, because each anywidget view loads the
  bundle for itself and its counter restarted. A notebook with several widgets then drew every map into the first
  canvas and left the others blank, with no error. Ids are now random per run, and the widget shell calls the new
  `AutkGrammar.destroy()` (maps' GPU devices, registries) when a view goes away; `run()` also destroys the previous run.
  The tutorial's `scripts/check.py` renders all the widgets of a notebook in one page to catch this.
- `autk-runtime/package.json` keeps the `build:widget` script name, because `pip install -e` runs it.

**Temporary:** `autk-runtime/package.json` depends on `file:../../autk-grammar/adapters/autk` (a local build).

**Open**
- Fabio's answer on the grammar additions.
- Not yet run in a browser: picking, linking, `renderCompute`, GeoTIFF, the Jupyter widget, the native window.
- The old runtime needed a private camera field (`wEye`); autk-map 4.1.1 has public `getEye()`/`getLookAt()`,
  so the grammar's camera does not.

## Phase 1 — Loose scripts in `.todo/`

Migrate the modern scripts to `examples/python/`, normalize data paths
(`examples/data/...`), reconcile with existing examples, and decide on the
canonical CLI-vs-`spec.window()` style.

**Canonical style decision** — Style A (terse `spec.window()`) is the default for
all examples. A small Style B (CLI flags + `build_spec()`) subset stays as a
teaching reference for users who want to generate JSON/HTML or validate from the
command line. Reusable `ak.cli(spec)` helper centralizes the CLI handling so
Style B examples stay short.

- [x] Decide canonical example style — Style A default, Style B subset for teaching
- [x] Add `ak.cli(spec)` helper to `python/autark/` (dispatches `--output` / `--html` / `--validate` / default `window()`)
- [x] Document the two styles in `python/README.md`
- [x] `simple_geojson_map.py` → `examples/python/` **(Style B — teaching reference)**
- [x] `csv_points_map.py` → `examples/python/` (Style A)
- [x] `spatial_join.py` → `examples/python/` (Style A; sjoin + linked histogram brush)
- [x] `geopandas_workflow.py` → `examples/python/` (Style A; requires `geopandas`/`pandas`)
- [x] `osmnx_autark_workflow.py` → `examples/python/` **(Style B — requires `osmnx`/`geopandas`)**
- [x] `osm_jupyter_example.ipynb` → `examples/jupyter/`
- [x] Rewrite `json_data_example.py` against current declarative API (Style A)
- [x] Rewrite `geotiff_raster_example.py` (Style A; spec validates — runtime rendering unverified, Gap 1)
- [-] `test_html_output.py` — drop (hardcoded paths, superseded by smoke tests)

## Phase 2 — Port curated gallery TS examples to Python

### Map examples (portable)

- [ ] `geojson-vis`
- [ ] `geojson-boundaries-vis`
- [ ] `geojson-lines-vis`
- [ ] `csv-wkt-vis`
- [ ] `json-wkt-vis`
- [ ] `layer-opacity`
- [ ] `osm-layers-api` (single area)
- [ ] `osm-layers-api-chicago`
- [ ] `osm-layers-api-niteroi`
- [ ] `osm-layers-api-paris`
- [ ] `osm-layers-api-multi`
- [ ] `osm-layers-api-workspaces`
- [ ] `osm-layers-pbf`
- [ ] `spatial-join`
- [ ] `spatial-join-near`
- [ ] `spatial-join-multi`
- [ ] `spatial-join-buildings`
- [ ] `heatmap-vis`
- [ ] `heatmap-vis-geojson`
- [ ] `compute-osm-function`
- [ ] `standalone-geojson-vis`
- [ ] `standalone-points-geojson-vis`

### Plot examples (portable)

- [ ] `scatterplot-brush`
- [ ] `scatterplot-click`
- [ ] `histogram-brush`
- [ ] `histogram-brush-landuse`
- [ ] `histogram-rebuild`
- [ ] `barchart-click`
- [ ] `table-click`

### Deferred (blocked on API/runtime gaps)

- [ ] `compute-render-osm-visibility` — needs Gap 2
- [ ] `compute-render-osm-sky-exposure` — needs Gap 2
- [ ] `compute-render-osm-view-score` — needs Gap 2
- [ ] `heatmatrix-click` — needs Gap 3 (heatmatrix view)
- [ ] `parallel-coordinates` — needs Gap 3 (parallel-coordinates view)
- [ ] `timeseries-click` — needs Gap 3 (barchart/timeseries view)
- [ ] `temporal-events-click` — needs Gap 3 (linechart view)

## Phase 3 — Data fixtures

Pull a subset of `.todo/gallery/public/data/` into `examples/data/`.

- [x] `mnt_neighs.geojson` (already present — md5 verified identical)
- [x] `mnt_neighs_proj.geojson` (38 Manhattan neighborhoods, MultiPolygon)
- [x] `mnt_roads.geojson` (already present — md5 verified identical)
- [x] `mnt_pois_proj.geojson` (9 POIs, Point)
- [x] `noise.csv` (NYC 311 noise complaints; `Latitude`/`Longitude`/`Unique Key`)
- [x] `noise_manhattan_clean.csv` (`key`/`latitude`/`longitude`/`date`)
- [x] `nyc_neigs.csv` (NYC neighborhoods; `the_geom` WKT column)
- [x] `parking.csv` (NYC parking complaints; `Latitude`/`Longitude`/`Unique Key`)
- [ ] Decide on `mnt_neighs_proj_landuse.geojson` (1.4 MB; only used by deferred `heatmatrix-click`)
- [-] `nit_buildings.geojson` — skip (71 MB)

## Phase 4 — Notebooks + tests

- [ ] Add a matching `.ipynb` in `examples/jupyter/` for every migrated `.py`
- [ ] Extend `python/tests/test_notebooks.py` to execute new notebooks
- [ ] Add a spec-builder unit test per migrated example
- [ ] Wire `make verify` to run the new tests

## Phase 5 — Cleanup

- [ ] Remove `.todo/` once Phases 1–4 land
- [ ] Decide what to do with `.todo/gallery/`:
  - [ ] Option A — drop entirely
  - [ ] Option B — keep only the TS files used as porting references
  - [ ] Option C — keep the full Vite app as a contrib gallery
- [ ] Update `README.md` and `python/README.md` to list the new examples

## API / runtime gaps

1. **Raster layer styling** — `GeoTIFF` data source and `Layer(type="raster")`
   exist in `python/autark/{data,views}.py`, and `geotiff_raster_example.py`
   builds a valid spec. **Runtime rendering not visually verified** — open the
   example in `make python EXAMPLE=geotiff_raster_example.py` to confirm
   raster pixels actually paint, then document supported style options.
2. **`Compute.render` advanced inputs** — no Python wrapper for
   `objectIdProperty`, building-windows viewpoint strategy, sampling config.
   Blocks the three `compute-render-osm-*` examples.
3. **Missing view types** — `linechart`, `barchart`, `parallel-coordinates`,
   `heatmatrix` are absent from `python/autark/views.py`. Blocks four plot
   examples.

## Suggested order

Phase 0 first (Phases 2 and 4 then target UrbanSpec, not v0.1), then Phase 1 → Phase 3 → Phase 2 → Phase 4 → Phase 5.
