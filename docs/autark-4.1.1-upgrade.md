# Bumping the runtime from Autark 2.4.1 to 4.1.1

Branch `chore/autark-4.1.1` (local, uncommitted). Written 2026-11-05.

**Status:** the runtime typechecks and builds against `@urban-toolkit/autk@4.1.1`, and it loads and draws most of the example specs in Chrome with WebGPU (§6). Picking, plot-to-map linking, `renderCompute`, GeoTIFF, the Jupyter widget and the native window were **not** exercised. The release notes show several behavior changes that the compiler cannot see; they are listed in §3 with the examples they touch.

## 1. What was done

| Change | File |
|---|---|
| Dependency `@urban-toolkit/autk` `2.4.1` → `4.1.1` (resolves `autk-core/db/map/plot/compute` to 4.1.1, DuckDB-WASM to the version `autk-db` pins) | `autk-runtime/package.json` |
| Line width: `loadConfig.polylinesWidth` was removed in autk-map 4.1.0; now `map.updateRenderInfo(layerId, {polylinesWidth})` after the layer loads. (The old `style.width` branch in `applyStyle` was an empty no-op, so width was only honored through the load config.) | `view-renderer.ts` |
| Point size: the runtime set a private `SpriteLayer._pointSize` behind `@ts-ignore`; 4.1.0 moved it to render info, so it would have silently stopped working. Now `updateRenderInfo(layerId, {pointSize})`. | `view-renderer.ts` |
| `createInterpolator` returns the `ColorMapInterpolator` enum instead of `string` (`updateColorMap` requires it) | `view-renderer.ts` |
| README install line `autk@2.4.1` → `4.1.1` | `README.md` |
| Rebuilt `python/autark/static/` (widget bundle and DuckDB assets) | generated |

Not changed: `package-lock.json` churned because of a newer npm; the examples; the schema.

## 2. Results

| Check | Before (2.4.1) | After (4.1.1) |
|---|---|---|
| `tsc --noEmit` (autk-runtime) | clean | 2 errors → fixed → clean |
| `npm run build` (library + widget) | OK; output identical to the committed `python/autark/static/` | OK |
| `autark-widget.js` | 1.60 MB (gzip 417 kB) | 2.00 MB (gzip 502 kB) |
| `duckdb-eh.wasm` / `duckdb-mvp.wasm` | 35.7 MB / 41.1 MB | 35.9 MB / 41.3 MB |
| `npm run validate:specs` | not run before the bump | 12 valid, 5 invalid (see §4); `schema/` and `examples/` are unchanged by the bump, so the result does not depend on it |
| `python -m unittest` (from `python/`) | not run before the bump | 22 tests: 19 pass, 2 skipped, 1 error (see §4); the Python package is unchanged by the bump, so the result does not depend on it |

## 3. Behavior changes that typechecking cannot see

From the Autark 4.0.0, 4.1.0 and 4.1.1 release notes, matched to this repo:

| Change | Affects | Action |
|---|---|---|
| **4.1.1: named-area OSM loads classify the coastline over the whole geocode bounding box** | `examples/python/osm_api.py` and `osm_pbf.py` use `geocode_area="New York"` with `area="Financial District"`. "New York" resolves to the state, so the loader fetches every coastline in the state's box (measured separately: ~10 MB and ~95 s from Overpass, which exceeds the 60 s query timeout and fails on busy servers). | Add `bbox` as an OSM area in the Python builder (UrbanSpec already has it) and use boxes in the examples. |
| 4.1.1: PBF extracts must contain the complete geocode boundary and coastline coverage; the loader does not fetch the rest | `osm_pbf.py` | Check that its extract qualifies. |
| **4.1.0: point radius is a render-info property in planar units, default 64 (not pixels); the zoom multiplier was removed** | `style(size=3 / 5)` in `spatial_join.py`, `csv_points_map.py`, `geopandas_workflow.py`, `osmnx_autark_workflow.py` | Values of 3 and 5 are likely far too small now; retune after seeing them render. |
| 4.1.0: `map.draw()` renders on demand; direct mutations (camera, GPU resources) are not observed | `applyCameraSettings` mutates the camera directly before `draw()` | Probably fine (changes happen before the first frame); verify camera zoom/pitch/bearing, and call `map.requestRender()` after any later direct mutation. |
| 4.1.0: every `autk-map` shows a "made with autark" watermark, including `showUi: false` | all map views | Expected; mention in the README. |
| 4.1.0: generic line width default 12, default colors ~10–30% darker, "poster" preset | map appearance | Visual diff only. |
| 4.0.0: building features are one GeometryCollection each; nonaggregated joins expose `sjoin.matches` and no longer duplicate root features | joins; `spatial_join.py` (uses `count` and `collect`, aggregated, so probably unchanged) | Verify the `properties.sjoin.count.trees` path still resolves. |
| 4.0.0: GeoJSON updates require `Feature.id` | `GeoJSON.from_dataframe` builds features without `id` (geopandas' `__geo_interface__` does provide one) | Low risk for loading; add ids to be safe. |
| 4.0.0: `uniformArrays` / `uniformMatrices` are read-only global storage buffers; GPU errors now reject instead of returning zeros | `Compute.gpgpu` | No current example uses arrays or matrices; document the constraint. |
| 4.0.0: workspace coordinates use a precision grid (EPSG:3395, 0.01 m); byte-identical round-trips not guaranteed | `Workspace.coordinate_format` (the runtime never applied it: it is a TODO in `data-loader.ts`) | None now. |
| 4.1.1: GeoTIFF and heatmap fixes; `spatialQuery` accepts a raster as the join table | `GeoTIFF`, `Heatmap`, spatial joins | Candidate feature: join onto rasters. |

## 4. Failures that were there before the bump

- `validate:specs`: `colormap_categorical_spec.json`, `colormap_diverging_spec.json`, `compute_function_spec.json`, `osm_api_spec.json` and `osm_pbf_spec.json` fail on `/$schema` ("must be equal to constant"), so they declare a different schema URL from the schema's constant. Neither `schema/` nor those files changed.
- `python/tests/test_spec_builders.py` imports `examples.spatial_join`, which moved to `examples/python/` in the example migration (22 tests, 1 error, 2 skipped).
- `PLAN.md` phase 2 (porting the gallery examples) is entirely unchecked.

## 5. Not verified

- Interaction: picking, brushing, plot-to-map linking (the only linked example, `14`, needs Overpass and was not run).
- `renderCompute`, GeoTIFF rasters (the only example points at a fake `example.com` URL), the Jupyter widget and the native window.
- The OSM examples (`06`, `14`, `osm_api`, `osm_pbf`): they query Overpass, so a run would test the network as much as the bump.
- The runtime has no automated browser test: root `npm test` runs `playwright test` with no config or tests, and `autk-runtime/TESTING.md` is 122 bytes.

## 6. Browser run (2026-11-05)

Method: the built widget (`python/autark/static/autark-widget.js`, Autark 4.1.1) served locally and driven through `mod.default.render`, in the system Chrome with `--enable-unsafe-webgpu` (Playwright's bundled headless shell has no WebGPU), with the examples' data paths served from disk. The committed 2.4.1 bundle (`git show HEAD:...`) was run the same way for comparison. Success means: no exception, a canvas present, no console errors. I looked at screenshots of `03` only (both bundles); the rest are judged from those signals, not from the pixels.

| Spec | 4.1.1 | 2.4.1 (committed bundle) |
|---|---|---|
| `03` spatial join | loads, draws | loads, draws |
| `04`, `05`, `11`, `12` | load, draw | `05`, `11`, `12` load, draw (`04` not run) |
| `07` json (plot only) | draws | not run |
| `09`, `10` | **fail**: `Workspace precisionGrid 0.01 collapses or invalidates a geometry` | **fail**: `Malformed JSON at byte 0` |
| `13` | loads; console error `Invalid Polyline Layer`, `PolylineBuilder skipped MultiPolygon` | loads; console error `Invalid Roads Layer`, same MultiPolygon skip |
| `08` geotiff | fails: the URL is `example.com` | not run |
| `colormap_*`, `compute_function` | rejected by the runtime's own validator (known) | not run |

What this says:

- **The bump did not break any example I could run.** Every failure on 4.1.1 also fails on 2.4.1, so those failures are in the examples.
- **`09` and `10` are an example bug.** `mnt_neighs_proj.geojson` is in a projected CRS (EPSG:3395) and the spec does not say so. With `"coordinateFormat": "EPSG:3395"` on the source, both load and draw on 4.1.1 (`09` shows its map and scatterplot; checked through the runtime and, after compiling, through `AutkGrammar`). 4.x reports it more clearly than 2.4.1 did.
- **`13` is an example bug.** It draws a polylines/roads layer from polygon WKT.
- **Spec `03` draws gray polygons and almost invisible points in both bundles**: the color encoding on `sjoin.count.trees` is not applied by this runtime, in 2.4.1 or in 4.1.1. The same spec compiled to UrbanSpec and run by `AutkGrammar` draws a green choropleth and visible points (`docs/urbanspec-mapping.md` §9). I did not find the cause.
- Visible 4.x differences, as the release notes said: the "made with autark" watermark and a lighter map background.
