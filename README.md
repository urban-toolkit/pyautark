<div align="center">
  <img src="./image.png" alt="Autark Logo" height="150"/></br>

  <h1>Autark Python Wrapper</h1>

  <br>
  <p><strong>A serverless, modular toolkit to streamline the prototyping of urban visual analytics systems.</strong></p>

  <p>
    <a href="https://arxiv.org/abs/2604.20759">Paper</a> ·
    <a href="https://autarkjs.org/">Website</a>
  </p>
</div>
<br>

Python bindings for [Autark](https://autarkjs.org/). You describe an urban visual analytics view with Python objects; pyautark turns it into an **UrbanSpec**, the JSON specification of [autk-grammar](https://github.com/urban-toolkit/autk-grammar), and a small browser bundle runs that spec with the Autark modules, in Jupyter, an HTML file or a native window.

New to it? Work through the notebooks of the **[pyautark tutorial](https://github.com/ctsilva/pyautark-tutorial)**, modeled after the [Autark tutorial](https://github.com/ctsilva/autark-tutorial): formats, data, maps, plots and GPU computing, one notebook each.

Autark provides a client-side platform for implementing urban visual analytics software. It supports loading, storing, querying, joining, and exporting physical and thematic urban data using standard formats such as OpenStreetMap, GeoJSON, and GeoTIFF. By using GPU acceleration, Autark enables the implementation of algorithms for sophisticated urban analyses, such as shadow and visibility analysis, as well as classic machine learning algorithms such as regression and clustering. Finally, it provides a collection of interactive plots and a 3D map for visualizing urban data.

## What is in this repository?

- `python/` — Python API, packaging, examples, and tests
- `autk-runtime/` — the anywidget bundle that runs an UrbanSpec with `AutkGrammar`
- `examples/` — example specs and sample data

## Upstream Autark modules

- `@urban-toolkit/autk` — complete toolkit package
- `@urban-toolkit/autk-core` — shared low-level core package
- `@urban-toolkit/autk-db` — spatial database
- `@urban-toolkit/autk-compute` — WebGPU computation engine
- `@urban-toolkit/autk-map` — 2D/3D map visualization library
- `@urban-toolkit/autk-plot` — D3-based plot library
- `@urban-toolkit/autk-grammar` — the UrbanSpec and the engine that runs it

## Dependency model

This branch uses the published Autark 5.0.0 packages and a **local, unreleased grammar**.
The runtime manifest and lockfile pin `@urban-toolkit/autk-grammar` to npm 5.7.3.
The local package has the same version string but different engine code and schema.
An ordinary `npm ci` restores the published grammar. The widget build checks for camera fitting
and planar point sizes before clearing its output directory, so that version fails early.

### Testing an unreleased grammar

Use a clean autk-grammar checkout at commit
`9487da9888e5aacc799ebfb25600204fa3da279c` on `feat/heatmap-smoothing`.
This commit contains the local changes used for the bundled widget, including zoom.
The build used Node 24.20.0 and npm 11.19.0. The grammar commit must be available
locally until the changes are published.

From the pyautark root, run the isolated build below. The helper includes any
uncommitted grammar changes and leaves the checkout and its dependencies untouched.

```sh
python3 scripts/build_local_grammar.py ../autk-grammar-smoothing
```

Keep the printed review directory. To replay it with any grammar checkout containing
the base commit, substitute its path for `build/grammar-EXAMPLE` below. Only replay
trusted patches because the build runs npm scripts.

```sh
review=build/grammar-EXAMPLE
python3 scripts/build_local_grammar.py ../autk-grammar-smoothing --replay "$review"
npm ci
npm install --workspace @urban-toolkit/autk-runtime --no-save --ignore-scripts "$review"/*.tgz
make verify
make test-python
npm test
npm run test:parity
```

The last command also requires the [reference checkout](tests/parity/README.md).
The adapter tarball used for review has SHA-256
`24dbf419f4a822e2ed70681a03e6b40b442fdc7c1957d7844f385284739ee3ca`.
Each build records archive, engine and schema checksums in `sha256.json`.
The widget build copies the installed schema to `python/pyautark/static/urbanspec.json`
for Python validation. Before release, pin a published grammar containing these changes,
refresh the lockfile and rebuild both artifacts from a clean install. The ordinary
published-pin CI job remains blocked until then.

## Python API

The Python API provides a declarative way to build Autark visualizations:

1. Author the visualization with Python objects (`name`, `source`, `Link`, `Compute.gpgpu`, ...)
2. Each object serializes itself as part of an [UrbanSpec](https://github.com/urban-toolkit/autk-grammar), the specification autk-grammar runs
3. The browser bundle runs that UrbanSpec as it is with `AutkGrammar` (autk-db, autk-compute, autk-map, autk-plot)

There is one specification and one engine. `spec.to_dict()` is a plain UrbanSpec, so it also runs in any other autk-grammar host.

### Quick example

```python
import pyautark as ak

neighborhoods = ak.GeoJSON(
    "neighborhoods",
    url="/data/neighborhoods.geojson",
    coordinate_format="EPSG:4326",
    layer_type="polygons"
)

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

spec.to_dict()        # the UrbanSpec, plain JSON-able Python
spec.save_json("spec.json")
spec.save_html("map.html")
spec.validate()       # against the packaged UrbanSpec schema (needs jsonschema)
spec.widget()
# spec.window(height="760px")  # requires desktop extras
```

### What the builders write

Python keeps its own words and each builder writes its part of the UrbanSpec: `name` becomes `outputTableName`, a source's `url` becomes `geojsonFileUrl` (or `csvFileUrl`, ...), a layer's source becomes `dataRef`, `SpatialJoin` and `Heatmap` go to `data`, `Compute.gpgpu` and `Compute.render` to `compute`, maps to `map`, plots to `plot`, and a `Link` becomes an entry of `links`. A plot with a selection takes the selection's name as its id; that name is also the key of `widget.selections`.

What the grammar has no field for is reported with a `UserWarning` and left out (for example `strokeWidth`, or sizing a layer by a field). The old spec format (v0.1), its runtime and its schema are gone: there is one specification and one engine. `python/README.md` has the table of Python names against UrbanSpec fields.

### Features

- Declarative Python objects that serialize as UrbanSpecs
- Data sources for GeoJSON, CSV (latitude/longitude or WKT), OpenStreetMap (place or `bbox`, Overpass or PBF), JSON, and GeoTIFF
- Spatial operations including spatial joins and heatmaps
- Compute transforms: GPGPU (WGSL per feature) and render-based analysis such as sky exposure
- Interactive maps and plots (histograms, bar charts, box plots, scatterplots, hexbins, tables, parallel coordinates, heat matrices, time series)
- Jupyter integration via bundled widget rendering
- Native window display via pywebview
- Selection state observable back in Python
- pandas and GeoPandas helpers
- Standalone HTML export, including [interactive taxi dashboards](python/README.md#standalone-taxi-dashboards)

## Installation

### Python package

pyautark is on [PyPI](https://pypi.org/project/pyautark/). It needs Python 3.10 or later and has no required dependencies:

```bash
pip install pyautark
pip install "pyautark[widget]"      # Jupyter widget (anywidget)
pip install "pyautark[validation]"  # check a spec against the UrbanSpec JSON Schema
pip install "pyautark[desktop]"     # native window (pywebview)
```

To work on pyautark itself, install it from a clone instead:

```bash
cd python
pip install -e ".[dev]"
```

### Upstream JavaScript packages

Install the full toolkit when needed:

```bash
npm install @urban-toolkit/autk
```

Or individual modules:

```bash
npm install @urban-toolkit/autk-core
npm install @urban-toolkit/autk-db
npm install @urban-toolkit/autk-compute
npm install @urban-toolkit/autk-plot
npm install @urban-toolkit/autk-map
```

## Running the code

The supported root commands are defined in `./Makefile`.

### Run Jupyter examples

```bash
make jupyter
```

This creates a local virtual environment in `.venv-jupyter`, installs notebook dependencies plus `./python[widget]`, and opens Jupyter from `examples/`.

### Run a Python example in a desktop window

```bash
make python EXAMPLE=osm_pbf.py
```

Alias:

```bash
make example-python EXAMPLE=osm_pbf.py
```

This creates `.venv-python`, installs `./python[desktop]`, and runs `examples/python/<EXAMPLE>`.

### Lint, typecheck, verify, clean

Install the [local grammar](#testing-an-unreleased-grammar) before running the build or typecheck.

```bash
make lint
make typecheck
make verify
make clean
```

## Jupyter and widget notes

`spec.widget()` renders using a bundled runtime inside the Python package, so no local server is required. This works in Jupyter, JupyterLab, VS Code, and Colab. Selection state can be observed from Python via `widget.selections` (`{plot id: [feature ids]}`).

Give plots in a grid a `width` and `height` (pixels) so they fit their cells. A kernel keeps the bundle it loaded: after rebuilding it (`cd autk-runtime && npm run build`), restart the kernel and reload the page.

## Testing

```bash
# Python tests
make test-python

# Type check
make typecheck

# Draw every example in Chrome (WebGPU) and brush a linked histogram with the mouse
npm test

# Check the example specs against the UrbanSpec schema
npm run validate:specs

# Validate an example's own spec
python examples/python/spatial_join.py --validate
```

The engine itself is tested in autk-grammar (`npm run test:e2e` there). The tutorial repository has `scripts/check.py`, which runs its notebooks and draws every widget in Chrome.

## Documentation

- `python/README.md` — Python API details, the table of Python names against UrbanSpec fields, and the rules worth knowing
- `PLAN.md` — what was done to retire spec v0.1, and what is left
- `examples/` — working examples (`examples/specs/` are UrbanSpec files)
- `CHANGELOG.md` — what changed in each release
- `RELEASING.md` — how a release is made: the checks before a tag, and what the tag sets off
- the [pyautark tutorial](https://github.com/ctsilva/pyautark-tutorial) — notebooks

## Notes

Autark requires WebGPU in the browser runtime. Chrome and Edge support it by default; Firefox typically requires Nightly and manual enablement.

## License and acknowledgements

pyautark is licensed under the [MIT License](LICENSE). Copyright (c) 2026 Autark.
Third-party dependencies, datasets, imagery, and other third-party assets remain subject to their respective licenses and attribution requirements.

pyautark is the Python interface to [Autark](https://github.com/urban-toolkit/autark), which is developed by a team of researchers from UFF, FGV, NYU, and UIC.

<p>
  <img src=".doc/images/uff.svg" alt="UFF" height="36">
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src=".doc/images/fgv.svg" alt="FGV" height="22">
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src=".doc/images/nyu.svg" alt="NYU" height="38">
  &nbsp;&nbsp;&nbsp;&nbsp;
  <img src=".doc/images/uic.svg" alt="UIC" height="36">
</p>

Autark is part of [OSCUR](https://oscur.org/), the Open-Source Cyberinfrastructure for Urban Computing project, supported by the National Science Foundation under Awards [#2411221](https://www.nsf.gov/awardsearch/show-award/?AWD_ID=2411221), [#2411222](https://www.nsf.gov/awardsearch/show-award/?AWD_ID=2411222), and [#2411223](https://www.nsf.gov/awardsearch/show-award/?AWD_ID=2411223), with additional support from CNPq and FAPERJ. Any opinions, findings, and conclusions or recommendations expressed in this material are those of the authors and do not necessarily reflect the views of the National Science Foundation or other funding agencies.

<a href="https://oscur.org/"><img src=".doc/images/oscur-logo-gray.png" alt="OSCUR: Open-Source Cyberinfrastructure for Urban Computing" width="220"></a>
