"""The schema of the release data files and override layers (issue #107).

Every data file (``os_normalizer/data/<name>.toml``) and every override layer is checked against
it, so a misspelled table or field, a row without its merge key or a value of the wrong type is a
``ValueError`` naming the file, table, row and field, instead of an override that silently does
nothing or breaks a later parse.

Two checks run:

- :func:`validate_layer` checks one override layer as given. A row may be partial: rows merge by
  their key (``start``, ``name``, ...), so a row that updates an existing one needs only the key
  and the fields it changes.
- :func:`validate_data` checks a whole data file after the layers are merged over it: every row
  must then have all of its required fields, so a new row added by an override must be complete.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any, NoReturn

_NT_VERSION_RE = re.compile(r"\d{1,9}(?:\.\d{1,9})?")


@dataclass(frozen=True)
class _Type:
    """A value check with the name used in error messages."""

    name: str
    check: Callable[[Any], bool]


def _is_int(v: object) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_str_list(v: object) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _is_str_map(v: object) -> bool:
    return isinstance(v, Mapping) and all(isinstance(k, str) and isinstance(x, str) for k, x in v.items())


INT = _Type("an integer", _is_int)
STR = _Type("a string", lambda v: isinstance(v, str))
BOOL = _Type("a boolean", lambda v: isinstance(v, bool))
STR_LIST = _Type("a list of strings", _is_str_list)
STR_MAP = _Type("a table of strings", _is_str_map)
NT_MAP = _Type(
    'a table of "major.minor" NT versions to strings',
    lambda v: _is_str_map(v) and all(_NT_VERSION_RE.fullmatch(k) for k in v),
)
META = _Type("a table", lambda v: isinstance(v, Mapping))
CPE_LEGACY = _Type(
    "a table with below (integer) and part, vendor, product (strings)",
    lambda v: (
        isinstance(v, Mapping)
        and set(v) == {"below", "part", "vendor", "product"}
        and _is_int(v["below"])
        and all(isinstance(v[k], str) for k in ("part", "vendor", "product"))
    ),
)


@dataclass(frozen=True)
class Rows:
    """An array of tables (``[[name]]``).

    ``key`` is the field rows merge by; a list without one is replaced whole by an override.
    ``required`` fields must be present in every row once the layers are merged.
    """

    fields: Mapping[str, _Type]
    required: frozenset[str]
    key: str | None = None
    # (field, field it needs): a row with the first must also have the second once merged
    needs: tuple[tuple[str, str], ...] = field(default=())


def _rows(
    fields: Mapping[str, _Type],
    required: set[str],
    key: str | None = None,
    needs: tuple[tuple[str, str], ...] = (),
) -> Rows:
    return Rows(fields, frozenset(required), key, needs)


_BUILDS = _rows({"start": INT, "end": INT, "product": STR, "channel": STR}, {"start", "product"}, "start")

SCHEMA: dict[str, dict[str, _Type | Rows]] = {
    "windows": {
        "meta": META,
        "windows11_min_build": INT,
        "client_builds": _BUILDS,
        "server_builds": _BUILDS,
        "ltsc": _rows(
            {"product": STR, "channel": STR, "year": INT, "feature_update": STR},
            {"product", "channel", "year", "feature_update"},
        ),
        "nt_client": NT_MAP,
        "nt_server": NT_MAP,
        "products": _rows(
            {"name": STR, "aliases": STR_LIST, "nt": STR, "cpe": STR, "build": STR, "kernel": STR}, {"name"}, "name"
        ),
    },
    "apple": {
        "meta": META,
        "macos": _rows(
            {"darwin": INT, "version": STR, "codename": STR, "aliases": STR_LIST},
            {"darwin", "version", "codename"},
            "darwin",
        ),
    },
    "linux": {
        "meta": META,
        "kernel_tags": _rows({"tag": STR, "distro": STR, "note": STR}, {"tag", "distro"}),
        "distros": _rows(
            {
                "id": STR,
                "name": STR,
                "aliases": STR_LIST,
                "codenames": STR_MAP,
                "vendor": STR,
                "cpe_vendor": STR,
                "cpe_product": STR,
                "cpe_strategy": STR,
                "ids": STR_LIST,
                "min_major": INT,
            },
            {"id"},
            "id",
            needs=(("cpe_product", "cpe_vendor"),),
        ),
    },
    "huawei": {
        "meta": META,
        "series": _rows({"prefix": STR, "cpe": STR}, {"prefix", "cpe"}, "prefix"),
        "firmware": STR_LIST,
    },
    "vmware": {
        "meta": META,
        "esxi_builds": _rows(
            {
                "build": INT,
                "version": STR,
                "name": STR,
                "release": STR,
                "level": STR,
                "date": STR,
                "bulletin": STR,
            },
            {"build", "version", "name"},
            "build",
        ),
    },
    "bsd": {
        "meta": META,
        "derivatives": _rows(
            {
                "id": STR,
                "name": STR,
                "vendor": STR,
                "kernel": STR,
                "match": STR_LIST,
                "inferred": STR_LIST,
                "exclude": STR_LIST,
                "cpe_part": STR,
                "cpe_vendor": STR,
                "cpe_product": STR,
                "cpe_minor_width": INT,
                "cpe_legacy": CPE_LEGACY,
                "version_from_base": BOOL,
            },
            {"id", "name", "vendor", "kernel", "match", "cpe_vendor", "cpe_product"},
            "id",
        ),
    },
}

# Row merge keys by table name, for _datastore.merge.
ROW_KEYS: dict[str, str] = {
    table: spec.key
    for tables in SCHEMA.values()
    for table, spec in tables.items()
    if isinstance(spec, Rows) and spec.key
}


def _fail(where: str, problem: str) -> NoReturn:
    msg = f"{where}: {problem}"
    raise ValueError(msg)


def _check_value(where: str, spec: _Type, value: object) -> None:
    if not spec.check(value):
        _fail(where, f"expected {spec.name}, got {type(value).__name__} {value!r}"[:300])


def _row_label(table: str, i: int, row: Mapping[str, Any], key: str | None) -> str:
    if key and key in row:
        return f"{table}[{i}] ({key}={row[key]!r})"
    return f"{table}[{i}]"


def _check_row(label: str, spec: Rows, row: Mapping[str, Any], *, complete: bool) -> None:
    unknown = sorted(set(row) - set(spec.fields))
    if unknown:
        _fail(label, f"unknown field(s) {unknown}; expected some of {sorted(spec.fields)}")
    for fname, value in row.items():
        _check_value(f"{label}.{fname}", spec.fields[fname], value)
    if spec.key and spec.key not in row:
        _fail(label, f"missing the row key {spec.key!r} (rows merge by it)")
    # A partial row in a layer updates the row with its key; a list without a key is replaced whole.
    must = spec.required if complete or not spec.key else frozenset()
    missing = sorted(must - set(row))
    if missing:
        new = " (a new row must be complete)" if complete and spec.key else ""
        _fail(label, f"missing required field(s) {missing}{new}")
    if complete:
        for has, needs in spec.needs:
            if has in row and needs not in row:
                _fail(label, f"{has!r} needs {needs!r}")


def _check_rows(name: str, table: str, spec: Rows, rows: object, *, complete: bool) -> None:
    where = f"{name}.{table}"
    if not isinstance(rows, list):
        _fail(where, f"expected an array of tables ([[{table}]]), got {type(rows).__name__}")
    seen: set[object] = set()
    for i, row in enumerate(rows):
        if not isinstance(row, Mapping):
            _fail(f"{where}[{i}]", f"expected a table, got {type(row).__name__} {row!r}"[:300])
        label = f"{name}.{_row_label(table, i, row, spec.key)}"
        _check_row(label, spec, row, complete=complete)
        if spec.key:
            if row[spec.key] in seen:
                _fail(label, f"duplicate {spec.key} {row[spec.key]!r}")
            seen.add(row[spec.key])


def _check_file(name: str, data: object, *, complete: bool) -> None:
    if name not in SCHEMA:
        _fail(name, f"unknown data file; expected one of {list(SCHEMA)}")
    if not isinstance(data, Mapping):
        _fail(name, f"expected a table, got {type(data).__name__}")
    spec = SCHEMA[name]
    unknown = sorted(set(data) - set(spec))
    if unknown:
        tables = ", ".join(f"{name}.{t}" for t in unknown)
        _fail(name, f"unknown table(s) {tables}; expected some of {sorted(spec)}")
    for table, value in data.items():
        tspec = spec[table]
        if isinstance(tspec, Rows):
            _check_rows(name, table, tspec, value, complete=complete)
        else:
            _check_value(f"{name}.{table}", tspec, value)


def validate_layer(layer: object, source: str = "override") -> None:
    """Check one override layer (``{file name: {table: ...}}``) as given; rows may be partial updates."""
    if not isinstance(layer, Mapping):
        _fail(source, f"expected a table of data files, got {type(layer).__name__}")
    unknown = sorted(set(layer) - set(SCHEMA))
    if unknown:
        _fail(source, f"unknown data file(s) {unknown}; expected some of {list(SCHEMA)}")
    for name, data in layer.items():
        try:
            _check_file(name, data, complete=False)
        except ValueError as exc:
            _fail(source, str(exc))


def validate_data(name: str, data: object) -> None:
    """Check a complete data file (packaged, or with the override layers merged over it)."""
    _check_file(name, data, complete=True)
