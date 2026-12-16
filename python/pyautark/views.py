from __future__ import annotations

import math
import datetime as _dt
from dataclasses import dataclass, field as dataclass_field, replace
from typing import Any, Literal

from ._plot_fields import number, plot_annotations, plot_filters, plot_scales, plot_top_k
from ._serialise import Serializable, ref_name, to_plain
from .encodings import (
    Encoding,
    Field,
    Scale,
    Value,
    apply_plot_scale,
    apply_scale,
    drop,
    field,
    hex_color,
    require_hex,
    value,
)
from .selections import Selection


LayerType = Literal["surface", "parks", "water", "roads", "buildings", "points", "polygons", "polylines", "raster"]


@dataclass(frozen=True)
class CameraStep(Serializable):
    """One step of a camera tour: ``type`` changes by ``amount`` over ``seconds``.

    ``amount`` is in the unit of ``type``: zoom levels, or degrees for ``pitch``, ``bearing`` and ``roll``. ``pan``, with a
    ``pitch`` step only, moves the point the view turns around by that many workspace units, toward the top of the view.
    """

    type: Literal["zoom", "pitch", "bearing", "roll"]
    amount: float
    seconds: float
    pan: float | None = None

    def __post_init__(self) -> None:
        if self.type not in ("zoom", "pitch", "bearing", "roll"):
            raise ValueError(f"CameraStep type must be zoom, pitch, bearing or roll, got {self.type!r}")
        if self.seconds <= 0:
            raise ValueError(f"CameraStep seconds must be greater than 0, got {self.seconds!r}")
        if self.pan is not None and self.type != "pitch":
            raise ValueError("CameraStep pan goes with a pitch step only")


@dataclass(frozen=True)
class CameraRoute(Serializable):
    """Drive along WGS84 (longitude, latitude) points, turn and rise to an overview on a flat map.

    The overview fits ``bbox`` (west, south, east, north) or the map bounds. Heights and distances use
    workspace units. By default the three phases last 42, 8 and 20 seconds, with eye height 12 and look-ahead 45.
    """

    path: list[tuple[float, float]]
    bbox: tuple[float, float, float, float] | None = None
    drive_seconds: float | None = dataclass_field(default=None, metadata={"json": "driveSeconds"})
    turn_seconds: float | None = dataclass_field(default=None, metadata={"json": "turnSeconds"})
    rise_seconds: float | None = dataclass_field(default=None, metadata={"json": "riseSeconds"})
    eye_height: float | None = dataclass_field(default=None, metadata={"json": "eyeHeight"})
    look_ahead: float | None = dataclass_field(default=None, metadata={"json": "lookAhead"})

    def __post_init__(self) -> None:
        def number(value: object) -> bool:
            return isinstance(value, (float, int)) and not isinstance(value, bool) and math.isfinite(value)

        for point in self.path:
            if (not isinstance(point, (tuple, list)) or len(point) != 2 or not all(map(number, point))
                    or abs(point[0]) > 180 or abs(point[1]) > 90):
                raise ValueError("CameraRoute path points must be (longitude, latitude) in degrees")
        if len({tuple(point) for point in self.path}) < 2:
            raise ValueError("CameraRoute needs at least two distinct points")
        b = self.bbox
        if b is not None and (len(b) != 4 or not all(map(number, b))
                              or not (-180 <= b[0] < b[2] <= 180 and -90 <= b[1] < b[3] <= 90)):
            raise ValueError("CameraRoute bbox must be (west, south, east, north) in degrees")
        for name in ("drive_seconds", "turn_seconds", "rise_seconds", "eye_height", "look_ahead"):
            value = getattr(self, name)
            if value is not None and (not number(value) or value <= 0):
                raise ValueError(f"CameraRoute {name} must be positive and finite")


@dataclass(frozen=True)
class Camera(Serializable):
    """The map's first view. ``center`` is ``(longitude, latitude)`` in degrees; ``motion`` is a tour of
    :class:`CameraStep` the view takes, one after another, once the map is drawn. ``zoom`` is a web map
    level from 0 to 30 using 256 CSS pixel tiles. Set ``fit_bounds=True`` to frame the first layer on a flat map."""

    pitch: float | None = None
    bearing: float | None = None
    zoom: float | None = None
    center: tuple[float, float] | None = None
    motion: list[CameraStep] | None = None
    route: CameraRoute | None = None
    fit_bounds: bool | None = dataclass_field(default=None, metadata={"json": "fitBounds"})

    def __post_init__(self) -> None:
        if self.fit_bounds and any(v is not None for v in (self.center, self.zoom, self.route)):
            raise ValueError("Camera fit_bounds excludes center, zoom and route")
        if self.route is not None and any(v is not None for v in (self.pitch, self.bearing, self.zoom, self.center, self.motion)):
            raise ValueError("Camera route defines the entire view and cannot be combined with other camera fields")
        if self.pitch is not None and not 0 <= self.pitch < 90:
            raise ValueError(f"Camera pitch must be from 0 to less than 90 degrees, got {self.pitch!r}")
        if self.bearing is not None and not 0 <= self.bearing <= 360:
            raise ValueError(f"Camera bearing must be from 0 to 360 degrees, got {self.bearing!r}")
        if self.zoom is not None and (isinstance(self.zoom, bool) or not isinstance(self.zoom, (int, float))
                                      or not 0 <= self.zoom <= 30):
            raise ValueError(f"Camera zoom must be between 0 and 30, got {self.zoom!r}")
        if self.center is not None:
            if len(self.center) != 2:
                raise ValueError("Camera center is (longitude, latitude)")
            lng, lat = self.center
            if not (-180 <= lng <= 180 and -90 <= lat <= 90):
                raise ValueError(f"Camera center {tuple(self.center)!r} is not (longitude, latitude) in degrees")


@dataclass(frozen=True)
class TransferFunction(Serializable):
    """How opaque a raster layer's cells are by value (autk-map's transfer function).

    ``mode``: ``"far-zero"`` (cells farther from ``zero_center`` are more opaque, autk-map's default), ``"near-zero"``
    or ``"linear"``. ``TransferFunction(opacity_min=1, opacity_max=1)`` draws every cell with a value fully opaque.
    """

    mode: Literal["near-zero", "far-zero", "linear"] | None = None
    opacity_min: float | None = dataclass_field(default=None, metadata={"json": "opacityMin"})
    opacity_max: float | None = dataclass_field(default=None, metadata={"json": "opacityMax"})
    gamma: float | None = None
    zero_center: float | None = dataclass_field(default=None, metadata={"json": "zeroCenter"})

    def __post_init__(self) -> None:
        for name in ("opacity_min", "opacity_max"):
            opacity = getattr(self, name)
            if opacity is not None and not 0 <= opacity <= 1:
                raise ValueError(f"TransferFunction {name} must be from 0 to 1, got {opacity!r}")
        if self.gamma is not None and self.gamma <= 0:
            raise ValueError(f"TransferFunction gamma must be greater than 0, got {self.gamma!r}")


@dataclass(frozen=True)
class Terrain(Serializable):
    """A 3D ground for a map: the heights of a raster's band, such as a :class:`~pyautark.GeoTIFF` elevation model.

    ``band`` names the band of heights (``"band_1"``, ...); the first band by default.
    """

    source: object
    band: str | None = None

    def to_dict(self) -> dict[str, Any]:
        out: dict[str, Any] = {"dataRef": ref_name(self.source)}
        if self.band is not None:
            if not self.band:
                raise ValueError("Terrain band must not be empty")
            out["band"] = self.band
        return out


@dataclass(frozen=True)
class TerrainTiles(Serializable):
    """Stream AWS Terrarium elevation tiles as the camera moves."""

    source: Literal["awsTerrarium"] = "awsTerrarium"

    def to_dict(self) -> dict[str, Any]:
        if self.source != "awsTerrarium":
            raise ValueError("TerrainTiles requires the awsTerrarium preset")
        return {"tileSource": self.source}


#: The keys of a map style of the spec's own: one ``#rrggbb`` color each.
MAP_STYLE_KEYS = ("background", "surface", "parks", "water", "roads", "buildings", "points", "polylines", "polygons")


@dataclass(frozen=True)
class Layer(Serializable):
    source: object
    id: str | None = None
    encoding: Encoding | None = None
    style_values: dict[str, Any] | None = dataclass_field(default=None, metadata={"json": "style"})
    #: ``False`` loads the layer without drawing it (UrbanSpec's ``isSkip``); the map's layer list can turn it on.
    visible: bool = True
    #: How the map draws the table, in place of its own type: polygons as ``"buildings"``, lines as ``"roads"``, ...
    layer_type: LayerType | None = None
    #: Let the user pick features of this layer. One layer of a map picks.
    pick: bool | None = None
    #: Features drawn as picked from the start, by their positions among the features the layer draws. Turns on ``pick``.
    picked: list[int] | None = None
    #: Features the layer hides, by their positions among the features it draws.
    skipped: list[int] | None = None
    #: Show this layer's color scale in the map's legend; one layer of a map at most.
    legend: bool | None = None
    #: Draw an OpenStreetMap table as one feature per OSM element, with the element's tags as its properties.
    osm_elements: bool | None = None
    #: Draw the buildings that have no height, each with a random height of 3 to 7 floors, rather than leave them out.
    buildings_zero_height: bool | None = None
    #: Property that holds the width of each line of a roads layer, in the map's units (about meters).
    width_by: str | None = None
    #: Explicit radius units for style(size=...). The default is meters on the ground.
    point_size_units: Literal["meters", "planar"] | None = dataclass_field(default=None, kw_only=True)
    #: Multiply each default road width by this positive factor.
    width_scale: float | None = dataclass_field(default=None, kw_only=True)
    #: How opaque a raster layer's cells are by value.
    transfer_function: TransferFunction | None = None
    #: Raster band names in red, green and blue order. A palette decodes the original pixel colors.
    rgb_bands: tuple[str, str, str] | None = None
    rgb_palette: dict[str, str] | None = None
    #: The heading and spread of the wedges of a points layer, as :meth:`wedges` sets them.
    wedge: dict[str, Any] | None = None
    #: Conditions on the columns of the layer's table, as :meth:`where` adds them.
    filters: tuple[dict[str, Any], ...] = ()
    #: The picture shown for a picked feature, as :meth:`image` sets it.
    picture: dict[str, Any] | None = None
    #: How the layer draws cells of counts below a zoom, as :meth:`aggregate` sets it.
    cells: dict[str, Any] | None = None

    def __post_init__(self) -> None:
        where = f"layer {self.id or ref_name(self.source)}"
        for name in ("picked", "skipped"):
            rows = getattr(self, name)
            if rows is not None and not all(isinstance(row, int) and not isinstance(row, bool) and row >= 0 for row in rows):
                raise ValueError(f"{where}: {name} are positions, whole numbers from 0")
        if self.picked and self.pick is False:
            raise ValueError(f"{where}: picked features need a layer that picks; drop pick=False")
        if self.width_by is not None and not self.width_by:
            raise ValueError(f"{where}: width_by must name a property")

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

    def wedges(self, heading: Field | str, spread: Field | str | int | float | None = None) -> "Layer":
        """Draw each point as a wedge: its disc cut to the sector centred on its heading, as wide as its spread.

        Such as the direction and field of view of the camera that took a photo. Picking hits the wedge alone, and the
        wedge is as large as the layer's ``size``. Points layers only.

        @param heading: Column of each point's heading, in degrees clockwise from north.
        @param spread: The full angle of the wedges in degrees: a number for every point, or a column for each its
            own, such as a camera's horizontal field of view; 60 degrees when omitted.
        @returns The layer with its wedges.
        @example
        ak.Layer(frames).wedges("heading_deg", spread=90).style(size=6)
        """
        wedge: dict[str, Any] = {"headingBy": _axis(heading)}
        if isinstance(spread, bool):
            raise TypeError("spread must be an angle in degrees or a column, not a bool")
        if isinstance(spread, (int, float)):
            if not 0 < spread <= 360:
                raise ValueError(f"spread must be an angle above 0 and up to 360 degrees, not {spread}")
            wedge["spread"] = spread
        elif spread is not None:
            wedge["spreadBy"] = _axis(spread)
        return replace(self, wedge=wedge)

    def where(
        self,
        column: Field | str,
        *,
        min: Any = None,
        max: Any = None,
        one_of: Any = None,
    ) -> "Layer":
        """Draw only the rows whose ``column`` is at least ``min``, at most ``max`` and one of ``one_of``.

        Each call adds a condition, all of which a row must pass; a row without a value fails. Numbers compare as
        numbers; a time column takes a ``datetime``, a ``date`` or ISO 8601 text. The browser evaluates the conditions
        in its database, and the widget's ``filters`` trait can change them without reloading the layer.

        @example
        ak.Layer(frames).where("captured_at", min="2016-06-28T14:00:00Z").where("camera_slot", one_of=[3])
        """
        return replace(self, filters=(*self.filters, filter(column, min=min, max=max, one_of=one_of)))

    def image(self, url: str, caption: str | None = None) -> "Layer":
        """Show a picture beside the map for each feature picked on the layer (a double click), such as a frame's photo.

        ``url`` and ``caption`` are templates over the columns of the layer's table: ``{name}`` stands for the row's
        value in the column ``name``. A template that is one placeholder, such as ``"{image_url}"``, takes the value as
        it is; any other escapes each value as part of a path and keeps its slashes, as in ``"images/{path}"``. A
        relative address is read against the page that shows the map. A row with no value in a column ``url`` reads
        shows no picture. The layer picks (``pick=True``), and it must be the only layer of its map that does.

        @param url: The picture's address, with at least one column in braces.
        @param caption: Text shown under the picture, such as its date and attribution.
        @returns The layer with its picture.
        @example
        ak.Layer(frames).image("images/{path}", caption="{frame_id} · {captured_at}")
        """
        if not isinstance(url, str) or "{" not in url or "}" not in url:
            raise ValueError(f"url must name a column in braces, such as 'images/{{path}}', not {url!r}")
        if caption is not None and not isinstance(caption, str):
            raise TypeError(f"caption must be text, not {type(caption).__name__}")
        if self.pick is False:
            raise ValueError("a layer with an image picks; drop pick=False")
        picture: dict[str, Any] = {"url": url}
        if caption is not None:
            picture["caption"] = caption
        return replace(self, picture=picture, pick=True)

    def aggregate(
        self,
        below_zoom: int | float | None = None,
        *,
        pixels: int | float | None = None,
        colors: str | None = None,
        opacity: int | float | None = None,
    ) -> "Layer":
        """Below a zoom, draw the counts of the layer's points per square cell in place of the points.

        A city of overlapping points then reads as where they are dense; zoomed in, the points show again. The browser
        counts them in its database, with the layer's conditions (:meth:`where`, the widget's ``filters``), and the
        cells follow the zoom. Points layers only.

        @param below_zoom: The web map zoom below which the cells show; 16 when omitted, about a city block a cell.
        @param pixels: The side of a cell on screen, in pixels, from 4 to 512; 24 when omitted.
        @param colors: A continuous color scheme, such as ``"interpolateViridis"``; ``"interpolateYlOrRd"`` when omitted.
        @param opacity: The cells' opacity, above 0 and up to 1; 0.8 when omitted.
        @returns The layer with its cells.
        @example
        ak.Layer(frames).wedges("heading_deg").aggregate(below_zoom=15)
        """
        cells: dict[str, Any] = {}
        for name, value, low, high, low_open in (
            ("below_zoom", below_zoom, 0, 24, True),
            ("pixels", pixels, 4, 512, False),
            ("opacity", opacity, 0, 1, True),
        ):
            if value is None:
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                raise TypeError(f"{name} must be a number, not {type(value).__name__}")
            if (value <= low if low_open else value < low) or value > high:
                raise ValueError(f"{name} must be {'above' if low_open else 'at least'} {low} and up to {high}, not {value}")
        if below_zoom is not None:
            cells["belowZoom"] = below_zoom
        if pixels is not None:
            cells["pixels"] = pixels
        if colors is not None:
            if not isinstance(colors, str) or not colors.startswith("interpolate"):
                raise ValueError(f"colors must be a continuous scheme, an 'interpolate...' name, not {colors!r}")
            cells["colorMapInterpolator"] = colors
        if opacity is not None:
            cells["opacity"] = opacity
        return replace(self, cells=cells)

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
        if self.layer_type is not None:
            out["layerType"] = self.layer_type
        if self.pick or self.picked:
            out["isPick"] = True
        elif self.pick is False:
            out["isPick"] = False
        if self.picked:
            out["pickedComps"] = list(self.picked)
        if self.skipped:
            out["skippedComps"] = list(self.skipped)
        for attr, key in (("legend", "legend"), ("osm_elements", "osmElements"), ("buildings_zero_height", "buildingsZeroHeight")):
            flag = getattr(self, attr)
            if flag is not None:
                out[key] = flag
        if self.transfer_function is not None:
            transfer = to_plain(self.transfer_function)
            if transfer:
                out["transferFunction"] = transfer
        encoding = to_plain(self.encoding) if self.encoding is not None else {}
        style = to_plain(self.style_values) if self.style_values else {}

        color = encoding.get("color")
        if self.rgb_palette is not None and self.rgb_bands is None:
            raise ValueError(f"{where}: rgb_palette requires rgb_bands")
        if self.rgb_bands is not None:
            bands = self.rgb_bands
            if (not isinstance(bands, (list, tuple)) or len(bands) != 3 or
                    not all(isinstance(b, str) and b.strip() for b in bands) or len(set(bands)) != 3):
                raise ValueError(f"{where}: rgb_bands requires three distinct band names")
            if self.layer_type not in (None, "raster") or color or style.get("color") or self.transfer_function:
                raise ValueError(f"{where}: rgb_bands requires a raster without scalar color or transfer function")
            out["rgbBands"] = list(bands)
            if self.rgb_palette is not None:
                palette = self.rgb_palette
                if not isinstance(palette, dict) or not palette or not all(isinstance(k, str) and k.strip() for k in palette):
                    raise ValueError(f"{where}: rgb_palette needs a nonempty class name for every color")
                colors = [require_hex(where, v) for v in palette.values()]
                if len({v.lower() for v in colors}) != len(colors):
                    raise ValueError(f"{where}: rgb_palette colors must be unique")
                out["colorMapDomain"] = list(palette)
                out["colorMapCategoryColors"] = colors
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

        stroke = style.get("stroke", style.get("strokeColor"))
        if stroke is False:
            out["stroke"] = False
        elif stroke:
            hexed = hex_color(where, stroke)
            if hexed:
                out["stroke"] = hexed
        if self.width_scale is not None:
            if not number(self.width_scale) or self.width_scale <= 0:
                raise ValueError(f"{where}: width_scale must be positive")
            if style.get("width") is not None or self.width_by is not None:
                raise ValueError(f"{where}: width_scale excludes width and width_by")
            out["widthScale"] = self.width_scale
        if style.get("width") is not None:
            if self.width_by is not None:
                raise ValueError(f"{where}: give style(width=...) or width_by, not both")
            out["width"] = style["width"]
        if self.width_by is not None:
            out["widthBy"] = self.width_by[len("properties."):] if self.width_by.startswith("properties.") else self.width_by
        for key in ("size", "height"):
            if key in encoding:
                drop(where, f"the {key} encoding has no UrbanSpec equivalent")
        if style.get("size") is not None:
            out["pointSize"] = style["size"]
        if self.point_size_units is not None:
            if self.point_size_units not in ("meters", "planar") or style.get("size") is None:
                raise ValueError(f"{where}: point_size_units requires style(size=...) and must be meters or planar")
            out["pointSizeUnits"] = self.point_size_units
        if style.get("strokeWidth") is not None:
            drop(where, "style.strokeWidth has no UrbanSpec equivalent (autk-map draws no border width)")
        if self.wedge:
            out.update(self.wedge)
        if self.filters:
            out["filter"] = [dict(f) for f in self.filters]
        if self.cells is not None:
            out["aggregate"] = dict(self.cells)
        if self.picture:
            out["isPick"] = True
            out["image"] = dict(self.picture)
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
class MapParam(Serializable):
    """A live control labelled by name. Layer targets use the layer id or, by default, the table name."""

    name: str
    target: Literal["style", "opacity", "showBorders"]
    value: str | float | bool
    layer: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("MapParam needs a nonempty name")
        if self.target == "style":
            if self.layer is not None or self.value not in ("google", "apple", "osm", "light", "dark"):
                raise ValueError("MapParam style needs a preset and no layer")
            return
        if not isinstance(self.layer, str) or not self.layer:
            raise ValueError("MapParam needs a layer id")
        if self.target == "opacity":
            if isinstance(self.value, bool) or not isinstance(self.value, (int, float)) or not 0 <= self.value <= 1:
                raise ValueError("MapParam opacity must be a number from 0 to 1")
        elif self.target != "showBorders" or not isinstance(self.value, bool):
            raise ValueError("MapParam expects style, opacity or a boolean showBorders")


def _lonlat(p: tuple[float, float]) -> None:
    if (len(p) != 2 or not all(number(v) for v in p)
            or abs(p[0]) > 180 or abs(p[1]) > 90):
        raise ValueError("Expected a longitude and latitude in degrees")


@dataclass(frozen=True)
class NamedRegion(Serializable):
    """An editable closed ring of longitude and latitude pairs."""

    name: str
    ring: list[tuple[float, float]]
    color: str = "#126a82"

    def __post_init__(self) -> None:
        require_hex("NamedRegion color", self.color)
        if len(self.ring) < 4 or self.ring[0] != self.ring[-1]:
            raise ValueError("NamedRegion needs a closed ring of at least four coordinates")
        for point in self.ring:
            _lonlat(point)


@dataclass(frozen=True)
class NamedFlow(Serializable):
    """A directed flow between named regions. Coordinates a and b anchor the arrow."""

    name: str
    origin: str = dataclass_field(metadata={"json": "from"})
    destination: str = dataclass_field(metadata={"json": "to"})
    a: tuple[float, float]
    b: tuple[float, float]
    color: str = "#6d28d9"

    def __post_init__(self) -> None:
        require_hex("NamedFlow color", self.color)
        _lonlat(self.a)
        _lonlat(self.b)


@dataclass(frozen=True)
class TripSummary(Serializable):
    """Column names for hourly brushing, five-minute duration bins and mean fare."""

    hour: str
    duration_seconds: str
    fare_usd: str

    def __post_init__(self) -> None:
        if not all(isinstance(key, str) and key.strip() for key in (self.hour, self.duration_seconds, self.fare_usd)):
            raise ValueError("TripSummary requires nonempty column names")

    def to_dict(self) -> dict[str, str]:
        return {"hour": self.hour, "durationSeconds": self.duration_seconds, "fareUsd": self.fare_usd}


@dataclass(frozen=True)
class FlowData(Serializable):
    """Longitude and latitude column pairs for a map's origin and destination points."""

    source: object
    origin: tuple[str, str]
    destination: tuple[str, str]
    limit: int = 2500
    trip_summary: TripSummary | None = None

    def to_dict(self) -> dict[str, Any]:
        for pair in (self.origin, self.destination):
            if (not isinstance(pair, (tuple, list)) or len(pair) != 2
                    or not all(isinstance(key, str) and key.strip() for key in pair)):
                raise ValueError("FlowData needs two column names per endpoint")
        if type(self.limit) is not int or self.limit < 1:
            raise ValueError("FlowData limit must be a positive integer")
        out: dict[str, Any] = {"dataRef": ref_name(self.source), "origin": list(self.origin),
                               "destination": list(self.destination), "limit": self.limit}
        if self.trip_summary is not None:
            out["tripSummary"] = self.trip_summary.to_dict()
        return out


@dataclass(frozen=True)
class BuildingAnalysis(Serializable):
    """Summarize picked building heights or compute visibility or window view scores. Names are layer IDs."""

    mode: Literal["summary", "visibility", "view_score"]
    buildings: str
    parks: str | None = None
    water: str | None = None

    def __post_init__(self) -> None:
        if self.mode not in ("summary", "visibility", "view_score"):
            raise ValueError("BuildingAnalysis expects summary, visibility or view_score")
        if self.mode != "view_score" and (self.parks is not None or self.water is not None):
            raise ValueError(f"{self.mode} uses only buildings")
        ids = [self.buildings] if self.mode != "view_score" else [self.buildings, self.parks, self.water]
        if any(not key for key in ids) or len(set(ids)) != len(ids):
            raise ValueError("BuildingAnalysis needs distinct layer IDs, including parks and water for view_score")

    def to_dict(self) -> dict[str, Any]:
        if self.mode != "view_score":
            return {"type": self.mode, "buildings": self.buildings}
        return {"type": "viewScore", "buildings": self.buildings, "parks": self.parks, "water": self.water}


@dataclass(frozen=True)
class Map(Serializable):
    layers: list[Layer] = dataclass_field(default_factory=list)
    name: str | None = None
    camera: Camera | None = None
    style: str | dict[str, Any] | None = None
    workspace: str | None = None
    #: Web map tiles under the layers: a preset name or a :class:`Basemap`. Without layers or raster terrain,
    #: supply a camera center and zoom.
    basemap: str | Basemap | None = None
    #: ``False`` hides autk-map's floating controls: the menu of its layers and the legend.
    #: The menu and legend default to visible. Set selection=True in the dictionary to edit regions.
    show_ui: bool | dict[str, bool] | None = None
    #: Color of the picked and highlighted features, ``#rrggbb``.
    highlight_color: str | None = None
    #: Color of the features of a layer colored by value whose value cannot be colored, ``#rrggbb``.
    invalid_value_color: str | None = None
    #: A 3D ground from an elevation raster or streaming tiles.
    terrain: Terrain | TerrainTiles | None = None
    params: list[MapParam] | None = None
    regions: list[NamedRegion] | None = None
    flows: list[NamedFlow] | None = None
    flow_data: FlowData | None = None
    building_analysis: BuildingAnalysis | None = None

    def __post_init__(self) -> None:
        if self.camera and self.camera.fit_bounds and self.terrain:
            raise ValueError("Camera fit_bounds requires a flat map")
        if not self.layers and not isinstance(self.terrain, Terrain):
            if self.basemap is None and self.terrain is None:
                raise ValueError("Map requires at least one layer, a basemap or terrain")
            if self.camera is None or self.camera.center is None or self.camera.zoom is None:
                raise ValueError("A map with only tiles requires a camera center and zoom")
        where = f"map {self.name or ''}".strip()
        if self.building_analysis:
            analysis = self.building_analysis
            by_id = {layer.id or ref_name(layer.source): layer for layer in self.layers}
            for key in (analysis.buildings, analysis.parks, analysis.water):
                if key is not None and key not in by_id:
                    raise ValueError(f"{where}: building_analysis names unknown layer {key!r}")
            buildings = by_id[analysis.buildings]
            if not buildings.pick and not buildings.picked:
                raise ValueError(f"{where}: building_analysis requires pick=True on the buildings layer")
        region_names = [region.name for region in self.regions or []]
        selection_names = region_names + [flow.name for flow in self.flows or []]
        if len(selection_names) != len(set(selection_names)) or any(not name.strip() for name in selection_names):
            raise ValueError(f"{where}: regions and flows need unique nonempty names")
        regions = set(region_names)
        for flow in self.flows or []:
            if flow.origin not in regions or flow.destination not in regions:
                raise ValueError(f"{where}: flow {flow.name!r} names an unknown region")
        if self.params:
            ids = {layer.id or ref_name(layer.source) for layer in self.layers}
            if len({p.name for p in self.params}) != len(self.params):
                raise ValueError(f"{where}: duplicate parameter name")
            if len({(p.target, p.layer) for p in self.params}) != len(self.params):
                raise ValueError(f"{where}: duplicate parameter target")
            for p in self.params:
                if p.layer is not None and p.layer not in ids:
                    raise ValueError(f"{where}: parameter {p.name!r} names unknown layer {p.layer!r}")
        if self.show_ui is not None and not isinstance(self.show_ui, bool):
            if not isinstance(self.show_ui, dict) or any(
                key not in ("menu", "legend", "selection") or not isinstance(flag, bool)
                for key, flag in self.show_ui.items()
            ):
                raise ValueError(f"{where}: show_ui expects a boolean or boolean menu, legend and selection options")
        if isinstance(self.style, dict):
            missing = [key for key in MAP_STYLE_KEYS if key not in self.style]
            extra = [key for key in self.style if key not in MAP_STYLE_KEYS]
            if missing or extra:
                raise ValueError(
                    f"{where}: a style of your own gives one color for each of {', '.join(MAP_STYLE_KEYS)}"
                    + (f"; missing {', '.join(missing)}" if missing else "")
                    + (f"; unknown {', '.join(extra)}" if extra else "")
                )
            for key in MAP_STYLE_KEYS:
                require_hex(f"{where} style.{key}", self.style[key])
        for attr in ("highlight_color", "invalid_value_color"):
            color = getattr(self, attr)
            if color is not None:
                require_hex(f"{where} {attr}", color)
        legend_hidden = self.show_ui is False or (
            isinstance(self.show_ui, dict) and self.show_ui.get("legend") is False
        )
        if legend_hidden and any(layer.legend for layer in self.layers):
            raise ValueError(f"{where}: show_ui hides the legend requested by a layer with legend=True")
        if sum(1 for layer in self.layers if layer.legend) > 1:
            raise ValueError(f"{where}: one layer of a map at most shows its legend")
        if sum(1 for layer in self.layers if layer.pick or layer.picked) > 1:
            raise ValueError(f"{where}: one layer of a map picks; set pick or picked on one layer only")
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
            out["style"] = {key: self.style[key] for key in MAP_STYLE_KEYS}
        if self.camera is not None:
            camera = to_plain(self.camera)
            if camera:
                out["camera"] = camera
        if self.params:
            out["params"] = to_plain(self.params)
        if self.show_ui is not None:
            out["showUi"] = self.show_ui
        if self.regions:
            out["regions"] = to_plain(self.regions)
        if self.flows:
            out["flows"] = to_plain(self.flows)
        if self.building_analysis:
            out["buildingAnalysis"] = self.building_analysis.to_dict()
        if self.flow_data:
            out["flowData"] = self.flow_data.to_dict()
        if self.highlight_color is not None:
            out["highlightColor"] = self.highlight_color
        if self.invalid_value_color is not None:
            out["invalidValueColor"] = self.invalid_value_color
        if self.terrain is not None:
            out["terrain"] = self.terrain.to_dict()
        if self.basemap is not None:
            out["basemap"] = self._basemap().to_dict()
        return out


@dataclass(frozen=True, kw_only=True)
class PlotOptions(Serializable):
    """Options every plot takes, by keyword, after its own.

    ``axis_labels`` titles the axes in the order of the plot's columns (a table's column headers); ``tick_formats``
    gives d3-format specifiers of the x and y tick labels, such as ``(",d", ".0%")``; ``selected`` lists the rows
    selected when the plot is drawn, by position; ``mark_color`` and ``highlight_color`` color the plain and the
    selected marks, one of each for the whole page; ``osm_elements`` plots an OpenStreetMap table as one row per OSM
    element. Set ``hover=True`` for temporary highlighting on the plot and its linked map layer.
    """

    group_by: str | None = None
    scales: dict[str, Any] | None = None
    filter: dict[str, Any] | list[dict[str, Any]] | tuple[dict[str, Any], ...] | None = None
    top_k: int | dict[str, Any] | None = None
    annotations: list[dict[str, Any]] | None = None
    hover: bool = False
    axis_labels: list[str] | None = None
    tick_formats: list[str] | tuple[str, ...] | None = None
    selected: list[int] | None = None
    mark_color: str | None = None
    highlight_color: str | None = None
    osm_elements: bool | None = None

    def _options(self, out: dict[str, Any]) -> dict[str, Any]:
        where = f"plot {out.get('id') or out['dataRef']}"
        if self.group_by is not None and out["mark"] != "density":
            if not isinstance(self.group_by, str) or not self.group_by.strip() or "color" in out or self.top_k is not None:
                raise ValueError(f"{where}: group_by needs a field and cannot be combined with color or top_k")
            if not ((out["mark"] in ("scatter", "bubble", "bar") and "transform" not in out)
                    or out.get("transform", {}).get("preset") == "reduce-series"):
                raise ValueError(f"{where}: group_by requires Scatterplot, Bubble, Density, Barchart or Timeseries")
            out["series"] = self.group_by
        if self.scales is not None:
            out["scales"] = plot_scales(self.scales, out["mark"])
        if self.filter is not None:
            out["filter"] = plot_filters(self.filter)
        if self.top_k is not None:
            if out["mark"] not in ("bar", "pie", "donut"):
                raise ValueError(f"{where}: top_k requires a bar chart, histogram, pie or donut")
            out["topK"] = plot_top_k(self.top_k)
        if self.annotations is not None:
            out["annotations"] = plot_annotations(self.annotations)
        if self.hover:
            out["events"].append("hover")
        if self.axis_labels is not None:
            labels = list(self.axis_labels)
            if len(set(labels)) != len(labels):
                raise ValueError(f"{where}: axis_labels must differ from each other")
            if len(labels) > len(out["axis"]):
                raise ValueError(f"{where}: {len(labels)} axis_labels for {len(out['axis'])} axes")
            out["axisLabels"] = labels
        if self.tick_formats is not None:
            formats = list(self.tick_formats)
            if not 1 <= len(formats) <= 2:
                raise ValueError(f"{where}: tick_formats is (x,) or (x, y)")
            out["tickFormats"] = formats
        if self.selected is not None:
            if not all(isinstance(row, int) and not isinstance(row, bool) and row >= 0 for row in self.selected):
                raise ValueError(f"{where}: selected rows are positions, whole numbers from 0")
            out["selection"] = list(self.selected)
        if self.mark_color is not None:
            out["markColor"] = require_hex(f"{where} mark_color", self.mark_color)
        if self.highlight_color is not None:
            out["highlightColor"] = require_hex(f"{where} highlight_color", self.highlight_color)
        if self.osm_elements is not None:
            out["osmElements"] = self.osm_elements
        return out


def _plot_color(out: dict[str, Any], color: Field | str | None, scale: Scale | None) -> None:
    """Colors a plot's marks by a column, with an optional :class:`Scale` (a field's own scale counts too)."""
    if isinstance(color, Field) and color.scale is not None:
        if scale is not None:
            raise ValueError(f"plot {out.get('id') or out['dataRef']}: give the scale on the field or as scale=, not both")
        scale = color.scale
    if scale is not None and color is None:
        raise ValueError(f"plot {out.get('id') or out['dataRef']}: scale= colors by a column; give color= too")
    if color is not None:
        out["color"] = _axis(color)
    if scale is not None:
        plain = to_plain(scale)
        apply_plot_scale(f"plot {out.get('id') or out['dataRef']}", plain if isinstance(plain, dict) else {}, out)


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
    width: int | Literal["auto"] | None,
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
class Histogram(PlotOptions):
    source: object
    x: Field | str
    name: str | None = None
    bins: int | None = None
    selection: Selection | None = None
    width: int | Literal["auto"] | None = None
    height: int | None = None
    workspace: str | None = None
    title: str | None = None
    #: Space around the plot in pixels: all four of ``top``, ``right``, ``bottom`` and ``left`` (the schema refuses fewer).
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "bar", [_axis(self.x), "@transform"], self.name, self.selection,
            ["click"] if self.selection and self.selection.type == "point" else ["brushX"],
            self.width, self.height,
        )
        out["transform"] = {"preset": "binning-1d", "options": {"bins": self.bins or 30}}
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class Scatterplot(PlotOptions):
    source: object
    x: Field | str
    y: Field | str
    name: str | None = None
    color: Field | str | None = None
    selection: Selection | None = None
    width: int | Literal["auto"] | None = None
    height: int | None = None
    workspace: str | None = None
    title: str | None = None
    margins: dict[str, int] | None = None
    #: The colors of ``color``: a scheme, a numeric ``domain`` as the scale's ends, categories, or ``percentiles``.
    scale: Scale | None = None

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "scatter", [_axis(self.x), _axis(self.y)], self.name, self.selection,
            _events(self.selection, "click"), self.width, self.height,
        )
        _plot_color(out, self.color, self.scale)
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class Table(PlotOptions):
    column_formats: dict[str, str] | None = dataclass_field(default=None, kw_only=True)
    source: object
    columns: list[Field | str]
    name: str | None = None
    selection: Selection | None = None
    sort: dict[str, Any] | None = None
    width: int | Literal["auto"] | None = None
    height: int | None = None
    workspace: str | None = None
    title: str | None = None
    margins: dict[str, int] | None = None

    def __post_init__(self) -> None:
        if not self.columns:
            raise ValueError("Table requires at least one column")

    def to_dict(self) -> dict[str, Any]:
        columns = [_axis(column) for column in self.columns]
        out = _plot(
            self.source, "table", columns, self.name, self.selection, _events(self.selection, "click"),
            self.width, self.height,
        )
        if self.column_formats is not None:
            if not isinstance(self.column_formats, dict) or any(
                key not in columns or not isinstance(fmt, str) for key, fmt in self.column_formats.items()
            ):
                raise ValueError("column_formats must map table column names to D3 format strings")
            out["columnFormats"] = dict(self.column_formats)
        sort = self.sort or {}
        out["transform"] = {
            "preset": "sort",
            "options": {"column": sort.get("column") or columns[0], "direction": sort.get("direction") or "asc"},
        }
        return self._options(_extras(out, self.title, self.margins, self.workspace))


def _extras(out: dict[str, Any], title: str | None, margins: dict[str, int] | None, workspace: str | None) -> dict[str, Any]:
    if workspace is not None:
        out["workspace"] = workspace
    if title is not None:
        out["title"] = title
    if margins is not None:
        out["margins"] = dict(margins)
    return out


@dataclass(frozen=True)
class Barchart(PlotOptions):
    """One bar per feature: ``x`` names the bar (a category) and ``y`` is its height; ``color`` colors the bars."""

    source: object
    x: Field | str
    y: Field | str
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | Literal["auto"] | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None
    color: Field | str | None = None
    scale: Scale | None = None

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "bar", [_axis(self.x), _axis(self.y)], self.name, self.selection,
            ["click"], self.width, self.height,
        )
        _plot_color(out, self.color, self.scale)
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class ParallelCoordinates(PlotOptions):
    """One polyline per feature across the ``columns``, one vertical axis each; brush an axis to select.

    ``color`` colors the lines by a column.
    """

    source: object
    columns: list[Field | str]
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | Literal["auto"] | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None
    color: Field | str | None = None
    scale: Scale | None = None

    def __post_init__(self) -> None:
        if len(self.columns) < 2:
            raise ValueError("ParallelCoordinates requires at least two columns")

    def to_dict(self) -> dict[str, Any]:
        out = _plot(
            self.source, "parallel-coordinates", [_axis(c) for c in self.columns], self.name, self.selection,
            ["brushY"] if self.selection is None or self.selection.type != "point" else ["click"],
            self.width, self.height,
        )
        _plot_color(out, self.color, self.scale)
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class Boxplot(PlotOptions):
    """Compare the distribution of numeric y values across x categories."""

    source: object
    x: Field | str
    y: Field | str
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | Literal["auto"] | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        out = _plot(self.source, "boxplot", [_axis(self.x), _axis(self.y), "@transform"], self.name,
                    self.selection, _events(self.selection, "click"), self.width, self.height)
        out["transform"] = {"preset": "box-stats"}
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class Bubble(PlotOptions):
    """Scatter points with a third numeric attribute encoded by area."""

    source: object
    x: Field | str
    y: Field | str
    size: Field | str
    name: str | None = None
    selection: Selection | None = None
    color: Field | str | None = None
    scale: Scale | None = None
    title: str | None = None
    width: int | Literal["auto"] | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        axes = [_axis(field) for field in (self.x, self.y, self.size)]
        out = _plot(self.source, "bubble", axes, self.name, self.selection,
                    _events(self.selection, "click"), self.width, self.height)
        _plot_color(out, self.color, self.scale)
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class Density(PlotOptions):
    """Kernel density of a numeric field, optionally one curve per group."""

    source: object
    x: Field | str
    bandwidth: float | None = None
    points: int | None = None
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | Literal["auto"] | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        if self.bandwidth is not None and (not number(self.bandwidth) or self.bandwidth <= 0):
            raise ValueError("Density bandwidth must be positive and finite")
        if self.points is not None and (type(self.points) is not int or self.points < 2):
            raise ValueError("Density points must be an integer of at least two")
        axes = [_axis(self.x), "@transform"]
        if self.group_by is not None:
            if not isinstance(self.group_by, str) or not self.group_by.strip():
                raise ValueError("Density group_by needs a field")
            axes.insert(0, self.group_by)
        events = ["click"] if self.selection and self.selection.type == "point" else ["brushX"]
        out = _plot(self.source, "density", axes, self.name, self.selection, events, self.width, self.height)
        options = {k: v for k, v in (("bandwidth", self.bandwidth), ("points", self.points)) if v is not None}
        out["transform"] = {"preset": "density", "options": options}
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class Pie(PlotOptions):
    """Count rows per category or sum a numeric value within each category."""

    source: object
    category: Field | str
    value: Field | str | None = None
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | Literal["auto"] | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        if self.selection and self.selection.type != "point":
            raise ValueError("Pie and Donut require a point selection")
        mark = "donut" if isinstance(self, Donut) else "pie"
        out = _plot(self.source, mark, [_axis(self.category), "@transform"], self.name,
                    self.selection, ["click"], self.width, self.height)
        options = {"reducer": "count"} if self.value is None else {"reducer": "sum", "value": _axis(self.value)}
        out["transform"] = {"preset": "binning-1d", "options": options}
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class Donut(Pie):
    """A pie chart with an open center."""


@dataclass(frozen=True)
class Hexbin(PlotOptions):
    """Count points in hexagonal bins with a radius in display pixels."""

    source: object
    x: Field | str
    y: Field | str
    radius: float = 10
    name: str | None = None
    selection: Selection | None = None
    title: str | None = None
    width: int | Literal["auto"] | None = None
    height: int | None = None
    workspace: str | None = None
    margins: dict[str, int] | None = None

    def to_dict(self) -> dict[str, Any]:
        if not number(self.radius) or self.radius <= 0:
            raise ValueError("Hexbin radius must be positive and finite")
        out = _plot(self.source, "hexbin", [_axis(self.x), _axis(self.y)], self.name, self.selection,
                    _events(self.selection, "click"), self.width, self.height)
        out["color"] = "@transform"
        out["transform"] = {"preset": "binning-hex", "options": {"radius": self.radius}}
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class Heatmatrix(PlotOptions):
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
    width: int | Literal["auto"] | None = None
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
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class EventSeries(PlotOptions):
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
    width: int | Literal["auto"] | None = None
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
        return self._options(_extras(out, self.title, self.margins, self.workspace))


@dataclass(frozen=True)
class Timeseries(PlotOptions):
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
    width: int | Literal["auto"] | None = None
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
        return self._options(_extras(out, self.title, self.margins, self.workspace))


def _filter_value(value: Any, name: str) -> Any:
    """A filter value as UrbanSpec takes it: a number, text, or a time as ISO 8601 text."""
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        value = value.item()  # a numpy scalar
    if isinstance(value, (_dt.datetime, _dt.date)):
        return value.isoformat()
    if isinstance(value, bool) or isinstance(value, (int, float, str)):
        return value
    raise TypeError(f"filter {name} must be a number, text, a date or a datetime, not {type(value).__name__}")


def filter(column: Field | str, *, min: Any = None, max: Any = None, one_of: Any = None) -> dict[str, Any]:  # noqa: A001
    """A condition on a column, for :meth:`Layer.where` and the widget's ``filters`` trait.

    A row passes when its value is at least ``min``, at most ``max`` and one of ``one_of``, of those given.

    @example
    widget.filters = {"frames": [ak.filter("captured_at", min=start, max=end)]}
    """
    out: dict[str, Any] = {"column": _axis(column)}
    if min is not None:
        out["min"] = _filter_value(min, "min")
    if max is not None:
        out["max"] = _filter_value(max, "max")
    if one_of is not None:
        out["oneOf"] = [_filter_value(v, "one_of") for v in one_of]
    if len(out) == 1:
        raise ValueError(f"filter on {out['column']!r} needs min, max or one_of")
    return out


def _axis(axis: Field | str) -> str:
    return axis.field if isinstance(axis, Field) else axis


@dataclass(frozen=True)
class Layout(Serializable):
    type: Literal["vertical", "horizontal", "grid"] = "vertical"
    columns: int | None = None
    gap: int | None = None
