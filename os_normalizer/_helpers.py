"""Utility functions shared across the OS fingerprinting package."""

import re
from collections.abc import Mapping
from typing import Any

from ._constants import ARCH_SYNONYMS, ARCHITECTURE_TOKENS, PrecisionLevel
from ._models import OSData

# Version number parts are read with at most this many digits ("\d{1,9}" in the parsers' regexes), and a
# part is never taken from inside a longer run of digits. A longer run is not a version: it gives no
# version part instead of int() raising on more than sys.get_int_max_str_digits() digits (#175).
MAX_VERSION_DIGITS = 9


def norm_arch(s: str | None) -> str | None:
    """Normalise an architecture string using ARCH_SYNONYMS."""
    if not s:
        return None
    a = s.strip().lower()
    return ARCH_SYNONYMS.get(a, a)


def parse_semver_like(text: str) -> tuple[int | None, int | None, int | None]:
    """Extract up to three integer components from a version-like string.

    Returns (major, minor, patch) where missing parts are None.
    """
    # Each part is 1-9 digits (see MAX_VERSION_DIGITS), and a part is never taken from inside a longer
    # run of digits, so an absurd number gives no version rather than int() raising or a piece of it.
    m = re.search(r"\b(?<!\d\.)(\d{1,9})(?:\.(\d{1,9}))?(?:\.(\d{1,9}))?\b", text)
    if not m:
        return None, None, None
    major = int(m.group(1))
    minor = int(m.group(2)) if m.group(2) else None
    patch = int(m.group(3)) if m.group(3) else None
    return major, minor, patch


def precision_from_parts(
    major: int | None,
    minor: int | None,
    patch: int | None,
    build: str | None,
) -> PrecisionLevel:
    """Derive a precision label from version components."""
    if build:
        return PrecisionLevel.BUILD
    if patch is not None:
        return PrecisionLevel.PATCH
    if minor is not None:
        return PrecisionLevel.MINOR
    if major is not None:
        return PrecisionLevel.MAJOR
    return PrecisionLevel.PRODUCT


# Regex for extracting an architecture token from free-form text
_ARCH_PATTERN = "|".join(sorted((re.escape(token) for token in ARCHITECTURE_TOKENS), key=len, reverse=True))
# ESXi's "OS Type: vmnix-x86" names the platform family, not a 32-bit CPU, so it isn't an arch.
ARCH_TEXT_RE = re.compile(rf"(?<!vmnix-)\b({_ARCH_PATTERN})\b", re.IGNORECASE)


def extract_arch_from_text(text: str) -> str | None:
    """Fallback architecture extraction from arbitrary text."""
    m = ARCH_TEXT_RE.search(text)
    if not m:
        return None
    raw = m.group(1).lower()
    return ARCH_SYNONYMS.get(raw, raw)


def split_id_like(value: str | list[Any] | tuple[Any, ...]) -> list[str]:
    """Split an ID_LIKE value into lower-case distro IDs, dropping empty ones.

    Accepts the file's space-separated string ("rhel fedora") or a list/tuple of IDs; each item is split
    the same way, so ``["rhel fedora"]`` and ``[" RHEL ", "", "Fedora"]`` both give ``["rhel", "fedora"]``.
    """
    items = [value] if isinstance(value, str) else value
    return [s.lower() for item in items for s in re.split(r"[\s,]+", str(item)) if s]


def parse_os_release(blob_text: str) -> dict[str, Any]:
    """Parse the contents of an /etc/os-release style file.

    Returns a dict with selected keys (ID, ID_LIKE, PRETTY_NAME, VERSION_ID, VERSION_CODENAME).
    """
    out: dict[str, Any] = {}
    for line in blob_text.splitlines():
        clean = line.strip()
        if not clean or clean.startswith("#") or "=" not in clean:
            continue
        k, v = clean.split("=", 1)
        k = k.strip().upper()
        if k == "ID_LIKE":
            out[k] = split_id_like(v.strip("\"'"))
        else:
            out[k] = v.strip("\"'")
    return out


# os-release keys that, at the top level of ``data``, mark the input as Linux and are read as os-release.
OS_RELEASE_KEYS = ("ID", "ID_LIKE", "PRETTY_NAME", "VERSION_ID", "VERSION_CODENAME")


def os_release_from_data(data: Mapping[str, Any]) -> dict[str, Any] | None:
    """Return the os-release keys found in ``data`` as a new dict (keys upper-cased), or None.

    ``data["os_release"]`` may be the file's text or a mapping of its keys; any other type is ignored.
    Without it, the os-release keys at the top level of ``data`` are used. ``data`` is never modified.
    """
    raw = data.get("os_release")
    osrel: dict[str, Any] = {}
    if isinstance(raw, str):
        osrel = parse_os_release(raw)
    elif isinstance(raw, Mapping):
        osrel = {str(k).upper(): v for k, v in raw.items()}
    if not osrel:
        osrel = {k: data[k] for k in OS_RELEASE_KEYS if k in data}
    like = osrel.get("ID_LIKE")
    if isinstance(like, (str, list, tuple)):  # a mapping can hold the file's space-separated form or a list
        osrel["ID_LIKE"] = split_id_like(like)
    return osrel or None


def apply_version_parts(p: OSData, numbers: list[str] | list[int], fields: int = 3) -> None:
    """Set version_major/minor/patch from the leading numbers, leaving fields with no number unchanged."""
    for name, value in zip(("version_major", "version_minor", "version_patch")[:fields], numbers, strict=False):
        setattr(p, name, int(value))


def update_confidence(p: OSData, precision: PrecisionLevel | str) -> None:
    """Boost confidence based on the determined precision level.

    The mapping mirrors the original ad-hoc values used throughout the monolithic file.
    """
    if isinstance(precision, PrecisionLevel):
        level = precision
    else:
        try:
            level = PrecisionLevel(str(precision))
        except ValueError:
            level = PrecisionLevel.UNKNOWN

    boost_map = {
        PrecisionLevel.BUILD: 0.85,
        PrecisionLevel.PATCH: 0.80,
        PrecisionLevel.MINOR: 0.75,
        PrecisionLevel.MAJOR: 0.70,
        PrecisionLevel.PRODUCT: 0.60,
    }
    p.confidence = max(p.confidence, boost_map.get(level, 0.5))


# Confidence ceiling for results inferred from rules rather than matched in the data tables.
INFERRED_CONFIDENCE_CAP = 0.65


def mark_inferred(p: OSData, field: str, reason: str) -> None:
    """Record that ``field`` was inferred (not found in the data tables) and cap confidence.

    Call after the parser's final confidence update.
    """
    inferred = p.evidence.setdefault("inferred", {})
    inferred[field] = reason
    p.confidence = min(p.confidence, INFERRED_CONFIDENCE_CAP)
