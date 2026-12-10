"""Load OS release data from the packaged TOML files (``os_normalizer/data``).

The TOML files are the single source of truth for version/build/codename knowledge.
Parsers read the derived tables through :func:`tables`, which is cached (see LOCK for how
that works across threads); call :func:`reset` after changing the data layers so the next lookup
rebuilds them.
Override layers (os_normalizer._overrides) are merged over the packaged files. The
OS_NORMALIZER_DATA environment variable is read when the tables are first built;
call reset() if it changes later.
"""

from __future__ import annotations

import re
import threading
import tomllib
from dataclasses import dataclass, field
from importlib import resources
from typing import Any

from os_normalizer._schema import ROW_KEYS, validate_data

DATA_FILES = ("windows", "apple", "linux", "huawei", "vmware", "bsd")


def packaged(name: str) -> dict[str, Any]:
    """Return one packaged data file, parsed."""
    text = resources.files("os_normalizer").joinpath("data", f"{name}.toml").read_text(encoding="utf-8")
    return tomllib.loads(text)


# Concurrency (#96). The merged data files and the tables built from them are one snapshot, built
# under LOCK and dropped by reset(). load_overrides/clear_overrides hold LOCK while they change the
# layers and call reset(), so a snapshot is never built from layers that an update has replaced:
# a lookup that starts after load_overrides() returns sees its layer. Readers take the snapshot
# without the lock once it exists. Re-entrant because load_overrides holds it while it validates.
LOCK = threading.RLock()


@dataclass(frozen=True)
class _Snapshot:
    data: dict[str, dict[str, Any]]
    tables: Tables


_snapshot: _Snapshot | None = None


def _current() -> _Snapshot:
    global _snapshot  # noqa: PLW0603
    snap = _snapshot
    if snap is None:
        with LOCK:
            snap = _snapshot
            if snap is None:
                data = {name: merged(name, _layers()) for name in DATA_FILES}
                snap = _snapshot = _Snapshot(data, build_tables(data))
    return snap


def raw(name: str) -> dict[str, Any]:
    """Return a data file with any override layers applied."""
    return _current().data[name]


def merged(name: str, layers: list[dict[str, Any]]) -> dict[str, Any]:
    """Return the packaged data file with ``layers`` merged over it, checked against the schema.

    Raises ValueError when the result is invalid, e.g. a new row an override added is incomplete.
    """
    data = packaged(name)
    for layer in layers:
        if name in layer:
            data = merge(data, layer[name])
    try:
        validate_data(name, data)
    except ValueError as exc:
        msg = f"release data with override layers applied: {exc}" if layers else str(exc)
        raise ValueError(msg) from None
    return data


def _layers() -> list[dict[str, Any]]:
    # Override layers are added by os_normalizer._overrides; kept here to avoid an import cycle.
    from os_normalizer import _overrides as overrides  # noqa: PLC0415

    return overrides.active_layers()


# Keys that identify a row in each list, so an override replaces the matching row instead of duplicating it.
_ROW_KEYS = ROW_KEYS


def merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Merge ``override`` into a copy of ``base``.

    Tables merge recursively. Lists of rows listed in ``_ROW_KEYS`` merge by key: a row with
    a known key replaces that row's fields, a new key is appended. Other values are replaced.
    """
    out = dict(base)
    for key, value in override.items():
        current = out.get(key)
        if isinstance(current, dict) and isinstance(value, dict):
            out[key] = merge(current, value)
        elif isinstance(current, list) and isinstance(value, list) and key in _ROW_KEYS:
            out[key] = _merge_rows(current, value, _ROW_KEYS[key])
        else:
            out[key] = value
    return out


def _merge_rows(base: list[dict[str, Any]], new: list[dict[str, Any]], row_key: str) -> list[dict[str, Any]]:
    rows = [dict(r) for r in base]
    index = {r.get(row_key): i for i, r in enumerate(rows)}
    for row in new:
        k = row.get(row_key)
        if k in index:
            rows[index[k]] = {**rows[index[k]], **row}
        else:
            index[k] = len(rows)
            rows.append(dict(row))
    return rows


def _nt_key(value: str) -> tuple[int, int]:
    major, _, minor = str(value).partition(".")
    return int(major), int(minor or 0)


@dataclass(frozen=True)
class BsdDerivative:
    """One row of data/bsd.toml with its patterns compiled."""

    row: dict[str, Any]
    match: tuple[re.Pattern[str], ...]
    inferred: tuple[re.Pattern[str], ...]
    exclude: tuple[re.Pattern[str], ...]


def _bsd_derivative(row: dict[str, Any]) -> BsdDerivative:
    def compile_all(key: str) -> tuple[re.Pattern[str], ...]:
        try:
            return tuple(re.compile(pattern, re.IGNORECASE) for pattern in row.get(key, []))
        except re.error as exc:
            msg = f"bsd.derivatives (id={row.get('id')!r}).{key}: invalid regular expression: {exc}"
            raise ValueError(msg) from None

    return BsdDerivative(row, compile_all("match"), compile_all("inferred"), compile_all("exclude"))


@dataclass(frozen=True)
class Tables:
    """Lookup tables derived from the data files."""

    windows_client_builds: list[tuple[int, int, str, str]]
    windows_server_builds: list[tuple[int, int, str, str]]
    windows_nt_client: dict[tuple[int, int], str]
    windows_nt_server: dict[tuple[int, int], str]
    # (product, aliases) in match order
    windows_product_patterns: list[tuple[str, tuple[str, ...]]]
    # product -> (nt_major, nt_minor, default build, default kernel version)
    windows_product_defaults: dict[str, tuple[int, int, str | None, str | None]]
    # lowercased product -> CPE product token
    windows_cpe_products: dict[str, str]
    # lowercased marketing channels of NT 10+ client releases (e.g. "24h2")
    windows_channels: frozenset[str]
    # NT 10.0 client builds at/above this are Windows 11 even when not listed
    windows11_min_build: int
    # darwin major -> ("macOS", version, codename)
    macos_darwin: dict[int, tuple[str, str, str]]
    # lowercased codename/alias -> "macOS <version>"
    macos_aliases: dict[str, str]
    # distro id (incl. alternate ids) -> distro row
    distros: dict[str, dict[str, Any]] = field(default_factory=dict)
    # (lowercase alias, distro row), longest alias first
    distro_aliases: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    # kernel release tag rows, e.g. {"tag": "el", "distro": "rhel"}
    kernel_tags: list[dict[str, Any]] = field(default_factory=list)
    # Huawei (model prefix, CPE product prefix), longest prefix first
    huawei_series: tuple[tuple[str, str], ...] = ()
    # NVD Huawei network firmware products, e.g. "s5700_firmware"
    huawei_firmware: frozenset[str] = frozenset()
    # ESXi build number -> esxi_builds row (version, name, release, level, bulletin)
    esxi_builds: dict[int, dict[str, Any]] = field(default_factory=dict)
    # BSD derivatives (data/bsd.toml) in match order
    bsd_derivatives: tuple[BsdDerivative, ...] = ()
    # derivative id -> its bsd.toml row
    bsd_derivative_ids: dict[str, dict[str, Any]] = field(default_factory=dict)
    # Windows product -> {lowercased channel: channel} from both build tables (e.g. "24h2" -> "24H2")
    windows_product_channels: dict[str, dict[str, str]] = field(default_factory=dict)
    # (Windows product, "LTSB"/"LTSC", year) -> feature update it is based on (e.g. "21H2")
    windows_ltsc: dict[tuple[str, str, int], str] = field(default_factory=dict)


def _builds(rows: list[dict[str, Any]]) -> list[tuple[int, int, str, str]]:
    out = [(int(r["start"]), int(r.get("end", r["start"])), r["product"], r.get("channel", "")) for r in rows]
    return sorted(out, key=lambda b: b[0])


def tables() -> Tables:
    """Return the derived lookup tables (cached until :func:`reset`)."""
    return _current().tables


def check_layers(layers: list[dict[str, Any]]) -> None:
    """Raise ValueError unless ``layers`` merge into valid data files that the tables can be built from."""
    build_tables({name: merged(name, layers) for name in DATA_FILES})


def build_tables(data: dict[str, dict[str, Any]]) -> Tables:
    """Build the lookup tables from validated data files (``{file name: data}``)."""
    win = data["windows"]
    apple = data["apple"]
    linux = data["linux"]
    huawei = data["huawei"]
    vmware = data["vmware"]
    bsd = data["bsd"]

    client = _builds(win.get("client_builds", []))
    products = win.get("products", [])

    defaults: dict[str, tuple[int, int, str | None, str | None]] = {}
    for prod in products:
        if "nt" in prod:
            major, minor = _nt_key(prod["nt"])
            defaults[prod["name"]] = (major, minor, prod.get("build"), prod.get("kernel"))

    channels = frozenset(ch.lower() for _s, _e, prod, ch in client if ch and prod in ("Windows 10", "Windows 11"))
    product_channels: dict[str, dict[str, str]] = {}
    for _s, _e, prod, ch in [*client, *_builds(win.get("server_builds", []))]:
        if ch:
            product_channels.setdefault(prod, {})[ch.lower()] = ch

    darwin: dict[int, tuple[str, str, str]] = {}
    aliases: dict[str, str] = {}
    for row in sorted(apple.get("macos", []), key=lambda r: int(r["darwin"])):
        darwin[int(row["darwin"])] = ("macOS", str(row["version"]), row["codename"])
        for alias in [row["codename"].lower(), *row.get("aliases", [])]:
            aliases[alias] = f"macOS {row['version']}"

    distros: dict[str, dict[str, Any]] = {}
    for row in linux.get("distros", []):
        for distro_id in [row["id"], *row.get("ids", [])]:
            distros[distro_id] = row

    return Tables(
        windows_client_builds=client,
        windows_server_builds=_builds(win.get("server_builds", [])),
        windows_nt_client={_nt_key(k): v for k, v in win.get("nt_client", {}).items()},
        windows_nt_server={_nt_key(k): v for k, v in win.get("nt_server", {}).items()},
        windows_product_patterns=[(p["name"], tuple(p["aliases"])) for p in products if p.get("aliases")],
        windows_product_defaults=defaults,
        windows_cpe_products={p["name"].lower(): p["cpe"] for p in products if p.get("cpe")},
        windows_channels=channels,
        windows11_min_build=int(win.get("windows11_min_build", 22000)),
        windows_product_channels=product_channels,
        windows_ltsc={
            (r["product"], r["channel"].upper(), int(r["year"])): r["feature_update"] for r in win.get("ltsc", [])
        },
        macos_darwin=darwin,
        macos_aliases=aliases,
        distros=distros,
        distro_aliases=sorted(
            ((a.lower(), row) for row in linux.get("distros", []) for a in row.get("aliases", [])),
            key=lambda pair: len(pair[0]),
            reverse=True,
        ),
        kernel_tags=list(linux.get("kernel_tags", [])),
        huawei_series=tuple(
            sorted(
                ((r["prefix"], r["cpe"]) for r in huawei.get("series", [])),
                key=lambda pair: len(pair[0]),
                reverse=True,
            )
        ),
        huawei_firmware=frozenset(huawei.get("firmware", [])),
        esxi_builds={int(r["build"]): r for r in vmware.get("esxi_builds", [])},
        bsd_derivatives=tuple(_bsd_derivative(r) for r in bsd.get("derivatives", [])),
        bsd_derivative_ids={r["id"]: r for r in bsd.get("derivatives", [])},
    )


def reset() -> None:
    """Drop cached data so the next lookup re-reads files and override layers."""
    global _snapshot  # noqa: PLW0603
    with LOCK:
        _snapshot = None
