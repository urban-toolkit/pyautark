# Coverage of the Gallery, tutorial and Guide

The [inventory](parity.csv) compares 39 Gallery examples, 50 tutorial figures and
105 Guide components. Each row names one reference. An unknown cell means we have no
measurement for that dimension. A matching handler, a valid schema and matching pixels
answer different questions.

## Reference versions

- The Gallery uses [Autark 5.0.0](https://github.com/urban-toolkit/autark/tree/27750076fdacf02151cc8eb27947717d54d32c59/gallery).
- The [tutorial](https://github.com/urban-toolkit/autarkjs.org/tree/0f3465d541808cec301d5efc341c31a0ddeebde4/tutorial)
  and [Guide](https://github.com/urban-toolkit/autarkjs.org/tree/0f3465d541808cec301d5efc341c31a0ddeebde4/guide)
  use the documentation repository at `0f3465d5`. Append the inventory's source path and line
  fragment to the GitHub blob URL for that commit. The 45 earlier tutorial IDs are stable.
  The five section IDs from the report now refer to verified source figures.
- The December report grouped Guide examples into [53 assessments](guide-report.csv).
  Its totals of 73 playgrounds and five tab groups describe a different snapshot. Keep those
  ratings separate from the individual components in the current source.

| Website source | References | Grammar option | Python option |
| --- | ---: | ---: | ---: |
| Tutorial figures | 50 | 25 | 22 |
| Guide playgrounds | 98 | 67 | 56 |
| Guide API tabs | 7 | 6 | 6 |

All 56 Python playgrounds constructed specs that validated against the packaged schema.
Their API status is partial because a valid spec alone cannot establish equivalent behavior.
The checker skips the final widget call. Browser execution and fidelity for the Guide remain
unknown. In particular, the Guide's geographic workspace example gives its input a CRS and
a workspace name but omits the JavaScript workspace's precision grid and storage CRS.
Compare [workspace_crs.py](../../examples/python/workspace_crs.py) before relying on it.

To reproduce from the pyautark root, use a checkout of `urban-toolkit/autarkjs.org`
containing the pinned revision. The first command requires only the standard library.
The last command runs the pinned Guide's Python assignments and needs jsonschema.
Review the snippets before changing the pinned source.

```sh
python3 tests/check_parity.py
python3 tests/parity/check_site.py ../autarkjs.org
python3 tests/parity/check_site.py ../autarkjs.org --builders
```

## Six Python notebooks

The [tutorial](https://github.com/ctsilva/pyautark-tutorial/tree/preview/grammar-parity) working tree is based on
`cc7f472` with local lesson updates. The initial run used pyautark commit `4459b4c`.
Each notebook runs in a fresh kernel, in cell order. The recorder captures specs at
widget creation. Chrome replays them together on one page per notebook. A later Python
trait change or a human gesture requires its own check. The harness does not replay
Jupyter callbacks. These counts combine the initial run and focused reruns after edits.

| Lesson | Widgets | Reference coverage |
| --- | ---: | --- |
| 01 Overview | 1 | Environment check, map and JSON inspection. The website has no figure ID for this introduction. |
| 02 Formats | 6 | GeoJSON, WKT, mixed CSV, GeoTIFF metadata and OSM XML use the corresponding samples. Café filtering uses a bundled PBF in place of live Overpass. |
| 03 Data | 7 | Named workspace, region query, CSV, SQL ranking, joins and smoothing. The website filters and groups OSM features. The notebook uses neighborhood areas and noise reports. |
| 04 Maps | 11 | Neighborhoods and noise, layers, OSM, heatmap, thematic color and Python interactions. The noise grid now matches. Road categories, join target and selection workflow differ. |
| 05 Plots | 8 | Numeric input conversion, scatterplot, histogram, linked plots, table filtering, district boxes, grouped scatterplot and monthly series. |
| 06 Compute | 6 | Load and validate buildings, compute floor area, two outputs and compactness, run SQL after GPU compute, measure multipart geometry and sort sky exposure. The road data and sky display differ from the website. |

Execution records a pass for a corresponding Python exercise that ran, partial for a
substitute exercise, and unknown for an unverified operation. Plain Python file reading
and input checks have no pyautark API requirement. No pixel or gesture scores are inferred
from running cells. Eleven local data files have identical Git blob IDs to the website's
tutorial inputs. The neighborhoods file is under `shared/` on the website and `map/` locally.
The local PBF differs from the website's Overpass snapshots.

| Previously unverified ID | Website exercise | Python evidence |
| --- | --- | --- |
| db-5.1 | Query a named region | Lesson 03, `region-query`. DuckDB returned IDs 1 and 2 using explicit spatial SQL. No live selection compiler. |
| map-7.1 | Native region editor | Lesson 04, `editor-map` rendered the native editor with the same initial ring. Editing gestures in this lesson remain unverified. |
| plot-4.1 | Series, domains, and references | Lesson 05, cell `area-groups` uses the median split, domains, mean, centroid and regression line. |
| plot-5.1 | Series-aware linked selections | Lesson 05, cell `scenario-selection` renders two monthly series and links points to scenario rows. Selection shares remain unverified. |
| compute-2.6 | Measure a multipart road | Lesson 06, cell `multipart-length` displayed 7 m for segments of 3 and 4 m separated by a gap of 97 m. |

For the 64-building sample, the five largest GPU floor-area estimates in the SQL table
agreed with CPU products of area and floors within 0.02 square meters. The largest was
423,384 for 3 World Trade Center. This checks five values, leaving full-table fidelity open.

## Linked views

[Gallery checks](README.md) compare P02 and P08 after the same user actions in JavaScript,
the grammar and the Python widget. Without fitting, both maps showed a close-up. Fitting
alone left the widget canvas stretched because the plot acquired its height after camera
initialization. Reserving the plot height fixed both comparisons. The widget also gives
HTML tables a definite height so that long tables scroll inside their output. The recorded
64-row metrics table scrolled 1,760 pixels of content in a 374-pixel viewport.

The preview branch includes both widget fixes. To inspect the table layouts from
the tutorial checkout, run `uv run --locked python scripts/check.py 03 05 06`.

## Follow-up to the gap report

The six lessons now contain 39 widgets. The follow-up ran just the changed cells with
their prerequisites and the local widget. The earlier evidence still applies to unchanged cells.

- `formats-03` and `formats-04` read the mixed WKT rows and inspect the 5 × 5 GeoTIFF.
  The sample has a top-left origin at (−10, 10) and a one-degree step. The notebook
  displays the raw GeoKey directory. It does not implement a general GeoTIFF decoder.
- `db-03` uses a named `nyc` workspace with EPSG:3395 and a 0.01 grid. The table,
  spatial query and result view all use it. Switching the active workspace of an existing
  database remains outside this example.
- `db-5.1` compares a fixed ring using Shapely and DuckDB `ST_Covers`. The table
  displayed (1, −74.016, 40.704) and (2, −74.010, 40.710). Changing the map editor
  does not update the query.
- `map-07` rendered the 100 × 15 noise grid at distance 700 with sigma 1 and
  percentiles 5 and 99. This checks execution, leaving raster and pixel agreement open.
- `map-7.1` rendered the selection controls and Lower Manhattan region. The JavaScript
  console listener for selection edits is outside this comparison.

The website source counts above remain pinned to the original audit. The local website
branch documents the preview separately. Both new Python examples built and validated
against the preview schema. They have not been exercised in a browser.
