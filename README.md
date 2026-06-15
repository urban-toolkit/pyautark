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

Python bindings and runtime packaging for [Autark](https://autarkjs.org/). This repository focuses on the Python API and the supporting TypeScript runtime used to render Autark specifications in HTML, Jupyter, and native desktop windows.

Autark provides a client-side platform for implementing urban visual analytics software. It supports loading, storing, querying, joining, and exporting physical and thematic urban data using standard formats such as OpenStreetMap, GeoJSON, and GeoTIFF. By using GPU acceleration, Autark enables the implementation of algorithms for sophisticated urban analyses, such as shadow and visibility analysis, as well as classic machine learning algorithms such as regression and clustering. Finally, it provides a collection of interactive plots and a 3D map for visualizing urban data.

## What is in this repository?

- `python/` — Python API, packaging, examples, and tests
- `autk-runtime/` — TypeScript runtime and bundled widget assets
- `schema/` — Autark specification schema
- `examples/` — example specs and sample data
- `gallery/` — browser app used for runtime development

## Upstream Autark modules

- `@urban-toolkit/autk` — complete toolkit package
- `@urban-toolkit/autk-core` — shared low-level core package
- `@urban-toolkit/autk-db` — spatial database
- `@urban-toolkit/autk-compute` — WebGPU computation engine
- `@urban-toolkit/autk-map` — 2D/3D map visualization library
- `@urban-toolkit/autk-plot` — D3-based plot library

## Dependency model

This repository does **not** vendor the Autark source packages. It consumes the published npm packages instead.

Current target package version:

```bash
npm install @urban-toolkit/autk@2.4.1
```

## Python API

The Python API provides a declarative way to build Autark specifications:

1. Author structured specs in Python
2. Serialize them to JSON
3. Execute them in the TypeScript runtime
4. Render and compute in the browser with WebGPU and DuckDB-WASM

### Quick example

```python
import autark as ak

neighborhoods = ak.GeoJSON(
    "neighborhoods",
    url="/data/neighborhoods.geojson",
    coordinate_format="EPSG:4326",
    layer_type="polygons"
)

spec = ak.Spec(
    metadata=ak.Metadata(title="Neighborhood Map"),
    workspace=ak.Workspace(coordinate_format="EPSG:4326"),
    data=[neighborhoods],
    views=[
        ak.Map(
            camera=ak.Camera(zoom=12),
            layers=[
                ak.Layer(neighborhoods, type="polygons")
                    .style(color="#3498db", opacity=0.7)
            ]
        )
    ]
)

spec.save_json("spec.json")
spec.save_html("map.html")
spec.validate()
spec.widget()
# spec.window(height="760px")  # requires desktop extras
```

### Features

- Declarative Python objects mapped to Autark JSON specs
- Data sources for GeoJSON, CSV, OpenStreetMap, JSON, and GeoTIFF workflows
- Spatial operations including spatial joins and heatmaps
- Compute transforms including GPGPU and render-compute builders
- Interactive maps, histograms, scatterplots, and tables
- Jupyter integration via bundled widget rendering
- Native window display via pywebview
- Selection state observable back in Python
- pandas and GeoPandas helpers
- Standalone HTML export

## Installation

### Python package

Not yet published to PyPI; install from source:

```bash
cd python
pip install -e .
pip install -e ".[validation]"  # optional JSON Schema validation
pip install -e ".[widget]"      # optional Jupyter widget support
# pip install -e ".[desktop]"   # optional native window support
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

### Build the runtime

```bash
make build
```

This runs:

```bash
cd autk-runtime && npm run build
```

### Start development mode

```bash
make dev APP=gallery OPEN=/
```

This installs root npm dependencies, starts the runtime watcher, and starts the selected app dev server in parallel.

Examples:

```bash
make dev APP=gallery OPEN=/
make dev APP=gallery OPEN=/src/index.html
```

### Run Python tests

```bash
make test-python
```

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
make lint
make typecheck
make verify
make clean
```

## Jupyter and widget notes

`spec.widget()` renders using a bundled runtime inside the Python package, so no local server is required. This works in Jupyter, JupyterLab, VS Code, and Colab. Selection state can be observed from Python via `widget.selections`.

## Testing

```bash
# Python tests
make test-python

# Type check
make typecheck

# Validate examples manually
cd python
python -m mypy
python ../examples/python/simple_geojson_map.py --validate
python ../examples/python/csv_points_map.py --validate
python ../examples/python/spatial_join.py --validate
```

## Documentation

- `python/README.md` — Python API details
- `python/QUICKSTART.md` — quick start guide
- `PYTHON_API.md` — full API guide and current status
- `PYTHON_API_IMPLEMENTATION.md` — implementation tracker
- `examples/` — working examples

## Notes

Autark requires WebGPU in the browser runtime. Chrome and Edge support it by default; Firefox typically requires Nightly and manual enablement.

## License

MIT License
