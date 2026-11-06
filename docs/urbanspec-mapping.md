# pyautark spec v0.1 → UrbanSpec (autk-grammar 4.4.1)

Field-by-field mapping, to decide whether the Python API can compile to UrbanSpec instead of publishing a second spec.

- **pyautark side:** `schema/autark-spec-v0.1.json`, `autk-runtime/src/types.ts` and its runtime (`data-loader`, `transform-executor`, `view-renderer`, `link-manager`, `layout-manager`), and the Python builders in `python/autark/`.
- **UrbanSpec side:** `autk-grammar/grammar/src/types.ts` (548 lines) and what the Autark adapter (`adapters/autk/src`) actually does with each field.
- Written 2026-11-05 from reading the code. Nothing was run. Checked against `@urban-toolkit/autk-grammar@4.4.1`, whose dependencies are `autk-*` `^4.1.1`; pyautark pins `@urban-toolkit/autk@2.4.1`.

Legend: **=** same meaning, rename or reshape only · **~** same idea, semantics differ · **→py** can stay in the Python layer, no spec change · **✗** no UrbanSpec equivalent · **+** UrbanSpec only.

## 1. Top level

| pyautark v0.1 | UrbanSpec | |
|---|---|---|
| `$schema`, `version: "0.1"` | `$schema?` only | = (drop `version`) |
| `metadata {title, description, authors, created}` | none | ✗ → py (unused by the runtime) |
| `workspace {name, coordinateFormat}` | none | ✗. Adapter uses `DEFAULT_WORKSPACE_COORDINATE_FORMAT` and never sets a workspace name. `coordinateFormat` exists per source instead (see §2). |
| `data[]` | `data[]` | = (see §2) |
| `transforms[]` | split: `join` and `heatmap` are entries of **`data`**; GPU compute is **`compute[]`** | ~ (see §3) |
| `views[]` (one ordered list: map, histogram, scatterplot, table) | `map` (one or array) and `plot` (one or array) | ~ ordering between maps and plots is lost; plots always render after maps |
| `links[]` + `selection` on a view | no links: `plot.events`, `plot.mapRef`, `layer.isPick`, `selectFields` | ~ (see §5) |
| `layout {type, columns, gap}` | none. The adapter is given DOM ids: `new AutkGrammar({map: 'map', plot: 'plot'})` | ✗ → py: layout is the host page's job |

`UrbanSpec` requires at least one of `data`, `compute`, `map`, `plot`; pyautark requires at least one view.

## 2. Data sources (`name` → `outputTableName` everywhere)

| pyautark | UrbanSpec | |
|---|---|---|
| `osm.area` (string) | `queryArea: {geocodeArea, areas}` | ~ pyautark's runtime expands `area` to `geocodeArea = geocodeArea ?? area`, `areas = areas ?? [area]`: do the same in Python |
| `osm.geocodeArea`, `osm.areas` | `queryArea.geocodeArea`, `queryArea.areas` | = |
| none | `queryArea: {bbox: [w,s,e,n]}` | + pyautark has no bounding-box area; add it (cheap, avoids a state-sized download for "New York") |
| `osm.layers` | `autoLoadLayers.layers` | = |
| `osm.source: 'overpass' \| 'pbf'` + `pbfFileUrl` | `pbfFileUrl` (presence selects PBF) | = (drop `source`) |
| `osm.coordinateFormat` | none on `osm` | ✗ (runtime passes it to `autoLoadLayers`) |
| `geojson.url` / `values` | `geojsonFileUrl` / `geojsonObject` | = (UrbanSpec: both given → URL wins) |
| `geojson.layerType` | none | ✗ (`LayerType` exists in UrbanSpec but not on a source); pyautark's `from_geopandas` infers and sends it |
| `geojson.coordinateFormat` | `coordinateFormat` | = |
| none | `geojson.boundingBox` | + |
| `csv.url` / `values` | `csvFileUrl` / `csvObject` | = (pyautark's runtime throws on inline CSV values; UrbanSpec supports them) |
| `csv.delimiter` | `delimiter` | = |
| `csv.geometry {type:'latlng', latitude, longitude, coordinateFormat}` | `geometryColumns {latColumnName, longColumnName, coordinateFormat}` | = reshape |
| `csv.geometry {type:'wkt', column, coordinateFormat}` | `geometryColumns {wktColumnName, coordinateFormat}` | = reshape (UrbanSpec: WKT is read by the Autark adapter only) |
| none | `geometryColumns: true` (read `Latitude`/`Longitude`) | + |
| `json.url` / `values` | `jsonFileUrl` / `jsonObject` | = (UrbanSpec takes arrays only; pyautark wraps an object in an array: do the same in Python) |
| `json.flatten` | none | ✗ (unused by pyautark's runtime) |
| `json.geometry` | `geometryColumns` | = |
| **`geotiff {url, band, coordinateFormat, maxPixels}`** | **none**: `DataSourceType` is `osm \| csv \| json \| geojson \| heatmap \| join`; no `geotiff`/`.tif` anywhere in the grammar, adapter or gallery | ✗ **largest data gap** |

## 3. Transforms

| pyautark | UrbanSpec | |
|---|---|---|
| `spatialJoin {root, join, near, groupBy}` | `data` entry `{type:'join', tableRootName, tableJoinName, near, groupBy}` | = rename; root table replaced in place in both |
| `near {distance, useCentroid}` | `near {distance, useCentroid?}` | = |
| `groupBy[].column` / `.op` / `.normalize` | `groupBy[].column` / `.aggregateFn` / `.normalize` | = (`op` → `aggregateFn`; same set: sum, avg, count, min, max, weighted, collect) |
| `groupBy[].as` (output property name) | none | ✗ |
| `heatmap {source, output, near, grid, groupBy}` | `data` entry `{type:'heatmap', tableJoinName, outputTableName, near, grid, groupBy}` | = rename |
| `heatmap.near.useCentroid`, `groupBy[].normalize` | `near {distance}` only; `groupBy[]` has no `normalize` | ✗ two fields |
| `gpgpuCompute {source, output, variableMapping, wgslBody, resultField, outputColumns, uniforms, uniformArrays, uniformMatrices, attributeArrays, attributeMatrices}` | `compute[] {dataRef, attributes, **wglsFunction**, outputColumnName, outputColumns, uniforms, uniformArrays, uniformMatrices, attributeArrays, attributeMatrices}` | = rename (`wgslBody` → `wglsFunction`, **a typo in UrbanSpec's name**; `resultField` → `outputColumnName`; `variableMapping` → `attributes`) |
| `gpgpuCompute.output` (**new table name**) | none: results go to `properties.compute.<column>` of the **same** `dataRef` (adapter: `cache.set(spec.dataRef, result)`) | ~ **semantics differ**: pyautark creates a named output table, UrbanSpec enriches in place. Chained passes see the enriched table. |
| `gpgpuCompute.layerType`, `.coordinateFormat` | none | ✗ |
| `uniforms: number` | `uniforms: number \| {fromFeature: …}` | + `fromFeature`, `iterate: 'all' \| 'batched'`, `default`, string-array `wglsFunction` |
| **`renderCompute {output, layers, viewpoints, aggregation, camera, tileSize, …}`** | **none**: `ComputeSpec` is GPGPU only | ✗ **second largest gap** |

## 4. Views

### Map
| pyautark | UrbanSpec | |
|---|---|---|
| `map.name` | none | ✗ maps are keyed by the table they draw (`_mapRegistry` is keyed by `dataRef`) |
| `map.camera {pitch, bearing, zoom}` | none | ✗ → py/host (the adapter exposes `grammar.maps`; the runtime applies the camera after load) |
| `map.style: object` | `style?: string` | ~ type differs |
| `layer.source` | `layerRefs[].dataRef` | = |
| `layer.id` | `layerRefs[].title` (becomes the layer id; two layers of a map cannot share one) | ~ UrbanSpec links by `dataRef`, not by layer id |
| `layer.type` | none | ✗ |
| `encoding.color {field, scale}` | `getFnv` (dot path under `feature.properties`) + `isColorMap: true` + `colorMapInterpolator` | ~ reshape; pyautark scheme names (`viridis`, `blues`, `rdylbu`) map to UrbanSpec's `interpolateViridis`/`schemeSet1`… (a lookup table, in `view-renderer.ts` today) |
| `encoding.color {value}`, `style.color` | `color: '#rrggbb'` | = (UrbanSpec: hex only) |
| `encoding.opacity {value}`, `style.opacity` | `opacity` | = |
| `encoding.opacity {field}`, `encoding.size`, `encoding.height` | none | ✗ pyautark's runtime does not implement them either (it warns "not yet implemented") |
| `scale.type: linear \| quantile \| categorical` | none; `getFnvType` exists but only deck.gl reads it | ✗ |
| `scale.domain` / `scale.domainStrategy: minMax \| percentile \| user` | `colorMapDomain` (strings) / `normalization {mode: minMax \| percentile, lowerPercentile, upperPercentile}` | ~ percentile ↔ `normalization`; `user` numeric domain ↔ `colorMapRange [low, high]`; `colorMapDomain` is for categorical values |
| `style.strokeColor` | `stroke: '#rrggbb' \| false` | = |
| `style.strokeWidth`, `style.size` | none | ✗ (pyautark's runtime applies `size` through a private field; `strokeWidth` is a no-op) |
| `style.width` | `width` | = |
| none | `colorMapRange`, `colorMapCenter`, `colorMapReverse`, `transferFunction` (raster), `catchAllCategory`, `isSkip`, `isPick`, `selectFields` | + |

### Plots (UrbanSpec has no `name`/`id`; plots are registered by `dataRef`, so two plots on one table collide)
| pyautark | UrbanSpec | |
|---|---|---|
| `histogram {source, x, bins, selection}` | `{mark:'bar', dataRef, axis:[x,'@transform'], transform:{preset:'binning-1d', options:{bins}}, events:['brushX']}` | = (pyautark's runtime builds exactly this config) |
| `scatterplot {source, x, y, color, selection}` | `{mark:'scatter', dataRef, axis:[x,y], color}` | = (`color` is a column name string) |
| `table {source, columns, sort, selection}` | `{mark:'table', dataRef, axis: columns, transform:{preset:'sort', options}}` | = |
| `x`/`y`/`columns` as `{field, scale}` | `axis: string[]` | ✗ scales on plot axes are dropped |
| `view.name` | `title` (only a label) | ~ |
| none | `line`, `parallel-coordinates`, `heatmatrix` marks, `width`, `height`, `margins`, `events` | + |

## 5. Selections and links

| pyautark | UrbanSpec | |
|---|---|---|
| `selection {name, type: point \| interval \| multi, fields}` on a view | `plot.events` (`click`, `brush`, `brushX`, `brushY`) | ~ the runtime's own rule (`eventsForSelection`): `interval` → `brush` (histograms always `brushX`), `point` → `click`, and `multi` also → `click`, so `multi` has no behavior of its own; `fields` ↔ `selectFields`, but **no adapter reads `selectFields`** |
| `link {selection, target: layerId, action: 'highlight'}` (plot → map layer, one way) | `plot.mapRef = <dataRef of the layer>` (both ways: a pick on the map also selects in the plot, and the adapter turns on `isPick`) | ~ implicit, not explicit; targets a table name |
| `link.action: 'filter' \| 'skip' \| 'color'` | none | ✗ (Python's `Link` accepts them; `types.ts` and the runtime support only `highlight`) |
| links between two plots, or one selection to several targets | none | ✗ |

## 6. Problems found on each side (independent of the mapping)

pyautark:
- `Link.action` in Python allows four values; the schema/runtime accept one.
- Runtime gaps: inline CSV values, opacity/size/height encodings, `strokeWidth`, GeoTIFF `band`, workspace `coordinateFormat` (each a TODO or warning).
- Targets `@urban-toolkit/autk@2.4.1`; the runtime is bundled into a 1.6 MB `autark-widget.js` plus 76 MB of DuckDB wasm committed to the repo.

UrbanSpec / autk-grammar:
- `wglsFunction` is misspelled (`wgsl`).
- `$id` is `…/autk-grammar/v1.json` while the package is `4.4.1`; the README does not say whether `v1` means the schema or the release line.
- Registries keyed by `dataRef`: two maps or two plots over one table cannot coexist, and links name tables, not views.
- `selectFields` is declared but read by neither adapter; the engine has `// TODO check if schema is respected`; `updatedSpec` and `destroy` are stubs.
- Several fields are read by only one adapter (`title`, `color`, `stroke`, `width`, `colorMapRange` for Autark; `colorMapLabels`, `pickedComps`, `getFnvType`, `defaultFnv` for deck.gl).

## 7. What compiling to UrbanSpec would take

**Pure Python, no spec change** (≈ everything marked `=`, `~` or `→py`): rename `name`→`outputTableName`, `source`→`dataRef`, `op`→`aggregateFn`, `variableMapping`→`attributes`; reshape `geometry`→`geometryColumns`; expand `area`; wrap a JSON object in an array; histogram→`bar`+`binning-1d`; table→`table`+`sort`; selection+link→`events`+`mapRef`; color scheme names→`interpolate*`; `encoding.color`→`getFnv`+`isColorMap`; split `transforms` into `data` joins/heatmaps and `compute`. Layout, camera, metadata and workspace stay in the Python/host layer.

**Needs a change in autk-grammar** (all additive):
1. a `geotiff` data source (and `layerType` on `geojson`);
2. a `renderCompute` variant of `ComputeSpec`;
3. `compute` output: either an `outputTableName` or an explicit "in place" rule, so `Compute.gpgpu(output=…)` has somewhere to go;
4. an `id` on maps and plots, and explicit `links[]` (selection source → target view), instead of `mapRef`/`dataRef` registries;
5. small fields: `groupBy[].as`, heatmap `useCentroid`/`normalize`.

**Decide, or drop** (also unimplemented in the pyautark runtime today): opacity/size/height encodings, `strokeWidth`, `scale.type`, `Link.action` other than `highlight`.

## 8. Naming

Question: if the Python API keeps pyautark's vocabulary and compiles to UrbanSpec, which UrbanSpec names would we want changed upstream? 8.1 and 8.2 compare the two vocabularies. 8.3 lists my proposals; they are a judgment about readability, not something checked with the grammar authors.

### 8.1 Same concept, different name

| Concept | pyautark | UrbanSpec | Comment |
|---|---|---|---|
| a loaded table's name | `name` | `outputTableName` | pyautark's name is shorter; UrbanSpec's says it is an output, but the same field is also what other entries refer to |
| reference to a table | `source` (also `root`, `join` in joins) | `dataRef`, `tableRootName`, `tableJoinName` | three UrbanSpec names for one idea (a table name); pyautark uses `source` consistently except in joins |
| reference to another view | `link.target`, a layer id | `plot.mapRef`, a **table name** | UrbanSpec names a table where pyautark names a layer |
| aggregation function | `op` | `aggregateFn` | |
| GPU shader code | `wgslBody` | `wglsFunction` | UrbanSpec's is a typo of WGSL |
| GPU input columns | `variableMapping` | `attributes` | `attributes` is also a word for feature properties elsewhere in the toolkit |
| GPU result column | `resultField` | `outputColumnName` | |
| OSM provider choice | `source: 'overpass' \| 'pbf'` | presence of `pbfFileUrl` | UrbanSpec's is implicit: harder to read in a spec, shorter to write |
| coordinate system of a source | `coordinateFormat` | `coordinateFormat` | same |
| CSV coordinates | `geometry {type: 'latlng', latitude, longitude}` | `geometryColumns {latColumnName, longColumnName}` | pyautark reads as a typed object; UrbanSpec also accepts `true` and has no type tag |
| kinds of plot | `histogram`, `scatterplot`, `table` as view types | `plot {mark: 'bar' \| 'scatter' \| 'table' …}` | pyautark names the chart; UrbanSpec names the visual mark and a `binning-1d` preset to get a histogram |
| the main collections | `data`, `transforms`, `views`, `links` | `data`, `compute`, `map`, `plot` | see 8.2 |

### 8.2 Structure the names imply

| | pyautark | UrbanSpec |
|---|---|---|
| Vocabulary | by role: *what the thing is* | by engine stage: *when it runs* |
| `transforms` | everything that derives a table: joins, heatmaps, GPGPU, render compute | split across two lists: joins and heatmaps live in `data`, GPU work in `compute` |
| `compute` | one of several transforms | GPGPU only; render compute does not exist |
| Views | one ordered list: `views[]` | two lists, `map` and `plot`, each a single object or an array; maps always draw before plots |
| Ids | every view and link has a `name`/`id` | none; maps and plots are registered by `dataRef`, so two plots on one table collide |
| Links | a declared object: `{selection, target, action}` | implicit, from `mapRef`, `events` and `isPick` |
| `compute` result | a new, named table (`output`) | the same table, enriched under `properties.compute.<column>` |

### 8.3 Proposals for the grammar (all my judgment)

| # | Proposal | Kind | Why |
|---|---|---|---|
| 1 | `wglsFunction` → `wgslFunction` (accept both for a release) | rename | typo |
| 2 | one name for "a reference to a table": `table` or `source`, used by `dataRef`, `tableRootName`, `tableJoinName` | rename | three names today |
| 3 | `aggregateFn` → `op` | rename, optional | pyautark's is shorter, but the gain is small, so I would not spend the compatibility cost |
| 4 | an `id` on every map and plot | additive | fixes the collision; prerequisite for 5 |
| 5 | explicit `links[]` of `{source, target, action}` where `source` and `target` are ids | additive | makes interaction visible and lets one selection drive several targets; `mapRef` and `events` can stay as shorthand |
| 6 | a general `transforms` list (or at least a documented rule for what goes in `data` and what in `compute`) | structural | today a user has to know that a spatial join is a *data source* |
| 7 | optional `outputTableName` on `compute` | additive | lets a result become a new table instead of enriching in place |
| 8 | one ordered `views[]` with `type: 'map' \| 'plot'` | structural, breaking | only if the layout lives in the spec; otherwise `map` and `plot` are fine |
| 9 | name chart types (`histogram`) as presets of `mark` + `transform` | additive | keeps the current marks and gives the common cases a readable name |

Items 1, 2, 4, 5, 7 and 9 are additive or a rename with an alias, so they can ship without breaking existing UrbanSpec files. Items 6 and 8 are structural and would break them; I would leave them until the rest has landed, and see whether the Python layer already hides the difference.

Whatever the grammar decides, the Python API keeps pyautark's names (`name`, `source`, `Compute.gpgpu`, `Link`) and the compiler does the translation in §7.

## 9. Status: the compiler (historical)

> The compiler described here was a throwaway used to convert the old examples once. It is deleted: the Python builders now emit an UrbanSpec directly (see `PLAN.md`, Phase 0), and the grammar gained the fields this document found missing. The results below are what motivated those additions.

`python/autark/urbanspec.py` implements section 7 (`compile_spec(spec)` returns the UrbanSpec, a `host` part for metadata/workspace/layout/cameras/view order, and a list of warnings; `python -m autark.urbanspec spec.json` prints it). Tests are in `python/tests/test_urbanspec.py` (28).

Checked on 2026-11-05 by compiling every file in `examples/specs/` and validating the result with Ajv against the schema generated from autk-grammar 4.4.1 (`npm run schema` in `adapters/autk`):

| Result | Examples |
|---|---|
| compiles and validates | 13: `03` to `07`, `09` to `14`, `osm_api`, `osm_pbf` |
| compiles, **fails validation** | `colormap_categorical`, `colormap_diverging`, `compute_function`: each has a `geojson` source with neither `url` nor `values`, which UrbanSpec rejects. They are incomplete in pyautark too (the same three fail its own `$schema` check). |
| refused: `NotInUrbanSpec` | `08-geotiff-raster` (no `geotiff` source in the grammar) |

**Run through `AutkGrammar`** (the grammar repo's own test page, system Chrome, WebGPU; a gallery spec first as a control, which loaded 38 features and painted): of the ten compiled specs that do not need Overpass, `03`, `04`, `05`, `07`, `11`, `12` and `13` loaded and drew with no console errors; `09` and `10` failed until the projected source declared `"coordinateFormat": "EPSG:3395"` (then both drew). I looked at the screenshots of `03`, `09` and `11` only. `03` came out as a green choropleth over visible points, which the current pyautark runtime does not draw (gray polygons, specks).

Not checked: the OSM examples (network), picking and linking (the only linked example is OSM-based), `renderCompute` and GeoTIFF (not expressible). Dropped fields are listed per spec in the compiler's warnings (typically `layerType`, `groupBy.as`, `style.size`, `style.strokeWidth`).

One detail the mapping did not state: GPU `attributes` may be written with or without the `properties.` prefix. autk-compute adds it unless the path already starts with `properties.`, `geometry.` or `id`, so the compiler passes `variableMapping` through unchanged.
