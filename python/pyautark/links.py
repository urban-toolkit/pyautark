from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ._serialise import Serializable


@dataclass(frozen=True)
class Link(Serializable):
    """Selecting in a plot highlights or filters a target plot or map layer.

    ``selection`` is a :class:`~pyautark.selections.Selection` or its name. ``target`` is the layer: its id (else its
    table), the :class:`~pyautark.views.Layer` itself, or a ``(map, layer)`` pair, where the map is a
    :class:`~pyautark.views.Map` or its name. A layer id that more than one map draws must name the map.
    A plot target can be the plot itself, its selection or its id. A layer name wins over a plot name.
    Use ``action="filter"`` to show only selected rows until the selection clears. Plot links and filters
    are directional. Add a reverse plot link for two-way highlighting.
    """

    selection: object
    target: object
    action: Literal["highlight", "filter"] | None = "highlight"
