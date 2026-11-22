from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ._serialise import Serializable


@dataclass(frozen=True)
class Link(Serializable):
    """Selecting in the plot that owns ``selection`` highlights the same features on the map layer ``target``.

    ``selection`` is a :class:`~pyautark.selections.Selection` or its name; ``target`` is a layer id (or the layer).
    UrbanSpec links by highlighting only, so any other ``action`` is refused when the spec is built.
    """

    selection: object
    target: object
    action: Literal["highlight"] | None = "highlight"
