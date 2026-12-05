"""User-supplied data layers applied over the packaged data files."""

from __future__ import annotations

from typing import Any

_LAYERS: list[dict[str, Any]] = []


def active_layers() -> list[dict[str, Any]]:
    """Return override layers in the order they apply."""
    return list(_LAYERS)
