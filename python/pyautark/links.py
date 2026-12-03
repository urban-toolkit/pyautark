from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ._serialise import Serializable


@dataclass(frozen=True)
class Link(Serializable):
    """Selecting in the plot that owns ``selection`` highlights the same features on the map layer ``target``.

    ``selection`` is a :class:`~pyautark.selections.Selection` or its name. ``target`` is the layer: its id (else its
    table), the :class:`~pyautark.views.Layer` itself, or a ``(map, layer)`` pair, where the map is a
    :class:`~pyautark.views.Map` or its name. A layer id that more than one map draws must name the map.
    UrbanSpec links by highlighting only, so any other ``action`` is refused when the spec is built.
    """

    selection: object
    target: object
    action: Literal["highlight"] | None = "highlight"
