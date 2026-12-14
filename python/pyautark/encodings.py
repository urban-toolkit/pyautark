from __future__ import annotations

import re
import warnings
from dataclasses import dataclass, field as dataclass_field
from typing import Any, Literal

from ._serialise import Serializable


@dataclass(frozen=True)
class Scale(Serializable):
    type: Literal["linear", "quantile", "categorical"] | None = None
    scheme: str | None = None
    domain: list[Any] | None = None
    domain_strategy: Literal["minMax", "percentile", "user"] | None = dataclass_field(
        default=None,
        metadata={"json": "domainStrategy"},
    )
    #: The layer's own ``#rrggbb`` colors for a categorical scale, one per ``domain`` entry and in its order.
    #: They take the place of a named ``scheme``, so a map can keep a fixed palette: set one or the other.
    colors: list[str] | None = None
    #: Percentiles that set the ends of a scale of numbers, as ``(low, high)``, such as ``(2, 98)``: UrbanSpec's
    #: ``normalization`` with ``mode: 'percentile'``. ``type='quantile'`` alone takes 2 and 98.
    percentiles: tuple[float, float] | None = None
    #: A categorical layer's category for the values outside ``domain`` (UrbanSpec ``catchAllCategory``).
    catch_all: str | None = dataclass_field(default=None, metadata={"json": "catchAll"})
    #: A raster layer's value at the middle of its scale, so a diverging scheme's middle color marks it.
    center: float | None = None
    #: Run a raster layer's scale from its highest value to its lowest.
    reverse: bool | None = None


@dataclass(frozen=True)
class Field(Serializable):
    field: str
    scale: Scale | None = None


@dataclass(frozen=True)
class Value(Serializable):
    value: str | int | float | bool


@dataclass(frozen=True)
class Encoding(Serializable):
    color: Field | Value | None = None
    opacity: Field | Value | None = None
    size: Field | Value | None = None
    height: Field | Value | None = None


def field(name: str, scale: Scale | None = None) -> Field:
    return Field(field=name, scale=scale)


def value(raw: str | int | float | bool) -> Value:
    return Value(value=raw)


_HEX_COLOR = re.compile(r"^#[0-9a-fA-F]{6}$")

_CATEGORICAL = (
    "Accent Dark2 Category10 Observable10 Paired Pastel1 Pastel2 Set1 Set2 Set3 Tableau10"
).split()
_CONTINUOUS = (
    "Reds Blues Greens Greys Oranges Purples Turbo Viridis Inferno Magma Plasma Cividis Warm Cool "
    "CubehelixDefault BuGn BuPu GnBu OrRd PuBuGn PuBu PuRd RdPu YlGnBu YlGn YlOrBr YlOrRd "
    "BrBG PRGn PiYG PuOr RdBu RdGy RdYlBu RdYlGn Spectral"
).split()

#: Scheme name as written in Python (case and punctuation ignored) -> UrbanSpec ``colorMapInterpolator``.
COLOR_SCHEMES: dict[str, str] = {
    **{name.lower(): f"scheme{name}" for name in _CATEGORICAL},
    **{name.lower(): f"interpolate{name}" for name in _CONTINUOUS},
}


def drop(where: str, message: str) -> None:
    """Report a part of the spec that UrbanSpec has no field for."""
    warnings.warn(f"{where}: {message}; dropped", UserWarning, stacklevel=4)


def hex_color(where: str, color: Any) -> str | None:
    """``color`` when it is ``#rrggbb``; otherwise report it and return ``None``."""
    if isinstance(color, str) and _HEX_COLOR.match(color):
        return color
    drop(where, f"color {color!r} is not '#rrggbb'")
    return None


def apply_scale(where: str, scale: dict[str, Any], layer_ref: dict[str, Any]) -> None:
    """Writes a plain-dict color scale as UrbanSpec's colorMap fields on a layer reference."""
    scheme = scale.get("scheme")
    if scheme:
        key = re.sub(r"[^a-z0-9]", "", scheme.lower())
        if key in COLOR_SCHEMES:
            layer_ref["colorMapInterpolator"] = COLOR_SCHEMES[key]
        else:
            drop(where, f"color scheme {scheme!r} is not one of UrbanSpec's")

    strategy = scale.get("domainStrategy")
    domain = scale.get("domain")
    percentiles = scale.get("percentiles")
    if percentiles is not None:
        if not (
            isinstance(percentiles, list) and len(percentiles) == 2
            and all(isinstance(v, (int, float)) and 0 <= v <= 100 for v in percentiles)
            and percentiles[0] < percentiles[1]
        ):
            raise ValueError(f"{where}: Scale percentiles must be (low, high), from 0 to 100, low below high")
        layer_ref["normalization"] = {
            "mode": "percentile", "lowerPercentile": percentiles[0], "upperPercentile": percentiles[1],
        }
    elif scale.get("type") == "quantile" or strategy == "percentile":
        layer_ref["normalization"] = {"mode": "percentile"}
    if strategy == "user" or (domain and scale.get("type") != "categorical"):
        if isinstance(domain, list) and len(domain) == 2 and all(isinstance(v, (int, float)) for v in domain):
            layer_ref["colorMapRange"] = list(domain)
        else:
            drop(where, f"scale.domain {domain!r} is not a numeric [low, high]")
    elif scale.get("type") == "categorical" and domain:
        layer_ref["colorMapDomain"] = [str(v) for v in domain]

    colors = scale.get("colors")
    if colors:
        # These raise, not drop: a color left out would shift every color after it onto the wrong category.
        if scale.get("type") != "categorical" or not domain:
            raise ValueError(f"{where}: Scale(colors=...) needs type='categorical' and a domain naming each category")
        if scheme:
            raise ValueError(f"{where}: Scale takes a scheme or colors, not both; autk colors a scale by one of them")
        if len(colors) != len(domain):
            raise ValueError(f"{where}: Scale has {len(colors)} colors for {len(domain)} domain entries; they pair one to one")
        bad = [color for color in colors if not (isinstance(color, str) and _HEX_COLOR.match(color))]
        if bad:
            raise ValueError(f"{where}: Scale colors must be '#rrggbb', got {bad[0]!r}")
        layer_ref["colorMapCategoryColors"] = list(colors)

    if scale.get("catchAll") is not None:
        if scale.get("type") != "categorical":
            raise ValueError(f"{where}: Scale(catch_all=...) needs type='categorical'")
        layer_ref["catchAllCategory"] = scale["catchAll"]
    for key, name, spec_key in (("center", "center", "colorMapCenter"), ("reverse", "reverse", "colorMapReverse")):
        if scale.get(key) is not None:
            if scale.get("type") == "categorical":
                raise ValueError(f"{where}: Scale({name}=...) applies to a scale of numbers, not a categorical one")
            layer_ref[spec_key] = scale[key]


def apply_plot_scale(where: str, scale: dict[str, Any], plot: dict[str, Any]) -> None:
    """Writes a plain-dict color scale as UrbanSpec's color fields on a plot.

    A plot takes a categorical scheme and a scheme of numbers in two fields, and has no fixed colors, catch-all
    category, center or reversal, which are refused.
    """
    for key, name in (("colors", "colors"), ("catchAll", "catch_all"), ("center", "center"), ("reverse", "reverse")):
        if scale.get(key) is not None:
            raise ValueError(f"{where}: a plot's Scale takes no {name}; only map layers do")
    layer_like: dict[str, Any] = {}
    apply_scale(where, scale, layer_like)
    interpolator = layer_like.pop("colorMapInterpolator", None)
    if interpolator is not None:
        key = "categoricalColorMapInterpolator" if interpolator.startswith("scheme") else "colorMapInterpolator"
        plot[key] = interpolator
    plot.update(layer_like)


def require_hex(where: str, color: Any) -> str:
    """``color`` when it is ``#rrggbb``; otherwise raise, for fields that have no sensible fallback."""
    if isinstance(color, str) and _HEX_COLOR.match(color):
        return color
    raise ValueError(f"{where}: color {color!r} is not '#rrggbb'")
