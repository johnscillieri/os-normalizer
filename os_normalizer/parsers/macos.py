"""macOS specific parsing logic (refactored)."""

import re
from typing import Any

from os_normalizer import datastore
from os_normalizer.constants import PRECISION_ORDER, PrecisionLevel
from os_normalizer.helpers import mark_inferred, update_confidence
from os_normalizer.models import OSData

# Regex patterns used only by the macOS parser
DARWIN_RE = re.compile(
    r"\bdarwin\b[^\d\n]*?(\d+)(?:\.(\d+))?(?:\.(\d+))?\b",
    re.IGNORECASE,
)
MACOS_VER_FALLBACK_RE = re.compile(r"\bmacos\s?(\d+)(?:\.(\d+))?", re.IGNORECASE)

# Darwin majors that map onto each macOS numbering scheme.
_FIRST_DARWIN = 5  # Mac OS X 10.1
_DARWIN_MACOS_11 = 20  # macOS 11 Big Sur: macOS = Darwin - 9
_DARWIN_MACOS_26 = 25  # macOS 26 Tahoe: year-based, macOS = Darwin + 1


def version_for_darwin(darwin_major: int) -> str | None:
    """Derive the macOS version for a Darwin kernel major version (None if before 10.1)."""
    if darwin_major >= _DARWIN_MACOS_26:
        return str(darwin_major + 1)
    if darwin_major >= _DARWIN_MACOS_11:
        return str(darwin_major - 9)
    if darwin_major >= _FIRST_DARWIN:
        return f"10.{darwin_major - 4}"
    return None


def parse_macos(text: str, data: dict[str, Any], p: OSData) -> OSData:  # noqa: ARG001 - shared parser signature (text, data, p)
    """Populate an OSData instance with macOS-specific details."""
    t = text
    tl = t.lower()

    # Base identity
    p.product = p.product or "macOS"
    p.vendor = p.vendor or "Apple"

    # 1) Alias-based version hints (e.g., "Sequoia" -> macOS 15)
    _apply_alias_hint(tl, p)

    # 2) Darwin kernel mapping to macOS version/codename
    _apply_darwin_mapping(t, p)

    # 3) Fallback: parse "macOS <ver>" from text
    _apply_version_fallback(t, p)

    # 4) Fallback: detect codename from text if still missing
    _apply_codename_fallback(tl, p)

    # Confidence boost based on precision
    update_confidence(p, p.precision)
    if p.evidence.get("_darwin_inferred"):
        mark_inferred(p, "version", p.evidence.pop("_darwin_inferred"))
    return p


def _apply_alias_hint(tl: str, p: OSData) -> None:
    for alias, normalized in datastore.tables().macos_aliases.items():
        if alias in tl:
            match normalized.split():
                case [_, major] if major.isdigit():
                    p.version_major = int(major)
                    p.precision = _max_precision(p.precision, PrecisionLevel.MAJOR)
                case _:
                    pass


def _apply_darwin_mapping(t: str, p: OSData) -> None:
    m = DARWIN_RE.search(t)
    if not m:
        return
    dmaj = int(m.group(1))
    p.kernel_name = "darwin"
    p.kernel_version = ".".join([g for g in m.groups() if g])

    darwin_map = datastore.tables().macos_darwin
    if dmaj in darwin_map:
        prod, ver, code = darwin_map[dmaj]
    else:
        ver, code, prod = version_for_darwin(dmaj), None, "macOS"
        if ver is None:
            return
        p.evidence["_darwin_inferred"] = f"Darwin {dmaj} is not in the Apple data file; macOS {ver} derived from it"
    if ver is not None:
        p.product = prod
        if ver.isdigit():
            p.version_major = int(ver)
            p.precision = _max_precision(p.precision, PrecisionLevel.MAJOR)
        else:
            x, y, *_ = ver.split(".")
            p.version_major = int(x)
            p.version_minor = int(y)
            p.precision = _max_precision(p.precision, PrecisionLevel.MINOR)
        if code:
            p.codename = code


def _apply_version_fallback(t: str, p: OSData) -> None:
    if p.version_major:
        return
    mm = MACOS_VER_FALLBACK_RE.search(t)
    if not mm:
        return
    p.version_major = int(mm.group(1))
    if mm.group(2):
        p.version_minor = int(mm.group(2))
        p.precision = _max_precision(p.precision, PrecisionLevel.MINOR)
    else:
        p.precision = _max_precision(p.precision, PrecisionLevel.MAJOR)


def _apply_codename_fallback(tl: str, p: OSData) -> None:
    if p.codename:
        return
    # Longest codename first so "Mountain Lion" / "High Sierra" aren't read as "Lion" / "Sierra".
    rows = sorted(datastore.tables().macos_darwin.values(), key=lambda r: len(r[2]), reverse=True)
    for _, ver, code in rows:
        if re.search(rf"\b{re.escape(code.lower())}\b", tl):
            p.codename = code
            # Provide at least major version from the map
            if isinstance(ver, str) and ver.isdigit():
                p.version_major = int(ver)
                p.precision = _max_precision(p.precision, PrecisionLevel.MAJOR)
            elif isinstance(ver, str) and "." in ver:
                x, *_ = ver.split(".")
                if x.isdigit():
                    p.version_major = int(x)
                    p.precision = _max_precision(p.precision, PrecisionLevel.MAJOR)
            break


def _max_precision(current: PrecisionLevel, new_label: PrecisionLevel) -> PrecisionLevel:
    if not isinstance(current, PrecisionLevel):
        current = PrecisionLevel(current)
    return new_label if PRECISION_ORDER.get(new_label, 0) > PRECISION_ORDER.get(current, 0) else current
