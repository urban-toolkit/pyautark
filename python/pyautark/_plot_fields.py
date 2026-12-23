"""Translate and validate the shared, data-independent plot settings."""
from __future__ import annotations

import math
from typing import Any

from .encodings import require_hex


def number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _coordinate(value: object) -> bool:
    return number(value) or isinstance(value, str)


def _domain(value: Any) -> dict[str, list[Any]]:
    if isinstance(value, dict) and set(value) == {"domain"}:
        value = value["domain"]
    if isinstance(value, (tuple, list)) and value:
        if len(value) == 2 and all(map(number, value)) and value[0] < value[1]:
            return {"domain": list(value)}
        if all(isinstance(item, str) for item in value) and len(set(value)) == len(value):
            return {"domain": list(value)}
    raise ValueError("A plot domain needs increasing numeric bounds or an ordered list of unique category strings")


def plot_scales(scales: dict[str, Any], mark: str) -> dict[str, Any]:
    if not isinstance(scales, dict) or not scales:
        raise ValueError("scales must name at least one axis")
    if mark == "parallel-coordinates" and set(scales) == {"dimensions"}:
        dimensions = scales["dimensions"]
        if isinstance(dimensions, dict) and dimensions:
            return {"dimensions": {key: _domain(value) for key, value in dimensions.items()}}
    if mark in ("table", "parallel-coordinates") or set(scales) - {"x", "y"}:
        raise ValueError("Use x and y scales for charts, dimensions for parallel coordinates and no scales for tables")
    return {axis: _domain(domain) for axis, domain in scales.items()}


def plot_filters(filters: Any) -> Any:
    multiple = isinstance(filters, (list, tuple))
    result = []
    for clause in filters if multiple else [filters]:
        if (not isinstance(clause, dict) or set(clause) != {"attribute", "op", "value"}
                or not isinstance(clause["attribute"], str) or not clause["attribute"].strip()):
            raise ValueError("Each filter needs an attribute, op and value")
        op, value = clause["op"], clause["value"]
        if op in ("in", "not-in"):
            valid = isinstance(value, (list, tuple)) and all(map(_coordinate, value))
            if valid:
                value = list(value)
        elif op in ("==", "!="):
            valid = _coordinate(value)
        else:
            valid = op in (">", ">=", "<", "<=") and number(value)
        if not valid:
            raise ValueError(f"Invalid filter operator or comparison value for {op!r}")
        result.append({**clause, "value": value})
    return result if multiple else result[0]


def plot_top_k(value: Any) -> dict[str, Any]:
    config = value if isinstance(value, dict) else {"k": value}
    k = config.get("k")
    if (type(k) is not int or k < 1 or set(config) - {"k", "others"}
            or not isinstance(config.get("others", False), (str, bool))):
        raise ValueError("top_k takes a positive integer k and optional others (boolean or label)")
    return dict(config)


def plot_annotations(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    result = []
    for item in items:
        key = item.get("id") if isinstance(item, dict) else None
        if not isinstance(key, str) or not key.strip() or key in seen:
            raise ValueError("Annotations need unique nonempty string ids")
        seen.add(key)
        kind = item.get("type")
        keys = set(item) - {"type", "id", "color", "label"}
        valid = False
        if kind == "point":
            valid = (keys == {"x", "y"} and _coordinate(item["x"]) and _coordinate(item["y"])) or (
                keys == {"series", "x"} and isinstance(item["series"], str) and isinstance(item["x"], str))
        elif kind == "line" and keys == {"fit"}:
            valid = item["fit"] == "linear"
        elif keys == {"x"} or keys == {"y"}:
            axis = next(iter(keys))
            pos = item[axis]
            if kind == "line":
                valid = _coordinate(pos)
            elif kind == "band" and isinstance(pos, (list, tuple)) and len(pos) == 2 and all(map(_coordinate, pos)):
                item = {**item, axis: list(pos)}
                valid = True
        if not valid or not isinstance(item.get("label", ""), str):
            raise ValueError(f"Invalid line, band or point annotation {key!r}")
        if "color" in item:
            require_hex(f"annotation {key!r}", item["color"])
        result.append(dict(item))
    return result
