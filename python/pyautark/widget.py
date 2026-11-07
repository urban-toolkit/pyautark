"""anywidget-based Jupyter display for Autark specs.

The widget ships a bundled runtime inside the Python package, so
it works in Jupyter, JupyterLab, VS Code, and Colab without any local server.
DuckDB sidecar assets are packaged next to the widget bundle and may be
resolved by hosts that expose sibling files; otherwise autk-db falls back to
its CDN strategy.

Note: because there is no local data server in this mode, data sources must
use absolute URLs or inline ``values``; root-relative URLs (``/examples/...``)
cannot be resolved.
"""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any

_STATIC_DIR = Path(__file__).parent / "static"
_WIDGET_ESM = _STATIC_DIR / "autark-widget.js"

_widget_class: type | None = None


def _read_widget_esm() -> str:
    """Return the bundled widget runtime source, or raise with a build hint."""
    if not _WIDGET_ESM.exists():
        raise RuntimeError(
            f"Bundled widget runtime not found: {_WIDGET_ESM}. "
            "Build it with: cd autk-runtime && npm run build:widget"
        )
    return _WIDGET_ESM.read_text(encoding="utf-8")


def _build_widget_class() -> type:
    try:
        import anywidget
        import traitlets
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "The Autark widget requires anywidget. Install it with: pip install pyautark[widget]"
        ) from exc

    if not _WIDGET_ESM.exists():
        raise RuntimeError(
            f"Bundled widget runtime not found: {_WIDGET_ESM}. "
            "Build it with: cd autk-runtime && npm run build:widget"
        )

    class AutarkWidget(anywidget.AnyWidget):
        """Jupyter widget that renders an Autark spec with the bundled runtime.

        Attributes:
            spec: The UrbanSpec dict being rendered (re-renders on change).
            height: CSS height of the widget container.
            selections: Updated by the frontend whenever a plot selection
                changes: ``{plot_id: [feature_id, ...]}`` (a plot's id is its selection's name). Observe it
                with ``widget.observe(handler, names="selections")``.
            pick: Tables whose features can be picked, by a double click on the map. Picking is switched on for the
                layer that draws each table (the last, if several do).
            picked: The features picked, as ``{table: [position, ...]}``, positions in the row order of the data sent;
                picking a feature again takes it out. The frontend sets it as features are picked. Set it from Python
                to highlight exactly those features (an empty list clears them); it is applied again after a new
                ``spec``. Observe it with ``widget.observe(handler, names="picked")``.
        """

        _esm = _WIDGET_ESM
        spec = traitlets.Dict({}).tag(sync=True)
        height = traitlets.Unicode("640px").tag(sync=True)
        selections = traitlets.Dict({}).tag(sync=True)
        pick = traitlets.List([]).tag(sync=True)
        picked = traitlets.Dict({}).tag(sync=True)

    return AutarkWidget


def _warn_on_relative_urls(spec_dict: dict[str, Any]) -> None:
    data = spec_dict.get("data")
    if not isinstance(data, list):
        return
    for entry in data:
        if not isinstance(entry, dict):
            continue
        for key, url in entry.items():
            if not key.endswith("FileUrl") or not isinstance(url, str):
                continue
            if not url.startswith("/") or url.startswith("//"):
                continue
            warnings.warn(
                f"Data source URL {url!r} is root-relative. The widget has no local "
                "server to resolve it against; use an absolute URL or inline values.",
                UserWarning,
                stacklevel=3,
            )


def create_widget(spec: Any, *, height: str = "640px") -> Any:
    """Create an anywidget instance rendering the given spec.

    @param spec: An AutarkSpec (or plain dict spec).
    @param height: CSS height of the widget container.
    @returns An ``anywidget.AnyWidget`` subclass instance; display it in a
        notebook cell or compose it with other ipywidgets.
    """
    global _widget_class
    if _widget_class is None:
        _widget_class = _build_widget_class()

    spec_dict = spec.to_dict() if hasattr(spec, "to_dict") else spec
    _warn_on_relative_urls(spec_dict)
    return _widget_class(spec=spec_dict, height=height)
