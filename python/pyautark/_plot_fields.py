"""Translate and validate the shared, data-independent plot settings."""
from __future__ import annotations

import math
from typing import Any

from .encodings import require_hex


def number(value: object) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)
