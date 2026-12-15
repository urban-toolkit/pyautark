# Gallery parity benchmark

Run from the pyautark root with the installed npm dependencies, a rebuilt widget, Chrome with WebGPU,
Python 3.10+ with jsonschema and the widget extra for P11 and P12, and a local Autark repository containing the 5.0.0 release commit.
For the full benchmark, [install the local grammar build](../../README.md#testing-an-unreleased-grammar) before rebuilding.

```sh
make verify
npm run test:parity
AUTARK_REPO=../autark PYTHON=python3 PARITY_SCREENSHOTS=/tmp/gallery npm run test:parity -- T04 P02
python3 tests/check_parity.py
```

The default CI checkout contains only pyautark. A benchmark job also needs a WebGPU runner,
the matching grammar and an Autark clone containing the reference commit. For example, on a
runner with network access, provision a separate checkout before starting the benchmark.

```sh
git clone --no-checkout https://github.com/urban-toolkit/autark.git ../autark
git -C ../autark cat-file -e '27750076fdacf02151cc8eb27947717d54d32c59^{commit}'
AUTARK_REPO=../autark npm run test:parity
```

See [fixture provenance](../../examples/data/README.md) for the offline examples and file comparisons
against this checkout.

The script reads the Gallery modules and their original datasets with Git at
`27750076fdacf02151cc8eb27947717d54d32c59`. It leaves the reference checkout in place.
Playwright intercepts requests to the test origin. No separate web server is needed.
The runs for each case use the following paths.

1. **JS** runs the Gallery TypeScript with a minimal host for its controls and canvas. Vite bundles the
   modules against the npm dependencies pinned here. The harness exposes the map and database for measurement.
2. **Grammar** runs the validated output of `gallery.py` directly through the selected AutkGrammar class.
3. **Python** renders that same specification through the packaged anywidget bundle and test model.

4. **HTML** opens the document from `ak.to_embedded_html` for S03 and S04 and the interactive
   [taxi exporter](../../examples/taxi/export.py) for P11 and P12. The test serves the Gallery data
   and DuckDB assets locally, including requests for the CDN copies.

The declarative runs share a specification. This isolates widget integration and cannot detect a builder mistake
that affects both runs identically without an independent JS check. The benchmark reads the grammar engine's
internal database in the browser. Recheck that access when changing grammar versions.

## Reading the results

The benchmark contains 53 cases across 39 examples. A successful exit means the assertions below held. Remaining differences are recorded in `parity.csv`.
Saving screenshots is optional. T04, P02 and P08 compare images automatically. See [Phase 11 coverage](phase11.md) for results across the Gallery, Tutorial and Guide. The taxi tests check fill visibility separately. The tests exercise the example logic without reproducing the surrounding Gallery page.

D01, D02, D04, S01, A01–A03 and A05–A06 also compare camera distance within 0.1
workspace units. The file imports allow 0.01 units of difference in projected bounds.

| ID | Measurement | Limit |
| --- | --- | --- |
| B03 | Compare raster and RGBA hashes for 43,621 cells per variant, then set opacity to 0 and 1. | The benchmark supplies the Lisbon OSM background. No screenshot or live variant comparison. |
| D06 | Compare geometry hashes, amenity values, feature counts and layer presence for all three Monaco queries. | Separate runs for each variant. Camera framing and point size are unmeasured. |
| D01 | Compare 38 polygons, 38 lines and 38 points in separate runs. Check bounds, line width 120 and point radius 160 in projected units. | The widget imports through the database, which snaps to a 1 cm grid. |
| D02 | Reproject 77 Chicago areas into EPSG:3395 and EPSG:3857. Compare vertex extents within 1 cm and the screen center at zoom 11. | Separate runs, no CRS information panel. |
| D04 | Import London boroughs, tube lines and entrances from CSV and JSON. Compare 33 polygons, 11 lines, 516 points, category values, validity, palettes, domains, widths and sizes. | Compare the entrance thematic data independently of the color toggle. No pixel check. |
| I01 | Compare all 358 tooltip strings, select a tagged building, add one with fallback height, remove the first, then clear. Check highlighted IDs, counts, measured share, tallest and average heights. | Inject map events and call tooltip providers. A separate widget test uses real pointer input. |
| S01 | Compare four Berlin scales over 97 quarters. Check resolved domains, palettes, thematic and validity buffers. Use SQL rank to reproduce the eight area classes with tied ranks. | Separate initial views. Legend layout and switching remain untested. |
| A01, A02 | Compare noise and parking counts on 38 neighborhoods using rendered thematic and validity buffers. Check both hidden point layers for the chained join. | Separate runs for the two A02 choices. |
| A03 | Compare 200 m joins on 725 roads and 358 buildings. Check count by feature ID and verify every rendered vertex against its count. | The reference loads before the join, so draw order differs. Empty meshes retain database counts. Separate runs for each target. |
| A05 | Compare compactness on 38 polygons and lengths on 725 roads, including multipart geometry, using GPU thematic and validity buffers. | Separate runs. |
| A06 | Compare sky exposure on 725 roads using a single direction and 64-pixel tiles. Check the resulting thematic and validity buffers. | No pixel check. |
| D03 | Switch Paris → New York → Chicago → Paris. Check one expected table per workspace, CRS, precision, feature counts and SHA-256 of sorted geometries. | The specification creates three maps. JS switches a single view. |
| I02 | Compare building count and skipped IDs before hiding feature 0, after hiding it, and after restoring it. | JS receives a synthetic selection and uses its buttons. Grammar uses the map API. Python uses the hidden trait. Pointer picking is tested separately in trait-gestures.spec.ts. |
| I03 | Compare road count, eye and look-at coordinates at 0, 10, 21, 35, 42, 46, 50, 60 and 70 seconds. Replay must reproduce each pose exactly. | Controlled animation timestamps check the trajectory within 0.1 workspace units per component. Frame rate, status text and rendered pixels are unmeasured. |
| S03 | Switch Venice through Google, Apple, OSM, Light, Dark and back to Google. Compare active presets and water colors. | The Gallery also changes the page URL. |
| S04 | Set building opacity to 0%, district opacity to 100%, toggle borders off and on, then check a 1% keyboard step and both readouts. | Compares Salzburg layer render settings. |
| B01–B02, T01–T03 | Serve uniform imagery and 100 m Terrarium PNGs locally. Wait for visible imagery with no missing tiles where requested and complete terrain coverage where enabled. Compare the projected center and camera distance rounded to integers, imagery tile zoom and vector counts. | The five Niterói layers use the full PBF extent. Check that B02 and T03 hide the surface. No live service, pixel or interaction comparison. |
| T04 | Check terrain activation, bounds and SHA-256 of every elevation converted to Float64. Compare the central 800 × 550 pixels downsampled to 80 × 55 RGB. | The test rejects blank images, camera distances differing by 0.1 or more, and mean absolute RGB differences of 2 or more against JS or 0.5 or more between grammar and widget. The JS map validates elevation values while grammar disables this step. |
| A07, A08 | Pick buildings 0 and 1 in Lower Manhattan, then clear. Compare every window ID, class share and score in A07 and every building visibility score in A08. Hash the thematic buffers after each pick. | Map click events are dispatched directly. The two buildings have 1,940 and 1,360 windows. They see 33 and 1 other buildings respectively. No pixel comparison. |
| A09 | Compare hashes of sorted rows across all seven trip columns against Gallery SQL on 15,000 trips. Check point counts, bar totals, selected shares, mean fares and durations. Brush the first half of the day with a flow and again with no spatial selection. | Map API edits move Midtown 0.01° east (338 → 217 trips), delete the arrow (7,871 trips) and clear both regions. A separate Python widget test uses a real pointer drag on four illustrative trips. No pixel comparison. |
| A04 | Compare all cells at 60 × 60 and 120 × 120 with absolute tolerance 1e-6. Both declarative paths must match JS. A fourth run with smoothing removed must differ. | The original JS uses sigma 1.5 and 3. The benchmark reports the number of differing cells against each smoothed reference. |
| P01 | Hover and click one of 38 neighborhood bars. | Reverse map events simulated. |
| P03 | Brush the 10 area bins and compare 21 selected neighborhood IDs. | Reverse map events simulated. |
| P04 | Hover and click one of 24 occupied area/perimeter cells. | Reverse map events simulated. |
| P05 | Compare headers and all 38 formatted rows, hover and click a row. | Reverse map events simulated. |
| P06 | Brush a parallel axis and compare 17 selected neighborhoods. | Reverse map events simulated. |
| P07 | Brush the 32 daily marks. Compare 3,686 road IDs and 33 neighborhood IDs, road widths and thematic buffers. | Separate runs for each layer. Reverse map events simulated. |
| P08 | Compare district quartiles, medians, whiskers, outliers and neighborhood IDs. Hover and click a box. | Plot to map only. |
| P11 | Compare 45 medians, 16 duration shares, the rush-hour label and shares after brushing and changing destinations. | Notebook callbacks replayed in Python. |
| P12 | Compare 800 sampled trips, 22 populated hourly bins, annotation labels and selected IDs in each cohort. | One histogram click and a change to pickup 87. |
| P10 | Compare hourly rates, IDs, hexagons, annotation labels and linked selections. | No pixel comparison or timeline clicks. |
| P09 | Brush the scatterplot, hover a point and a bin, then click the bin. Compare linked selections and hover IDs. | No pixel or geometry comparison. |
| P02 | Drag across the left 40% of the scatterplot and compare highlighted IDs and mark counts. Hover a mark and a neighborhood, then leave each view. Verify matching IDs, clearing, unchanged brush IDs and no additional widget writes. | Double-click map selection is outside this check. |

## D06 and B03 data sources

[Monaco](../../examples/python/monaco_pbf.py) reads the Gallery’s `monaco.osm.pbf` from OpenStreetMap
contributors under the [ODbL](https://www.openstreetmap.org/copyright). Custom tags return 27 cafés.
The named place and bounding box return 823 and 1,023 buildings respectively.

[Lisbon](../../examples/python/lisbon_raster.py) uses the Gallery’s WorldPop 2020 and CORINE 2018 crops.
The benchmark compares scalar population values and decoded land-cover classes plus rendered RGBA
buffers. The smoke suite also checks direct RGB without a palette against all opaque source pixels.

## P08 district box plots

[Boxplot district](../../examples/python/boxplot_district.py) groups neighborhoods by `cdta2020`.
All 13 district summaries match the Gallery. Hovering and clicking the first nondegenerate box
highlighted neighborhoods 0, 1 and 2. Reverse gestures remain unmeasured.

## P11 and P12 taxi routes

[The fixture](../../examples/data/taxi_routes.csv) contains all 90,432 rows in the tagged Gallery’s
`public/data/taxi-gallery-trips.csv`, derived from January 2024 NYC TLC yellow taxi trips.
[Zone boundaries](../../examples/data/taxi_zones.geojson) come from the same release’s
`public/data/taxi-gallery-zones.geojson`. For Howard Beach (124), polygon 3 was entirely
inside polygon 4 (zero-based indices). Removing the nested shell preserves the footprint and
allows spatial validation to pass. The JS comparison reads the original files from the reference commit.

[Airport trips](../../examples/python/airport_trips.py) computes medians separately for JFK and
LaGuardia and normalizes the duration counts within each airport. The benchmark sends the widget’s
actual brush IDs to [the notebook helper](taxi.py), renders the updated distribution and compares
it with JS. It also compares shares after changing the destination from zone 161 to 162.

[Taxi cohorts](../../examples/python/taxi_cohorts.py) takes the first 400 trips in each cohort.
The test hashes each point’s cohort, duration, fare and hour in order. It compares the original
IDs in every bin and checks a click selecting 17 trips across the two scatterplots. The reference
uses separate tables, so the test converts weekend IDs to positions in the combined table.

The [notebook](../../examples/jupyter/taxi_routes.ipynb) uses widget observers for route changes.
For P12 the helper simulates a map pick of zone 87 and the browser compares all 257 trips to zone 230.
Both tests render the updated map, check the active zone IDs and count highlighted pixels.
They double-click Midtown Center and verify the widget reports zone 161.
On standalone pages the test switches routes through the menus, double-clicks Midtown Center
and checks that the drop-off menu updates. It also clears the P11 brush and verifies all 16
duration shares return to their original values.
The first polygon table is an undrawn extent covering NYC. Without it, the background zones
clip away the selectable zones and parts of the route lines. The direct grammar path covers
initial charts only. The benchmark does not drive Jupyter’s browser interface or compare
exact styling, fit geometry, timeline point clicks or scatterplot brushing.

## P10 Manhattan noise reports

[The Python example](../../examples/python/noise_series.py) groups 2,538 reports by weekday or weekend
and divides each hourly total by the number of dates in that group. The benchmark compares timestamps,
rates and original row IDs for all 48 points and membership of all 414 hexagons across the three runs.
It checks three annotation labels and compares selected IDs after brushing the timeline (422 rows)
and clicking a hexagon (1,576 rows). The reference also supports timeline clicks. The Python example
uses a brush there. The custom tick callback, palette and vertical spacing differ, so visual parity remains open.

## P09 linked plots

The test runs [two_linked_plots.py](../../examples/python/two_linked_plots.py) with the tagged Gallery data.
At 1000 × 960, brushing the left 40% selected the same 22 neighborhoods in all three paths.
Hovering a point highlighted feature 0 on the map and histogram. Hovering a bin highlighted feature 17 on
the map and scatterplot. Clicking that bin updated the existing selection to the same 26 features in each run.
Moving off the marks cleared hover. The separate filter checks in `tests/trait-gestures.spec.ts` cover a filtered
table and map, original row positions and clearing with hidden features. P09 itself only highlights.

## S03 and S04 controls

The reference, standalone grammar, widget and HTML runs matched on all control states. The camera eye, map
instance and building selection stayed unchanged. These checks cover interactions. The rendered pixels and
source geometry have not been compared for these two cases.

## First measurements

Chrome at 1000 × 760 CSS pixels, Autark 5.0.0, grammar 5.7.3.

- **D03** matched all three geometry hashes. Paris had 20 features, Manhattan 38 and Chicago 77.
  Each workspace used EPSG:3395 and a 0.01 grid.
- **I02** matched 3,880 buildings and the skipped-ID sequence `[] → [0] → []`.
- **I03** loaded 725 roads in each run. The two declarative runs reached the same final eye position.
  Only the reference traversed the street route and replayed it.
- **T04** matched all 999,249 elevations and their bounds. The grammar and widget image samples were
  identical. The JS-to-widget mean channel difference was 11.78 out of 255. At zoom 13 the JS map
  showed the city while both declarative views showed a few streets. Autark's `initialTileView`
  uses viewport height and field of view. The grammar's map adapter sets distance to
  `10000 / 2 ** (zoom - 10)`, or 1,250 here. Keep the literal zoom in the benchmark to expose the discrepancy.
- **P02** highlighted the same 22 of 38 features in all three maps.
- **A04** matched every unsmoothed cell. With the original Gallery smoothing, 2,786 of 3,600 cells
  differed at the standard resolution and 10,888 of 14,400 differed at the fine resolution.

## T04 after adopting web map zoom

At the original zoom 13, all three cameras sit 17,530.85 workspace units above their targets. The mean absolute
channel difference between the Gallery and the widget dropped from 11.78 to 0.70 out of 255. Grammar and widget
differed by less than 0.001. All 999,249 elevations and the bounds matched. This comparison covers the sampled
terrain scene and excludes controls, attribution and the surrounding page.

## I03 after enabling camera routes

The local grammar and widget follow the tagged Hudson River Greenway path. All three runs load roads first
to establish the same origin. They match on 725 roads and nine poses. The test clicks Replay in the Gallery
and widget and calls the standalone grammar tour's replay method. All three reproduce their first run.

## P02 after enabling linked hover

With the local adapter, hovering a point highlighted neighborhood 0 and hovering the map highlighted point 19
in all three runs. Each highlight cleared on exit. All 22 brushed features stayed selected.

## A04 after enabling smoothing

The local smoothing build matches all 3,600 cells at sigma 1.5 and all 14,400 at sigma 3
within 1e-6. Disabling smoothing in the JS control changes 2,786 and 10,888 cells respectively.
The two resolutions are run separately. The interactive resolution selector remains outside this test.

## P02 and P08 linked views

Run `npm run test:parity -- P02 P08` with the environment above. At 1000 × 760,
P02 compares views after brushing 22 of 38 features and P08 after clicking a box
among 13 districts to highlight neighborhoods 0, 1 and 2. Each comparison uses the
central 880 × 280 map region and the full chart SVG including labels. Blank images,
different dimensions or a mean absolute RGB error of 2 or more on a 0–255 scale fail.

| View | Size | JS vs grammar | JS vs Python widget |
| --- | --- | ---: | ---: |
| P02 map | 880 × 280 | 0 | 0 |
| P02 scatterplot | 760 × 500 | 0 | 0.000645 |
| P08 map | 880 × 280 | 0 | 0 |
| P08 box plot | 1000 × 380 | 0 | 0.010439 |

Before matching the JS camera with `ak.Camera(fit_bounds=True)`, the grammar map
errors were 13.02 and 9.31. After fitting, widget errors were still 6.54 and 5.16.
Reserving the chart height before camera initialization brought both to zero.
