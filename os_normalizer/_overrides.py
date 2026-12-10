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

import copy
import os
import tomllib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from os_normalizer._schema import validate_layer

ENV_VAR = "OS_NORMALIZER_DATA"

_LAYERS: list[dict[str, Any]] = []
_env_cache: tuple[str, list[dict[str, Any]]] | None = None


def _datastore():  # noqa: ANN202
    from os_normalizer import _datastore as datastore  # noqa: PLC0415

    return datastore


def _read(source: str | os.PathLike[str] | Mapping[str, Any]) -> dict[str, Any]:
    """Return a validated layer the caller can't change afterwards (a dict is deep-copied)."""
    if isinstance(source, Mapping):
        layer = copy.deepcopy(dict(source))
        name = "override"
    else:
        with Path(source).open("rb") as fh:
            layer = tomllib.load(fh)
        name = f"override {os.fspath(source)}"
    validate_layer(layer, name)
    return layer


def load_overrides(source: str | os.PathLike[str] | Mapping[str, Any]) -> None:
    """Apply an override layer (a TOML file path or an equivalent dict) on top of current data.

    Later layers win. Takes effect for the next parse. The layer is checked against the data
    schema, alone and merged with the data and earlier layers, before it is added: a misspelled
    table or field, a row without its key, a value of the wrong type or an incomplete new row
    raises ValueError naming the file, table, row and field, and leaves the current data as it
    was. A dict is copied, so changing it afterwards has no effect.
    """
    layer = _read(source)
    datastore = _datastore()
    # Check, add and publish as one step, so concurrent loads and clears can't interleave with it or
    # with a lookup building the tables (#96).
    with datastore.LOCK:
        datastore.check_layers([*active_layers(), layer])
        _LAYERS.append(layer)
        datastore.reset()


def clear_overrides() -> None:
    """Remove layers added with :func:`load_overrides` (``OS_NORMALIZER_DATA`` files still apply)."""
    datastore = _datastore()
    with datastore.LOCK:
        _LAYERS.clear()
        datastore.reset()


def _env_layers() -> list[dict[str, Any]]:
    global _env_cache  # noqa: PLW0603
    value = os.environ.get(ENV_VAR, "")
    if _env_cache is None or _env_cache[0] != value:
        paths = [p for p in value.split(os.pathsep) if p.strip()]
        _env_cache = (value, [_read(p) for p in paths])
    return _env_cache[1]


def active_layers() -> list[dict[str, Any]]:
    """Return override layers in the order they apply: environment files, then loaded layers."""
    with _datastore().LOCK:
        return [*_env_layers(), *_LAYERS]
