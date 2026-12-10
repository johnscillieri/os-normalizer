"""Mobile device specific parsing logic."""

import re
from collections.abc import Mapping
from typing import Any

from os_normalizer._constants import OSFamily, PrecisionLevel
from os_normalizer._helpers import (
    precision_from_parts,
    update_confidence,
)
from os_normalizer._models import OSData

# Version right after the platform name; iOS user agents use underscores ("OS 17_4_1").
IOS_VERSION_RE = re.compile(
    r"\b(?:iphone os|cpu os|ipados|ios)[ /-]?(\d{1,9})(?:[._](\d{1,9}))?(?:[._](\d{1,9}))?\b", re.IGNORECASE
)
# "iOS"/"iPadOS" as whole words: the substring "ios" is in "FortiOS", "Nagios", "scenarios", "radios".
IOS_WORD_RE = re.compile(r"\b(?:ios|ipados)\b", re.IGNORECASE)
ANDROID_VERSION_RE = re.compile(r"\bandroid[ /-]?(\d{1,9})(?:\.(\d{1,9}))?(?:\.(\d{1,9}))?\b", re.IGNORECASE)
HARMONYOS_VERSION_RE = re.compile(
    r"\bharmonyos[ /-]?(\d{1,9})(?:\.(\d{1,9}))?(?:\.(\d{1,9}))?(?:\.(\d{1,9}))?\b", re.IGNORECASE
)


def _platform_version(regex: re.Pattern[str], text: str) -> tuple[int | None, int | None, int | None] | None:
    m = regex.search(text)
    if not m:
        return None
    major, minor, patch = (int(g) if g is not None else None for g in m.groups())
    return major, minor, patch


def parse_mobile(text: str, data: Mapping[str, Any], p: OSData) -> OSData:  # noqa: ARG001 - shared parser signature (text, data, p)
    """Populate an OSData instance with mobile device-specific details."""
    t = text.lower()

    # Detect if it's HarmonyOS before other mobile platforms to avoid vendor overlaps
    if OSFamily.HARMONYOS.value in t:
        p.product = "HarmonyOS"
        p.vendor = "Huawei"
        m = HARMONYOS_VERSION_RE.search(text)
        if m:
            p.version_major = int(m.group(1))
            p.version_minor = int(m.group(2)) if m.group(2) else None
            p.version_patch = int(m.group(3)) if m.group(3) else None
            p.version_build = m.group(4) if m.group(4) else None
    # Detect if it's iOS or Android
    elif p.family == OSFamily.IOS or IOS_WORD_RE.search(t):
        p.product = "iOS/iPadOS"
        p.vendor = "Apple"
        version = _platform_version(IOS_VERSION_RE, text)
        if version:
            p.version_major, p.version_minor, p.version_patch = version
    elif OSFamily.ANDROID.value in t:
        p.product = "Android"
        p.vendor = "Google"
        version = _platform_version(ANDROID_VERSION_RE, text)
        if version:
            p.version_major, p.version_minor, p.version_patch = version
    else:
        # Default for unknown mobile OS
        p.product = "Mobile OS"
        p.vendor = None

    # Versions are read only right after the platform name. When that version is missing or
    # malformed it stays unknown: falling back to the first number anywhere would turn "Mozilla/5.0"
    # or a browser version into the OS version (issue #76).

    p.precision = (
        precision_from_parts(p.version_major, p.version_minor, p.version_patch, p.version_build)
        if p.version_major is not None
        else PrecisionLevel.PRODUCT
    )

    # Boost confidence based on precision
    update_confidence(p, p.precision)

    return p
