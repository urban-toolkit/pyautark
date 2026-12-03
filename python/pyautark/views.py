from __future__ import annotations

from dataclasses import dataclass, field as dataclass_field, replace
from typing import Any, Literal

from ._serialise import Serializable, ref_name, to_plain
from .encodings import Encoding, Field, Scale, Value, apply_scale, drop, field, hex_color, value
from .selections import Selection


@dataclass(frozen=True)
class Camera(Serializable):
    pitch: float | None = None
    bearing: float | None = None
    zoom: float | None = None


@dataclass(frozen=True)
class Layer(Serializable):
    source: object
    id: str | None = None
    encoding: Encoding | None = None
    style_values: dict[str, Any] | None = dataclass_field(default=None, metadata={"json": "style"})
    #: ``False`` loads the layer without drawing it (UrbanSpec's ``isSkip``); the map's layer list can turn it on.
    visible: bool = True

    def encode(
        self,
        *,
        color: Field | Value | str | int | float | bool | None = None,
        opacity: Field | Value | int | float | bool | None = None,
        size: Field | Value | int | float | bool | None = None,
        height: Field | Value | str | int | float | bool | None = None,
    ) -> "Layer":
        return replace(
            self,
            encoding=Encoding(
                color=_encoding_channel(color),
                opacity=_encoding_channel(opacity),
                size=_encoding_channel(size),
                height=_encoding_channel(height),
            ),
        )

    def style(self, **values: Any) -> "Layer":
        merged = dict(self.style_values or {})
        merged.update(values)
        return replace(self, style_values=merged)

    def to_dict(self) -> dict[str, Any]:
        """The layer as UrbanSpec's ``layerRefs`` entry."""
        where = f"layer {self.id or ref_name(self.source)}"
        out: dict[str, Any] = {"dataRef": ref_name(self.source)}
        if self.id is not None:
            out["title"] = self.id
        if not self.visible:
            out["isSkip"] = True
        encoding = to_plain(self.encoding) if self.encoding is not None else {}
        style = to_plain(self.style_values) if self.style_values else {}

        color = encoding.get("color")
        if color and "field" in color:
            path = color["field"]
            out["getFnv"] = path[len("properties."):] if path.startswith("properties.") else path
            out["isColorMap"] = True
            apply_scale(where, color.get("scale") or {}, out)
        elif color and "value" in color:
            hexed = hex_color(where, color["value"])
            if hexed:
                out["color"] = hexed
        elif style.get("color"):
            hexed = hex_color(where, style["color"])
            if hexed:
                out["color"] = hexed

        opacity = encoding.get("opacity")
        if opacity and "value" in opacity:
            out["opacity"] = opacity["value"]
        elif opacity:
            drop(where, "opacity by field has no UrbanSpec equivalent")
        if style.get("opacity") is not None:
            out["opacity"] = style["opacity"]

        if style.get("strokeColor"):
            hexed = hex_color(where, style["strokeColor"])
            if hexed:
                out["stroke"] = hexed
        if style.get("width") is not None:
            out["width"] = style["width"]
        for key in ("size", "height"):
            if key in encoding:
                drop(where, f"the {key} encoding has no UrbanSpec equivalent")
        if style.get("size") is not None:
            out["pointSize"] = style["size"]
        if style.get("strokeWidth") is not None:
            drop(where, "style.strokeWidth has no UrbanSpec equivalent (autk-map draws no border width)")
        return out


def _encoding_channel(value_: Field | Value | str | int | float | bool | None) -> Field | Value | None:
    if value_ is None:
        return None
    if isinstance(value_, (Field, Value)):
        return value_
    if isinstance(value_, str):
        return field(value_)
    return value(value_)


BASEMAP_PRESETS = ("esriWorldImagery", "openStreetMap", "osmLight", "osmDark")


@dataclass(frozen=True)
class Basemap(Serializable):
    """Web map tiles drawn under a map's layers, fetched as the camera moves.

    ``source`` is a preset (``"esriWorldImagery"`` for satellite and aerial imagery, ``"openStreetMap"``, and
    ``"osmLight"`` and ``"osmDark"``, the OpenStreetMap tiles muted light or dark) or a dict with ``urlTemplate`` and
    ``attribution`` (and optionally ``minZoom``, ``maxZoom``, ``tileSize``, ``subdomains``). Each provider sets its own
    terms of use, and the attribution stays visible on the map. ``title`` is the basemap's name in the map's layer
    list, where it can be hidden and shown (``Basemap`` by default); no layer of the map may have the same name.
    """

    source: str | dict[str, Any] = "esriWorldImagery"
    opacity: float | None = None
    title: str | None = None

    def __post_init__(self) -> None:
        if isinstance(self.source, str):
            if self.source not in BASEMAP_PRESETS:
                raise ValueError(f"Basemap source {self.source!r} is not a preset: {', '.join(BASEMAP_PRESETS)}")
        elif not (self.source.get("urlTemplate") and self.source.get("attribution")):
            raise ValueError("Basemap source needs a urlTemplate and an attribution")
        if self.opacity is not None and not 0 <= self.opacity <= 1:
            raise ValueError(f"Basemap opacity must be from 0 to 1, got {self.opacity!r}")
        if self.title is not None and not self.title:
            raise ValueError("Basemap title must not be empty")

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"source": to_plain(self.source)}
        if self.opacity is not None:
            out["opacity"] = self.opacity
        if self.title is not None:
            out["title"] = self.title
        return out


@dataclass(frozen=True)
class Map(Serializable):
    layers: list[Layer]
    name: str | None = None
    camera: Camera | None = None
    style: str | dict[str, Any] | None = None
    workspace: str | None = None
    #: Web map tiles under the layers: a preset name or a :class:`Basemap`. The tiles need at least one layer, which
    #: sets the map's origin.
    basemap: str | Basemap | None = None

    def __post_init__(self) -> None:
        if not self.layers:
            raise ValueError("Map requires at least one layer")
        if self.basemap is not None:
            # The grammar lists the basemap among the map's layers under its title, and refuses a title a layer has.
            title = self._basemap().title or "Basemap"
            names = {layer.id if layer.id is not None else ref_name(layer.source) for layer in self.layers}
            if title in names:
                raise ValueError(f"The basemap's title {title!r} is also a layer of this map; give it another title=")

    def _basemap(self) -> Basemap:
        if isinstance(self.basemap, Basemap):
            return self.basemap
        assert self.basemap is not None, "only called when the map has a basemap"
        return Basemap(self.basemap)

    def to_dict(self) -> dict[str, Any]:
        """The map as an UrbanSpec ``map`` entry; ``id`` is the map's name."""
        out: dict[str, Any] = {"layerRefs": [layer.to_dict() for layer in self.layers]}
        if self.name is not None:
            out["id"] = self.name
        if self.workspace is not None:
            out["workspace"] = self.workspace
        if isinstance(self.style, str):
            out["style"] = self.style
        elif self.style:
            drop(f"map {self.name or ''}".strip(), "a style object has no UrbanSpec equivalent (it takes a string)")
        if self.camera is not None:
            camera = to_plain(self.camera)
            if camera:
                out["camera"] = camera
        if self.basemap is not None:
            out["basemap"] = self._basemap().to_dict()
        return out


def _plot_id(name: str | None, selection: Selection | None) -> str | None:
    """A plot with a selection is known by the selection's name, which is also the key of the widget's ``selections``."""
    return selection.name if selection is not None else name


def _events(selection: Selection | None, default: str) -> list[str]:
    return ["brush"] if selection is not None and selection.type == "interval" else [default]


def _plot(
    source: object,
    mark: str,
    axis: list[str],
    name: str | None,
    selection: Selection | None,
    events: list[str],
    width: int | None,
    height: int | None,
) -> dict[str, Any]:
    out: dict[str, Any] = {"dataRef": ref_name(source), "mark": mark, "axis": axis}
    if width is not None:
        out["width"] = width
    if height is not None:
        out["height"] = height
    plot_id = _plot_id(name, selection)
    if plot_id is not None:
        out["id"] = plot_id
    out["events"] = events
    if selection is not None and selection.fields:
        out["selectFields"] = list(selection.fields)
    return out


@dataclass(frozen=True)
class Histogram(Serializable):
    source: object
    x: Field | str
    name: str | None = None
    bins: int | None = None
    selection: Selection | None = None
    width: int | None = None
    height: int | None = None
    workspace: str | None = None
    title: str | None = None
    #: Space around the plot in pixels: all four of ``top``, ``right``, ``bottom`` and ``left`` (the schema refuses fewer).
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "bar", [_axis(self.x), "@transform"], self.name, self.selection, ["brushX"],
            self.width, self.height,
        )
        out["transform"] = {"preset": "binning-1d", "options": {"bins": self.bins or 30}}
        return _extras(out, self.title, self.margins, self.workspace)


@dataclass(frozen=True)
class Scatterplot(Serializable):
    source: object
    x: Field | str
    y: Field | str
    name: str | None = None
    color: Field | str | None = None
    selection: Selection | None = None
    width: int | None = None
    height: int | None = None
    workspace: str | None = None
    title: str | None = None
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "scatter", [_axis(self.x), _axis(self.y)], self.name, self.selection,
            _events(self.selection, "click"), self.width, self.height,
        )
        if self.color is not None:
            out["color"] = _axis(self.color)
        return _extras(out, self.title, self.margins, self.workspace)


@dataclass(frozen=True)
class Table(Serializable):
    source: object
    columns: list[Field | str]
    name: str | None = None
    selection: Selection | None = None
    sort: dict[str, Any] | None = None
    width: int | None = None
    height: int | None = None
    workspace: str | None = None

    def __post_init__(self) -> None:
        if not self.columns:
            raise ValueError("Table requires at least one column")

    def to_dict(self) -> dict[str, Any]:
        columns = [_axis(column) for column in self.columns]
        out = _plot(
            self.source, "table", columns, self.name, self.selection, _events(self.selection, "click"),
            self.width, self.height,
        )
        sort = self.sort or {}
        out["transform"] = {
            "preset": "sort",
            "options": {"column": sort.get("column") or columns[0], "direction": sort.get("direction") or "asc"},
        }
        if self.workspace is not None:
            out["workspace"] = self.workspace
        return out


def _extras(out: dict[str, Any], title: str | None, margins: dict[str, int] | None, workspace: str | None) -> dict[str, Any]:
    if workspace is not None:
        out["workspace"] = workspace
    if title is not None:
        out["title"] = title
    if margins is not None:
        out["margins"] = dict(margins)
    return out


@dataclass(frozen=True)
class Barchart(Serializable):
    """One bar per feature: ``x`` names the bar (a category) and ``y`` is its height."""

    source: object
    x: Field | str
    y: Field | str
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "bar", [_axis(self.x), _axis(self.y)], self.name, self.selection,
            ["click"], self.width, self.height,
        )
        return _extras(out, self.title, self.margins, self.workspace)


@dataclass(frozen=True)
class ParallelCoordinates(Serializable):
    """One polyline per feature across the ``columns``, one vertical axis each; brush an axis to select."""

    source: object
    columns: list[Field | str]
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None

    def __post_init__(self) -> None:
        if len(self.columns) < 2:
            raise ValueError("ParallelCoordinates requires at least two columns")

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "parallel-coordinates", [_axis(c) for c in self.columns], self.name, self.selection,
            ["brushY"] if self.selection is None or self.selection.type != "point" else ["click"],
            self.width, self.height,
        )
        return _extras(out, self.title, self.margins, self.workspace)


@dataclass(frozen=True)
class Heatmatrix(Serializable):
    """A grid of cells over two columns, colored by how many features (or what ``reducer`` of ``value``) fall in each."""

    source: object
    x: Field | str
    y: Field | str
    bins_x: int | None = None
    bins_y: int | None = None
    reducer: Literal["count", "sum", "avg", "min", "max"] | None = None
    value: str | None = None
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "heatmatrix", [_axis(self.x), _axis(self.y)], self.name, self.selection,
            ["click"], self.width, self.height,
        )
        out["color"] = "@transform"
        options = {
            key: value
            for key, value in (("binsX", self.bins_x), ("binsY", self.bins_y), ("reducer", self.reducer), ("value", self.value))
            if value is not None
        }
        out["transform"] = {"preset": "binning-2d", **({"options": options} if options else {})}
        return _extras(out, self.title, self.margins, self.workspace)


@dataclass(frozen=True)
class EventSeries(Serializable):
    """A line chart of the events a feature holds, bucketed in time.

    ``events`` is a property that holds a list of events (for example the ``collect`` of a spatial join). ``timestamp`` and
    ``value`` name fields of each event; ``resolution`` is the size of a time bucket.
    """

    source: object
    events: str
    timestamp: str | None = None
    value: str | None = None
    resolution: Literal["hour", "day", "weekday", "monthday", "month", "year"] | None = None
    reducer: Literal["count", "sum", "avg", "min", "max"] | None = None
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "linechart", [self.events, "@transform"], self.name, self.selection,
            ["brushX"] if self.selection is None or self.selection.type != "point" else ["click"],
            self.width, self.height,
        )
        options = {
            key: value
            for key, value in (("timestamp", self.timestamp), ("value", self.value),
                               ("resolution", self.resolution), ("reducer", self.reducer))
            if value is not None
        }
        out["transform"] = {"preset": "binning-events", **({"options": options} if options else {})}
        return _extras(out, self.title, self.margins, self.workspace)


@dataclass(frozen=True)
class Timeseries(Serializable):
    """A line chart of the series a feature holds, reduced across features at each timestamp.

    ``series`` is a property that holds a list of points; ``timestamp`` and ``value`` name fields of each point.
    """

    source: object
    series: str
    timestamp: str | None = None
    value: str | None = None
    reducer: Literal["count", "sum", "avg", "min", "max"] | None = None
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "linechart", [self.series, "@transform"], self.name, self.selection,
            ["brushX"] if self.selection is None or self.selection.type != "point" else ["click"],
            self.width, self.height,
        )
        options = {
            key: value
            for key, value in (("timestamp", self.timestamp), ("value", self.value), ("reducer", self.reducer))
            if value is not None
        }
        out["transform"] = {"preset": "reduce-series", **({"options": options} if options else {})}
        return _extras(out, self.title, self.margins, self.workspace)


def _axis(axis: Field | str) -> str:
    return axis.field if isinstance(axis, Field) else axis


@dataclass(frozen=True)
class Layout(Serializable):
    type: Literal["vertical", "horizontal", "grid"] = "vertical"
    columns: int | None = None
    gap: int | None = None
