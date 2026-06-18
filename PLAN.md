# pyautark Migration Plan

Tracking the migration of legacy examples (under `.todo/`) into the main repo,
plus a curated port of the upstream `@urban-toolkit/autk` gallery to the
declarative Python API.

Status legend: `[ ]` todo · `[~]` in progress · `[x]` done · `[-]` dropped.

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

Phase 1 → Phase 3 → Phase 2 → Phase 4 → Phase 5.
