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


@dataclass(frozen=True)
class Map(Serializable):
    layers: list[Layer]
    name: str | None = None
    camera: Camera | None = None
    style: str | dict[str, Any] | None = None

    def __post_init__(self) -> None:
        if not self.layers:
            raise ValueError("Map requires at least one layer")

    def to_dict(self) -> dict[str, Any]:
        """The map as an UrbanSpec ``map`` entry; ``id`` is the map's name."""
        out: dict[str, Any] = {"layerRefs": [layer.to_dict() for layer in self.layers]}
        if self.name is not None:
            out["id"] = self.name
        if isinstance(self.style, str):
            out["style"] = self.style
        elif self.style:
            drop(f"map {self.name or ''}".strip(), "a style object has no UrbanSpec equivalent (it takes a string)")
        if self.camera is not None:
            camera = to_plain(self.camera)
            if camera:
                out["camera"] = camera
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

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "bar", [_axis(self.x), "@transform"], self.name, self.selection, ["brushX"],
            self.width, self.height,
        )
        out["transform"] = {"preset": "binning-1d", "options": {"bins": self.bins or 30}}
        return out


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

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "scatter", [_axis(self.x), _axis(self.y)], self.name, self.selection,
            _events(self.selection, "click"), self.width, self.height,
        )
        if self.color is not None:
            out["color"] = _axis(self.color)
        return out


@dataclass(frozen=True)
class Table(Serializable):
    source: object
    columns: list[Field | str]
    name: str | None = None
    selection: Selection | None = None
    sort: dict[str, Any] | None = None
    width: int | None = None
    height: int | None = None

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
        return out


def _axis(axis: Field | str) -> str:
    return axis.field if isinstance(axis, Field) else axis


@dataclass(frozen=True)
class Layout(Serializable):
    type: Literal["vertical", "horizontal", "grid"] = "vertical"
    columns: int | None = None
    gap: int | None = None
