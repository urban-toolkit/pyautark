<div align="center">
  <img src=".doc/images/pyautark-logo.png" alt="pyautark logo" height="150"/></br>

  <h1>pyautark</h1>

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

- `python/` — the `pyautark` package (`python/pyautark/`), its packaging and its unit tests (`python/tests/`)
- `autk-runtime/` — the source of the anywidget bundle that runs an UrbanSpec with `AutkGrammar`; its build is
  committed in `python/pyautark/static/`
- `examples/` — Python scripts (`python/`), notebooks (`jupyter/`), UrbanSpec files (`specs/`), the taxi dashboards
  (`taxi/`) and the sample data they read (`data/`, with its [sources](examples/data/README.md))
- `tests/` — browser tests (Playwright, Chrome with WebGPU) and the parity benchmark against the Autark Gallery
- `scripts/` — release and build helpers

## Upstream Autark modules

- `@urban-toolkit/autk` — complete toolkit package
- `@urban-toolkit/autk-core` — shared low-level core package
- `@urban-toolkit/autk-db` — spatial database
- `@urban-toolkit/autk-compute` — WebGPU computation engine
- `@urban-toolkit/autk-map` — 2D/3D map visualization library
- `@urban-toolkit/autk-plot` — D3-based plot library
- `@urban-toolkit/autk-grammar` — the UrbanSpec and the engine that runs it

## Dependency model

The widget is built from published packages: `autk-runtime/package.json` pins `@urban-toolkit/autk` 5.0.0
and `@urban-toolkit/autk-grammar` 5.7.5, and `npm ci` installs them. The build copies the grammar's
schema next to the widget, so `spec.validate()` always matches the engine.

### Testing an unreleased grammar

To try grammar changes before they are on npm, build a local package from an autk-grammar checkout.
The helper includes any uncommitted changes and leaves the checkout and its dependencies untouched.
Do not merge a widget built this way.

```sh
python3 scripts/build_local_grammar.py ../autk-grammar
```

Keep the printed review directory. To replay it with any grammar checkout containing
the base commit, substitute its path for `build/grammar-EXAMPLE` below. Only replay
trusted patches because the build runs npm scripts.

```sh
review=build/grammar-EXAMPLE
python3 scripts/build_local_grammar.py ../autk-grammar --replay "$review"
npm ci
npm install --workspace @urban-toolkit/autk-runtime --no-save --ignore-scripts "$review"/*.tgz
make verify
npm test
npm run test:parity
```

The last command also requires the [reference checkout](tests/parity/README.md).
Each build records archive, engine and schema checksums in `sha256.json`.
The widget build copies the installed schema to `python/pyautark/static/urbanspec.json`
for Python validation. A release is always built from a published grammar: pin it,
refresh the lockfile and rebuild the widget from a clean install ([RELEASING.md](RELEASING.md)).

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

pyautark is on [PyPI](https://pypi.org/project/pyautark/). It needs Python 3.11 or later and has no required dependencies:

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

The wheel already contains the browser bundle, so Node is only needed to rebuild it
([CONTRIBUTING.md](CONTRIBUTING.md)).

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

```bash
make lint        # ESLint
make typecheck   # rebuild the widget, then check its types
make verify      # lint, typecheck and the Python tests
make clean       # remove node_modules and build output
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

# Validate an example's own spec (an example that ends in ak.cli(spec))
python examples/python/simple_geojson_map.py --validate
```

The engine itself is tested in autk-grammar (`npm run test:e2e` there). The tutorial repository has `scripts/check.py`, which runs its notebooks and draws every widget in Chrome.

## Documentation

- `python/README.md` — Python API details, the table of Python names against UrbanSpec fields, and the rules worth knowing
- `examples/` — working examples (`examples/specs/` are UrbanSpec files)
- `CHANGELOG.md` — what changed in each release
- `RELEASING.md` — how a release is made: the checks before a tag, and what the tag sets off
- `CONTRIBUTING.md` — how to set up a clone, run the checks and propose a change
- `SECURITY.md` — how to report a vulnerability
- the [pyautark tutorial](https://github.com/ctsilva/pyautark-tutorial) — notebooks

## Notes

Autark requires WebGPU in the browser runtime. Chrome and Edge support it by default; Firefox typically requires Nightly and manual enablement.

## License and acknowledgements

pyautark is licensed under the [MIT License](LICENSE). Copyright (c) 2026 Autark.
Third-party dependencies, datasets, imagery, and other third-party assets remain subject to their respective licenses and attribution requirements:
the packages built into the browser bundle are listed with their licenses in
[THIRD_PARTY_LICENSES.txt](python/pyautark/static/THIRD_PARTY_LICENSES.txt), and the example datasets in
[examples/data/README.md](examples/data/README.md).

If you use pyautark in research, please cite the [Autark paper](https://arxiv.org/abs/2604.20759) ([CITATION.cff](CITATION.cff)).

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
