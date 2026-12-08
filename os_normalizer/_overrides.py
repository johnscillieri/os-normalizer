"""User-supplied data layers applied over the packaged data files.

An override uses the same keys as the packaged files, nested under the file's name::

    # my-os-data.toml
    [[windows.client_builds]]
    start = 26300
    end = 26399
    product = "Windows 11"
    channel = "26H2"

    [[apple.macos]]
    darwin = 26
    version = "27"
    codename = "Example"

Rows merge by their key (``start`` for builds, ``name`` for products, ``darwin`` for macOS,
``id`` for distros and BSD derivatives): a matching row is updated, a new one is added.

Load overrides with :func:`load_overrides`, or list TOML files in the ``OS_NORMALIZER_DATA``
environment variable (separated by ``os.pathsep``); those are read on first use.
Nothing is fetched from the network.
"""

from __future__ import annotations

import os
import tomllib
from pathlib import Path
from typing import Any

ENV_VAR = "OS_NORMALIZER_DATA"

_LAYERS: list[dict[str, Any]] = []
_env_cache: tuple[str, list[dict[str, Any]]] | None = None


def _datastore():  # noqa: ANN202
    from os_normalizer import _datastore as datastore  # noqa: PLC0415

    return datastore


def _read(source: str | os.PathLike[str] | dict[str, Any]) -> dict[str, Any]:
    if isinstance(source, dict):
        layer = source
    else:
        with Path(source).open("rb") as fh:
            layer = tomllib.load(fh)
    unknown = set(layer) - set(_datastore().DATA_FILES)
    if unknown:
        msg = f"unknown data file(s) in override: {sorted(unknown)}; expected {list(_datastore().DATA_FILES)}"
        raise ValueError(msg)
    return layer


def load_overrides(source: str | os.PathLike[str] | dict[str, Any]) -> None:
    """Apply an override layer (a TOML file path or an equivalent dict) on top of current data.

    Later layers win. Takes effect for the next parse.
    """
    _LAYERS.append(_read(source))
    _datastore().reset()


def clear_overrides() -> None:
    """Remove layers added with :func:`load_overrides` (``OS_NORMALIZER_DATA`` files still apply)."""
    _LAYERS.clear()
    _datastore().reset()


def _env_layers() -> list[dict[str, Any]]:
    global _env_cache  # noqa: PLW0603
    value = os.environ.get(ENV_VAR, "")
    if _env_cache is None or _env_cache[0] != value:
        paths = [p for p in value.split(os.pathsep) if p.strip()]
        _env_cache = (value, [_read(p) for p in paths])
    return _env_cache[1]


def active_layers() -> list[dict[str, Any]]:
    """Return override layers in the order they apply: environment files, then loaded layers."""
    return [*_env_layers(), *_LAYERS]
