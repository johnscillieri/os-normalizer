"""Huawei VRP and YunShan OS parsing.

`display version` (and SNMP sysDescr, the same text on one line) looks like:

    Huawei Versatile Routing Platform Software
    VRP (R) software, Version 5.170 (S5720 V200R011C10SPC500)
    Copyright (C) 2000-2018 HUAWEI TECH Co., Ltd.
    HUAWEI S5720-28X-SI-AC Routing Switch uptime is 0 week, 0 day, 1 hour, 2 minutes

- `Version 5.170` is the VRP platform version, shared across product lines -> kernel_version.
- `V200R011C10SPC500` is the product software version (Version/Release/C build/service pack, optionally
  SPH hot patch and other suffixes) -> version_major/minor/patch = V/R/C, version_build = the full string.
  It's what Huawei advisories and NVD CPEs use.
- `S5720` is the model series; the `uptime is` line has the exact model -> hw_model.
- The system software file (`flash:/S5720-HI-V200R011C10SPC500.cc` in `display startup`) -> build_id. It is
  None when the text names no file: build_id is never a copy of version_build (#191).

Firewalls print `Huawei Versatile Security Platform Software` / `Software Version: USG6000V1 V500R001C20SPC300`.

YunShan OS, VRP's successor (V600R022 and later), uses the same layout with its own version where VRP's
platform version would be (product="YunShan OS", kernel_name="yunshan", kernel_version="1.25.0.1"):

    Huawei YunShan OS
    Version 1.25.0.1 (AR5700 V600R025C00SPC100)
    Copyright (C) 2021-2025 Huawei Technologies Co., Ltd.
    HUAWEI AR5710-S8T2X
"""

import re

from os_normalizer import _datastore as datastore
from os_normalizer._constants import OSFamily, PrecisionLevel
from os_normalizer._helpers import update_confidence
from os_normalizer._models import OSData

HUAWEI_RE = re.compile(r"\bhuawei\b|\bvrp\b|\byunshan\b|\bversatile (?:routing|security) platform\b", re.IGNORECASE)

# Product version: V200R011 plus any suffix (C10, SPC500, SPH017, SPCc00, PWE, T, B023, ...)
_VRP_VER = r"V\d{3}R\d{3}[A-Z0-9]*"
HUAWEI_VER_RE = re.compile(r"\b(V(\d{3})R(\d{3})(?!\d)([A-Z0-9]*))\b", re.IGNORECASE)
# Series and version together, after "(", "Software Version:" or "Version X.Y". Examples seen in real banners:
# Version 5.170 (S5720 V200R011C10SPC500) / Software Version: USG6000V1 V500R001C20SPC300 /
# Version 5.170 USG6500 V500R001C60SPC500 / Version 3.30 Eudemon 1000E V100R002C01SPC200 /
# (NetEngine 8000 V800R012C10SPC300) / (NE40E&80E V600R008C10SPC300) / Version 5.30(SVN5560V200R001C01)
# The series is matched lazily so a version glued to it (SVN5560V200R001C01) is split off.
HUAWEI_SERIES_VER_RE = re.compile(
    rf"(?:\(|\bSoftware Version\s*:|\bVersion\s+\d+(?:\.\d+)+)\s*\(?\s*"
    rf"([A-Z][\w&+-]*?(?: \d[\w&+-]*?)?)\s*({_VRP_VER})\b",
    re.IGNORECASE,
)
# "Patch Version: V200R005SPH005" (display version) or "Patch: V200R007C01SPH192" (some sysDescr)
HUAWEI_PATCH_RE = re.compile(rf"\bPatch(?:\s+Version)?\s*:\s*({_VRP_VER})\b", re.IGNORECASE)
# System software file in display startup / the boot menu (#191, #192): flash:/AR160E-V200R009C10SPC200.cc,
# CE12800-V100R002C00SPC200.cc, s5720hi-v200r011c10spc500.cc.
HUAWEI_IMAGE_RE = re.compile(rf"(?<![\w.-])([A-Z0-9][\w-]*?{_VRP_VER}\.cc)\b", re.IGNORECASE)
# VRP platform version: "VRP (R) software, Version 5.170", "VRP Software Version 5.20, Release 2207P02",
# "Versatile Routing Platform Software, Software Version 3.10, Release 2107"
HUAWEI_PLATFORM_RE = re.compile(
    r"\b(?:VRP|Versatile Routing Platform)\b"
    r"(?:(?!\b(?:VRP|Versatile Routing Platform)\b)[^\n])*?"  # stop at the next name (#176)
    r"\bVersion\s+(\d+(?:\.\d+)+)",
    re.IGNORECASE,
)
# YunShan OS version: "Huawei YunShan OS \r\nVersion 1.25.0.1 (AR5700 V600R025C00SPC100)"
YUNSHAN_RE = re.compile(r"\byunshan\b", re.IGNORECASE)
YUNSHAN_VERSION_RE = re.compile(
    r"\bYunShan(?:\s+OS)?\b[\s,]*(?:Software\b[\s,]*)?Version\s+(\d+(?:\.\d+)+)", re.IGNORECASE
)
# "HUAWEI S5720-28X-SI-AC Routing Switch uptime is ...": the model, before "uptime is" on the same line.
# A model is a letter, then letters/hyphens up to its first digit, then anything: one way to match it,
# so a long token can't backtrack quadratically (#176).
HUAWEI_UPTIME_MODEL_RE = re.compile(r"\bHUAWEI\s+([A-Z][A-Z-]*\d[A-Z0-9-]*)\b", re.IGNORECASE)
_UPTIME_RE = re.compile(r"\buptime\s+is\b", re.IGNORECASE)

# sysDescr often starts with the model:
# "S5720-56C-PWR-EI-AC\nHuawei Versatile ...", "Huawei AR1220 Huawei Versatile ...", "Quidway S9300\r\nHuawei ..."
HUAWEI_LEADING_MODEL_RE = re.compile(
    r"^\W*(?:(?:HUAWEI|Quidway)\s+)?([A-Z][A-Z+-]*\d[A-Z0-9+-]*)\s*,?\s*Huawei\s+Versatile", re.IGNORECASE
)
# ...or ends with it on its own line: "HUAWEICE12804", "HUAWEI NE05E-SQ", "HUAWEI NetEngine 8000 M8"
HUAWEI_TRAILING_MODEL_RE = re.compile(r"^HUAWEI\s*([A-Z][\w-]*(?: [\w-]+)*)$", re.IGNORECASE)

_C_RE = re.compile(r"^C(\d{1,9})(?!\d)", re.IGNORECASE)
_SPC_RE = re.compile(r"SPC[0-9A-Z]\d{2}", re.IGNORECASE)
_SPH_RE = re.compile(r"SPH\d+", re.IGNORECASE)


def _model_re() -> re.Pattern[str]:
    """Model regex built from the series prefixes in data/huawei.toml (S5720-28X-SI-AC, CE6857-48S6C, NE40E-X8A)."""
    prefixes = "|".join(re.escape(prefix) for prefix, _cpe in datastore.tables().huawei_series)
    return re.compile(rf"\b(?:{prefixes})\d{{2,5}}[A-Z0-9]*(?:-[A-Z0-9]+)*\b", re.IGNORECASE)


def parse_huawei(text: str, p: OSData) -> OSData:
    """Fill ``p`` from Huawei VRP or YunShan OS display version / sysDescr text."""
    yunshan = bool(YUNSHAN_RE.search(text))
    p.vendor = "Huawei"
    p.product = "YunShan OS" if yunshan else "VRP"
    p.family = p.family or OSFamily.NETWORK
    p.kernel_name = "yunshan" if yunshan else "vrp"

    patch = HUAWEI_PATCH_RE.search(text)
    if patch:
        p.evidence["patch"] = patch.group(1)
    body = HUAWEI_PATCH_RE.sub(" ", text)  # the patch version must not be taken as the product version

    series = None
    sv = HUAWEI_SERIES_VER_RE.search(body)
    if sv:
        series = sv.group(1)
        p.evidence["series"] = series
    vm = HUAWEI_VER_RE.search(sv.group(2) if sv else body)
    if vm:
        _parse_version(vm, p)

    platform = (YUNSHAN_VERSION_RE if yunshan else HUAWEI_PLATFORM_RE).search(text)
    if platform:
        p.kernel_version = platform.group(1)

    p.hw_model = _exact_model(text) or series
    if not p.hw_model:
        mdl = _model_re().search(body)
        if mdl:
            p.hw_model = mdl.group(0)

    # build_id is the system software file, not a copy of version_build (#191).
    if image := HUAWEI_IMAGE_RE.search(text):
        p.build_id = image.group(1)

    if p.precision == PrecisionLevel.UNKNOWN:
        p.precision = PrecisionLevel.PRODUCT
    update_confidence(p, p.precision)
    return p


def _uptime_model(text: str) -> str | None:
    """Return the first "HUAWEI <model>" that has "uptime is" after it on its line.

    Searched up to the line's last "uptime is" rather than with a lazy scan after every "HUAWEI",
    which is quadratic on a line that repeats it (#176).
    """
    for line in text.split("\n"):
        last = None
        for last in _UPTIME_RE.finditer(line):  # noqa: B007 - only the last match is needed
            pass
        if last and (m := HUAWEI_UPTIME_MODEL_RE.search(line, 0, last.start())):
            return m.group(1)
    return None


def _exact_model(text: str) -> str | None:
    """Return the device model from the uptime line, the start of a sysDescr, or its last line."""
    if model := _uptime_model(text):
        return model
    m = HUAWEI_LEADING_MODEL_RE.search(text)
    if m:
        return m.group(1)
    lines = [line.strip(' \t"') for line in text.strip(' \t\r\n"').splitlines()]
    if len(lines) > 1:
        m = HUAWEI_TRAILING_MODEL_RE.match(lines[-1])
        if m and any(ch.isdigit() for ch in m.group(1)) and "versatile" not in m.group(1).lower():
            return m.group(1)
        if _model_re().fullmatch(lines[-1]):  # a bare model on the last line: "ATN910B"
            return lines[-1]
    return None


def _parse_version(vm: re.Match[str], p: OSData) -> None:
    p.version_build = vm.group(1)
    p.version_major = int(vm.group(2))
    p.version_minor = int(vm.group(3))
    rest = vm.group(4)
    parts: dict[str, int | str] = {"v": p.version_major, "r": p.version_minor}

    c = _C_RE.match(rest)
    if c:
        p.version_patch = int(c.group(1))
        parts["c"] = p.version_patch
    spc = _SPC_RE.search(rest)
    if spc:
        parts["spc"] = spc.group(0)
    sph = _SPH_RE.search(rest)
    if sph:
        parts["sph"] = sph.group(0)
    p.evidence["vrp_version"] = parts

    tail = rest[c.end() :] if c else rest
    if tail:
        p.precision = PrecisionLevel.BUILD  # service pack, hot patch, or other build suffix
    elif c:
        p.precision = PrecisionLevel.PATCH
    else:
        p.precision = PrecisionLevel.MINOR
