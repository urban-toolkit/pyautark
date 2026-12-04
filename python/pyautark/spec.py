from __future__ import annotations

import json
from dataclasses import dataclass, field as dataclass_field
from pathlib import Path
from typing import Any

from ._serialise import Serializable, ref_name, to_plain
from .display import open_window, to_embedded_html
from .links import Link
from .transforms import Compute
from .views import Barchart, EventSeries, Heatmatrix, Histogram, Layer, Map, ParallelCoordinates, Scatterplot, Table, Timeseries

SCHEMA_URL = "https://autarkjs.org/schema/autk-grammar/v1.json"


@dataclass(frozen=True)
class Metadata(Serializable):
    """Information about the spec for the page that shows it. UrbanSpec has no place for it, so it is not serialized."""

    title: str | None = None
    description: str | None = None
    authors: list[str] | None = None
    created: str | None = None


@dataclass(frozen=True)
class AutarkSpec(Serializable):
    """A visualization, built from Python objects and serialized as an UrbanSpec (autk-grammar)."""

    views: list[Serializable]
    data: list[Serializable] | None = None
    transforms: list[Serializable] | None = None
    links: list[Link] | None = None
    layout: Serializable | None = None
    metadata: Metadata | dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if not self.views:
            raise ValueError("AutarkSpec requires at least one view")

    @property
    def title(self) -> str | None:
        meta = self.metadata
        return meta.get("title") if isinstance(meta, dict) else getattr(meta, "title", None)

    def to_dict(self) -> dict[str, Any]:
        data = [item.to_dict() for item in self.data or []]
        compute: list[dict[str, Any]] = []
        written: set[str] = set()  # tables a compute pass wrote; joins and heatmaps run before any pass
        for transform in self.transforms or []:
            if isinstance(transform, Compute):
                compute.append(transform.to_dict())
                if transform.output:
                    written.add(transform.output)
            else:
                late = written.intersection(transform.inputs())  # type: ignore[attr-defined]
                if late:
                    raise ValueError(
                        f"{type(transform).__name__} reads {sorted(late)}, written by a compute pass; "
                        "UrbanSpec runs joins and heatmaps before compute passes"
                    )
                data.append(transform.to_dict())

        maps = [view for view in self.views if isinstance(view, Map)]
        plots = [view for view in self.views if not isinstance(view, Map)]
        unknown = [view for view in plots if not isinstance(view, (Barchart, EventSeries, Heatmatrix, Histogram, ParallelCoordinates, Scatterplot, Table, Timeseries))]
        if unknown:
            raise TypeError(f"Unknown view: {type(unknown[0]).__name__}")

        map_dicts = [view.to_dict() for view in maps]
        names = [view.name for view in maps if view.name is not None]
        repeated = sorted({name for name in names if names.count(name) > 1})
        if repeated:
            raise ValueError(f"Two maps are named {repeated[0]!r}; give each map its own name")
        plot_dicts = [view.to_dict() for view in plots]
        self._check_plot_names(plot_dicts)
        links = self._links(maps, map_dicts, plots, plot_dicts)

        out: dict[str, Any] = {"$schema": SCHEMA_URL}
        for key, value in (("data", data), ("compute", compute)):
            if value:
                out[key] = value
        for key, value in (("map", map_dicts), ("plot", plot_dicts)):
            if value:
                out[key] = value[0] if len(value) == 1 else value
        if links:
            out["links"] = links
        layout = to_plain(self.layout)
        if layout:
            out["layout"] = layout
        return out

    @staticmethod
    def _check_plot_names(plot_dicts: list[dict[str, Any]]) -> None:
        """A plot without an id is known by its table, and autk-grammar refuses two plots known by one name."""
        known: dict[str, dict[str, Any]] = {}
        for plot in plot_dicts:
            key = plot.get("id", plot["dataRef"])
            if key in known:
                if "id" not in plot and "id" not in known[key]:
                    raise ValueError(f"Two plots of the table {key!r} have no name; give each plot a name=")
                raise ValueError(f"The plot name {key!r} is also the table of a plot without a name; give each plot a name=")
            known[key] = plot

    def _links(
        self,
        maps: list[Map],
        map_dicts: list[dict[str, Any]],
        plots: list[Any],
        plot_dicts: list[dict[str, Any]],
    ) -> list[dict[str, str]]:
        """Resolves each link to the plot that owns the selection and the map that draws the layer."""
        if not self.links:
            return []
        plot_ids = {
            plot.selection.name: plot_dict["id"]
            for plot, plot_dict in zip(plots, plot_dicts)
            if plot.selection is not None
        }
        # A map a link points at needs an id; unnamed maps get map1, map2, ... by position, skipping the names other
        # maps already have, so a generated id never collides with an explicit one.
        taken = {map_dict["id"] for map_dict in map_dicts if "id" in map_dict}
        for index, map_dict in enumerate(map_dicts, start=1):
            if "id" not in map_dict:
                number = index
                while f"map{number}" in taken:
                    number += 1
                map_dict["id"] = f"map{number}"
                taken.add(map_dict["id"])
        # Every layer a link can name: (map, its id, layer, its key). The key is how UrbanSpec names a layer in a
        # link: its title (the layer's id), else its table.
        layers = [
            (view, map_dict["id"], layer, layer.id if layer.id is not None else ref_name(layer.source))
            for view, map_dict in zip(maps, map_dicts)
            for layer in view.layers
        ]

        out = []
        for link in self.links:
            action = link.action or "highlight"
            if action != "highlight":
                raise NotImplementedError(f"Link action {action!r}: UrbanSpec links by highlighting only")
            selection = ref_name(link.selection)
            if selection not in plot_ids:
                raise ValueError(f"Link refers to selection {selection!r}, which no view declares")
            map_id, layer_key = _link_target(link.target, layers)
            out.append({"source": plot_ids[selection], "target": map_id, "layer": layer_key})
        return out

    def to_json(self, *, indent: int | None = 2) -> str:
        return json.dumps(self.to_dict(), indent=indent)

    def save_json(self, path: str | Path, *, indent: int | None = 2) -> None:
        Path(path).write_text(self.to_json(indent=indent) + "\n", encoding="utf-8")

    def validate(self, schema_path: str | Path | None = None) -> None:
        """Checks the spec against the UrbanSpec schema of the autk-grammar that pyautark's widget runs.

        The schema ships inside the package (``pyautark/static/urbanspec.json``), built from the same grammar as the
        widget; pass ``schema_path`` to check against another one.
        """
        try:
            import jsonschema
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "Install pyautark[validation] or jsonschema to validate Autark specs"
            ) from exc

        path = Path(schema_path) if schema_path is not None else _default_schema_path()
        if not path.exists():
            raise FileNotFoundError(f"Autark schema not found: {path}")
        schema = json.loads(path.read_text(encoding="utf-8"))
        jsonschema.Draft7Validator.check_schema(schema)
        jsonschema.validate(self.to_dict(), schema)

    def save_html(
        self,
        path: str | Path,
        *,
        height: str = "640px",
        title: str | None = None,
    ) -> None:
        """Save the spec as an HTML file.

        The file is fully self-contained: the runtime bundle is embedded inline, so it opens anywhere (file://, web
        host) without a local server. DuckDB sidecar assets resolve relative to the module URL when available, and
        data sources must use absolute URLs or inline values.
        """
        Path(path).write_text(to_embedded_html(self, height=height, title=title), encoding="utf-8")

    def widget(self, *, height: str = "640px") -> Any:
        """Render the spec as a Jupyter widget using the bundled runtime.

        Requires the ``widget`` extra (``pip install pyautark[widget]``). Works
        without a local server; DuckDB sidecar assets are used when the host
        exposes them. Data sources must use absolute URLs or inline values.
        """
        from .widget import create_widget

        return create_widget(self, height=height)

    def window(
        self,
        *,
        height: str = "640px",
        title: str | None = None,
        path: str | Path | None = None,
    ) -> Path:
        """Open the spec in a native window using the bundled runtime.

        Requires the ``desktop`` extra (``pip install pyautark[desktop]``). The
        generated page is standalone and uses the same bundled runtime as
        :meth:`save_html` and :meth:`widget`.
        """
        return open_window(self, height=height, title=title, path=path)

    def _repr_mimebundle_(self, include: Any = None, exclude: Any = None) -> Any:
        """Shows the spec as a widget in Jupyter; without the ``widget`` extra, the cell falls back to ``repr``."""
        try:
            return self.widget()._repr_mimebundle_(include=include, exclude=exclude)
        except RuntimeError:
            return None


def _link_target(target: object, layers: list[tuple[Map, str, Layer, str]]) -> tuple[str, str]:
    """The (map id, layer key) a link's target names; a target that more than one map could mean is refused.

    A target is a layer's key (its id, else its table), a :class:`Layer`, or a ``(map, layer)`` pair whose map is a
    :class:`Map` or its name and whose layer is a :class:`Layer` or its key.
    """
    if isinstance(target, tuple):
        if len(target) != 2:
            raise TypeError("A link target pair is (map, layer)")
        want_map, want_layer = target
        in_map = [
            entry for entry in layers
            if (entry[0] is want_map if isinstance(want_map, Map) else entry[1] == ref_name(want_map))
        ]
        if not in_map:
            raise ValueError(f"Link refers to map {_label(want_map)!r}, which the spec does not declare")
        candidates = in_map
        want = want_layer
        described = f"layer {_label(want_layer)!r} of map {_label(want_map)!r}"
    else:
        candidates = layers
        want = target
        described = f"layer {_label(target)!r}"

    if isinstance(want, Layer):
        # The same object first; then an equal layer, for a layer rebuilt with the same settings.
        found = [entry for entry in candidates if entry[2] is want] or [entry for entry in candidates if entry[2] == want]
    else:
        key = ref_name(want)
        found = [entry for entry in candidates if entry[3] == key]
    targets = list(dict.fromkeys((map_id, key) for _, map_id, _, key in found))
    if not targets:
        raise ValueError(f"Link refers to {described}, which no map declares")
    if len(targets) > 1:
        maps = ", ".join(repr(map_id) for map_id, _ in targets)
        raise ValueError(
            f"Link refers to {described}, which more than one map draws ({maps}); "
            "name the map with a (map, layer) target or pass the Layer object"
        )
    return targets[0]


def _label(value: object) -> str:
    if isinstance(value, Layer):
        return value.id if value.id is not None else ref_name(value.source)
    if isinstance(value, Map):
        return value.name or "unnamed map"
    try:
        return ref_name(value)
    except TypeError:
        return type(value).__name__


def _default_schema_path() -> Path:
    """The schema the widget build writes next to the bundle, from the same autk-grammar."""
    return Path(__file__).resolve().parent / "static" / "urbanspec.json"


Spec = AutarkSpec
