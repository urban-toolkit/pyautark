# Changelog

Notable changes to pyautark, newest first. Versions follow [Semantic Versioning](https://semver.org/); while the
version is below 1.0, a minor release may change the API.

## Unreleased

### Changed

- The widget bundle is built on Autark `5.0.0-rc.3` (it was `5.0.0-rc.2`), which defines a recorded CRS in each
  loaded copy of autk-core. autk-grammar stays at `5.7.0`.

## 0.2.0 (2026-12-04)

Runs on Autark 5 (`5.0.0-rc.2`) and autk-grammar `5.7.0`, the grammar release built on it.

### Added

- `Map(basemap=...)` and `Basemap`: web map tiles under the layers, from a preset or a custom tile URL with its
  attribution.
- `Scale(colors=...)`: a categorical layer's own colors, one per domain entry.
- `hidden` widget trait: hide features of a table without rebuilding the map.
- `feature_tooltip` widget trait: a tooltip beside the pointer for the features of a table.

### Changed

- The widget bundle is built on Autark `5.0.0-rc.2` and autk-grammar `5.7.0`.
- `Scale` takes a `scheme` or `colors`, not both.
- A basemap needs a title, and its title cannot be that of a layer.

### Fixed

- A link that names a layer present on several maps resolves to the layer of one map.
- Generated map ids no longer collide with explicit map names.
- The UrbanSpec schema ships inside the package, taken from the grammar the widget is built with.
- The native window serves only the datasets a spec declares, relative paths included.

## 0.1.0 (2026-11-29)

First release on PyPI.

### Added

- Python builders that emit an UrbanSpec, run in the browser by autk-grammar, in Jupyter (anywidget), a standalone
  HTML file, or a native window (pywebview).
- Plot builders for bar charts, parallel coordinates, heat matrices, event series and time series.
- `Layer(visible=False)`: a layer that is loaded but not drawn.
- `title` and `margins` on `Histogram` and `Scatterplot`.
- `pick` and `picked` widget traits, to report what is picked on the map.

### Changed

- The Python package is imported as `pyautark` (`import pyautark as ak`); it was `autark`.
- Spec v0.1 and its runtime are gone; UrbanSpec is the only specification.
