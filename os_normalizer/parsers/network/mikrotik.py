r"""MikroTik RouterOS parsing.

Banners seen in live scan data (issue #43):

- SNMP sysDescr: ``RouterOS RB4011iGS+`` (board only), or on newer v7 ``RouterOS CCR1036-8G-2S+ 7.23.8 (long-term)``
- FTP: ``220 MikroTik FTP server (MikroTik 6.44.3) ready``, sometimes prefixed by the router identity
- Telnet: ``MikroTik v6.34.3 (stable)`` / ``MikroTik RouterOS 6.48.6 Login:``
- WebFig: ``<h1>RouterOS v6.48.6</h1>``; Shodan renders it as ``MikroTik RouterOS:\n  Version: 6.46.8``
- Winbox: the ``roteros`` package version, ``roteros.jg: 7.24.4`` / ``roteros.dll: 6.49.19``
- SSH ``SSH-2.0-ROSSSH``, PPTP/L2TP ``Vendor: MikroTik``: RouterOS, no version

Device output (from network-automation test captures, see the issue):

- ``/system resource print`` as CLI ``key: value`` lines (values sometimes quoted, Oxidized prefixes ``#``),
  API ``=key=value`` words, or REST JSON (pass the dict as ``data``): ``version: 7.13 (stable)``,
  ``board-name: RB5009UG+S+`` (or a marketing name: ``hEX PoE lite``), ``architecture-name: arm64``
- ``/system routerboard print``: ``model: RB750Gr3``. Its ``current-firmware``/``factory-firmware`` are the
  RouterBOOT bootloader (``3.41`` on a 6.48 device), not RouterOS, so they only go in evidence.
- ``/system package update print``: ``channel: stable``, ``installed-version: 7.10.1``
- ``/ip neighbor print detail`` (MNDP): ``version="7.15.1 (stable) 2024-06-07 12:49:11" board="RB450Gx4"``
- ``/export`` header: ``# 2024-07-31 09:33:47 by RouterOS 7.15.2`` / ``# model = RB5009UPr+S+``

Versions look like ``6.49.10``, ``7.15`` or a pre-release ``7.15rc2`` / ``7.0beta3``, optionally followed by the
release channel in parentheses (``stable``, ``long-term``, ``testing``, ``development``, ``bugfix``).

MikroTik SwOS (the switch OS, ``MikroTik SwOS`` / ``SwOS Lite``) is a different product and is kept apart.
"""

import json
import re
from collections.abc import Mapping
from typing import Any

from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.helpers import norm_arch, update_confidence
from os_normalizer.models import OSData

MIKROTIK_RE = re.compile(
    r"\bmikrotik\b|\brouteros\b|\bROSSSH\b|\broteros\.(?:jg|dll)\b"
    r"|^\s*routerboard\s*:\s*(?:yes|no)\b|\"routerboard\"\s*:\s*\"?(?:true|false|yes|no)\b",
    re.IGNORECASE | re.MULTILINE,
)
SWOS_RE = re.compile(r"\bSwOS\b(\s+Lite\b)?", re.IGNORECASE)

# 6.49.10 / 7.15 / 7.15rc2 / 7.0beta3, optionally followed by "(long-term)"
_VER = r"(?P<ver>\d+\.\d+(?:\.\d+)?)(?P<pre>(?:rc|beta|alpha)\d+)?"
_CHANNEL = r"(?:\s*\((?P<channel>[a-z][a-z -]*)\))?"
# The value of a "version" field: "7.13 (stable)", "v6.46.8", "7.15.1 (stable) 2024-06-07 12:49:11"
VERSION_VALUE_RE = re.compile(rf"^v?{_VER}(?![\w.]){_CHANNEL}", re.IGNORECASE)
MIKROTIK_VERSION_RES = (
    # Telnet / FTP / free text: "MikroTik v6.34.3 (stable)", "(MikroTik 6.44.3)", "MikroTik RouterOS 7.13"
    re.compile(rf"\bMikroTik\s+(?:RouterOS\s+)?v?{_VER}(?![\w.]){_CHANNEL}", re.IGNORECASE),
    # WebFig heading "RouterOS v6.48.6", /export header "by RouterOS 7.15.2"
    re.compile(rf"\bRouterOS\s+v?{_VER}(?![\w.]){_CHANNEL}", re.IGNORECASE),
    # Winbox package list: "roteros.jg: 7.24.4", "roteros.dll 6.49.19"
    re.compile(rf"\broteros\.(?:jg|dll):?\s+{_VER}(?![\w.])", re.IGNORECASE),
)
# SNMP sysDescr: "RouterOS <board>[ <version>[ (<channel>)]]"; board tokens all carry a digit or capital
_BOARD_WORD = r"[A-Za-z0-9+^&_-]*[A-Z0-9][A-Za-z0-9+^&_-]*"
SNMP_SYSDESCR_RE = re.compile(
    rf"^\s*RouterOS\s+(?P<board>{_BOARD_WORD}(?:\s+{_BOARD_WORD}){{0,3}}?)(?:\s+{_VER}{_CHANNEL})?\s*$"
)

_KEYS = (
    "installed-version",
    "version",
    "board-name",
    "board",
    "model",
    "architecture-name",
    "platform",
    "channel",
    "current-firmware",
    "factory-firmware",
    "upgrade-firmware",
    "factory-software",
    "firmware-type",
)
_KEY_ALT = "|".join(re.escape(k) for k in _KEYS)
# CLI print / Shodan summary / /export header: one "key: value" or "key = value" per line, maybe after "#"
_LINE_KV_RE = re.compile(
    rf"^[ \t#]*\"?(?P<key>{_KEY_ALT})\"?[ \t]*(?::|[ \t]=)[ \t]*(?P<val>[^\r\n]*)",
    re.IGNORECASE | re.MULTILINE,
)
# API words "=version=7.13 (stable)" and neighbor detail 'version="6.48.6 (long-term)" board="RB750UPr2"'
_WORD_KV_RE = re.compile(
    rf"(?:^|(?<=\s))=?(?P<key>{_KEY_ALT})=(?:\"(?P<q>[^\"\r\n]*)\"|(?P<u>[^\r\n]*?))(?=\s+=?[a-z][a-z0-9-]*=|\s*$)",
    re.IGNORECASE | re.MULTILINE,
)


def is_mikrotik_data(data: Mapping[str, Any] | None) -> bool:
    """Return True for a REST/API ``/system/resource`` or ``/system/routerboard`` dict."""
    if not data:
        return False
    if str(data.get("platform", "")).strip().lower() == "mikrotik":
        return True
    return "routerboard" in data and ("current-firmware" in data or "model" in data)


def parse_mikrotik(text: str, data: Mapping[str, Any] | None, p: OSData) -> OSData:
    """Fill ``p`` from a MikroTik RouterOS banner, sysDescr or ``/system`` print output."""
    p.vendor = "MikroTik"
    if not isinstance(p.family, OSFamily):
        p.family = OSFamily(p.family) if p.family in OSFamily._value2member_map_ else None
    p.family = p.family or OSFamily.NETWORK

    swos = SWOS_RE.search(text)
    if swos and not re.search(r"\brouteros\b", text, re.IGNORECASE):
        p.product = "SwOS Lite" if swos.group(1) else "SwOS"
        p.kernel_name = "swos"
        p.precision = PrecisionLevel.PRODUCT
        update_confidence(p, p.precision)
        return p

    p.product = "RouterOS"
    p.kernel_name = "routeros"

    fields = _key_values(text, data)

    vm = _find_version(text, fields)
    if vm:
        _apply_version(vm, p)
    if not p.channel and fields.get("channel"):
        p.channel = fields["channel"].lower()

    _apply_device_fields(text, fields, p)

    if p.precision == PrecisionLevel.UNKNOWN:
        p.precision = PrecisionLevel.PRODUCT
    update_confidence(p, p.precision)
    return p


def _apply_device_fields(text: str, fields: dict[str, str], p: OSData) -> None:
    """Model, board name, architecture and RouterBOOT firmware from print fields or an SNMP sysDescr."""
    snmp = SNMP_SYSDESCR_RE.match(text)
    board = fields.get("board-name") or fields.get("board")
    p.hw_model = fields.get("model") or board or (snmp.group("board") if snmp else None) or p.hw_model
    if board and board != p.hw_model:
        p.evidence["board_name"] = board  # marketing name next to the model code: "hEX" / RB750Gr3

    arch = fields.get("architecture-name")
    if arch:
        p.arch = norm_arch(arch)
    elif p.hw_model == "x86" and p.version_major is not None and p.version_major >= 7:  # noqa: PLR2004 - v7
        p.arch = "x86_64"  # the v7 "x86" platform is 64-bit only; v6 x86 was 32-bit (the text fallback says x86)
    for key in ("current-firmware", "factory-firmware", "upgrade-firmware", "firmware-type", "factory-software"):
        if fields.get(key):
            p.evidence[key.replace("-", "_")] = fields[key]


def _key_values(text: str, data: Mapping[str, Any] | None) -> dict[str, str]:
    """Known keys from print output in ``text`` and from a REST/API dict in ``data``; the first value wins."""
    sources: list[Mapping[str, Any]] = []
    if text.lstrip().startswith("{"):  # REST JSON passed as text
        try:
            loaded = json.loads(text)
        except ValueError:
            loaded = None
        if isinstance(loaded, dict):
            sources.append(loaded)
    if data:
        sources.append(data)

    out: dict[str, str] = {}
    for m in _LINE_KV_RE.finditer(text):
        _put(out, m.group("key"), m.group("val"))
    for m in _WORD_KV_RE.finditer(text):
        _put(out, m.group("key"), m.group("q") if m.group("q") is not None else m.group("u"))
    for src in sources:
        for key in _KEYS:
            value = src.get(key)
            if isinstance(value, str):
                _put(out, key, value)
    return out


def _put(out: dict[str, str], key: str, value: str | None) -> None:
    value = (value or "").strip().rstrip(",").strip().strip('"').strip()
    if value:
        out.setdefault(key.lower(), value)


def _find_version(text: str, fields: dict[str, str]) -> re.Match[str] | None:
    for key in ("version", "installed-version"):
        if fields.get(key):
            m = VERSION_VALUE_RE.match(fields[key])
            if m:
                return m
    for regex in MIKROTIK_VERSION_RES:
        m = regex.search(text)
        if m:
            return m
    snmp = SNMP_SYSDESCR_RE.match(text)
    if snmp and snmp.group("ver"):
        return snmp
    return None


def _apply_version(m: re.Match[str], p: OSData) -> None:
    ver, pre = m.group("ver"), m.group("pre")
    channel = m.groupdict().get("channel")
    parts = [int(x) for x in ver.split(".")]
    p.version_major, p.version_minor = parts[0], parts[1]
    p.version_patch = parts[2] if len(parts) > 2 else None  # noqa: PLR2004 - x.y.z
    p.evidence["version_raw"] = ver + (pre or "")
    if pre:
        p.evidence["prerelease"] = pre.lower()
    if channel:
        p.channel = channel.strip().lower()
    p.precision = PrecisionLevel.PATCH if p.version_patch is not None else PrecisionLevel.MINOR
