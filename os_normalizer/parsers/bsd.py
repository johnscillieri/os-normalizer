"""BSD parsing: FreeBSD, OpenBSD and NetBSD, plus the derivatives and appliances listed in data/bsd.toml."""

import re
from typing import Any

from os_normalizer import datastore
from os_normalizer.constants import PrecisionLevel
from os_normalizer.helpers import (
    mark_inferred,
    parse_os_release,
    parse_semver_like,
    precision_from_parts,
    update_confidence,
)
from os_normalizer.models import OSData

# Letter-only boundaries so "NetBSD_Secure_Shell" (an SSH banner) still names NetBSD.
FREEBSD_RE = re.compile(r"(?<![a-z])freebsd(?![a-z])", re.IGNORECASE)
OPENBSD_RE = re.compile(r"(?<![a-z])openbsd(?![a-z])", re.IGNORECASE)
NETBSD_RE = re.compile(r"(?<![a-z])netbsd(?![a-z])", re.IGNORECASE)

# Variant name then release, as in "FreeBSD 14.1-RELEASE" or "NetBSD 9.3 (GENERIC)"
VARIANT_VERSION_RE = re.compile(
    r"(?<![a-z])(?:freebsd|openbsd|netbsd)\s+(\d+)(?:\.(\d+))?(?:\.(\d+))?",
    re.IGNORECASE,
)
# uname -a: "OpenBSD fw-01.example.org 7.5 GENERIC.MP#82 amd64" (sysname, hostname, release)
UNAME_VERSION_RE = re.compile(
    r"^(?:freebsd|openbsd|netbsd)\s+\S+\s+(\d+)\.(\d+)(?:\.(\d+))?(?=[-_\s(]|$)",
    re.IGNORECASE | re.MULTILINE,
)
# Last resort: a dotted release token on its own (not a bare integer, an IP address or part of a word)
DOTTED_VERSION_RE = re.compile(r"(?<![\w.])(\d+)\.(\d+)(?:\.(\d+))?(?![\w.]|\.\d)")
# Text that carries numbers which are not the OS release: SSH protocol and OpenSSH versions,
# and the date stamps FreeBSD and NetBSD append to their OpenSSH banners ("FreeBSD-20240104").
SSH_NOISE_RE = re.compile(
    r"\bSSH-\d+\.\d+-|\bOpenSSH_\S+|\bopenssh-portable-\S+|\b[\w.]+-(?:19|20)\d{6}\b",
    re.IGNORECASE,
)
# FreeBSD patch level: "14.1-RELEASE-p5", "12.4-RC2-p2"
PATCH_LEVEL_RE = re.compile(
    r"\d+\.\d+-(?:RELEASE|STABLE|ALPHA\d*|BETA\d*|RC\d*)-p(\d+)\b",
    re.IGNORECASE,
)
# Channel and patch level directly after an anchored release: "14.0-CURRENT", "11.2-RELEASE-p10", "10.0_STABLE"
RELEASE_SUFFIX_RE = re.compile(
    r"[-_\s](RELEASE|STABLE|CURRENT|ALPHA\d*|BETA\d*|RC\d*)\b(?:-p(\d+)\b)?",
    re.IGNORECASE,
)
BSD_CHANNEL_RE = re.compile(
    r"(?:[-_\s])(RELEASE|STABLE|CURRENT|RC\d*|BETA\d*|ALPHA\d*)\b",
    re.IGNORECASE,
)
# uname -a puts the hostname second ("FreeBSD pfsense 14.0-RELEASE ..."): a host named after an
# appliance must not be read as one.
UNAME_HOST_RE = re.compile(
    r"^(\s*(?:freebsd|openbsd|netbsd|dragonfly|midnightbsd)\s+)\S+\s+(?=v?\d+\.\d+)",
    re.IGNORECASE,
)
# A derivative's release right after its name, possibly past a hostname ("pfSense <host> 2.7.2-RELEASE")
# but never past a BSD name ("pfSense FreeBSD 14.0" gives no pfSense release):
# "OPNsense 24.10_7", "TrueNAS-13.0-U6.1", "MidnightBSD/4.1", "DragonFly v6.4.0-RELEASE", "stable/25.1-n2697",
# and git-describe development builds ("DragonFly v6.5.0.123.gabcdef-DEVELOPMENT").
DERIVATIVE_VERSION_RE = re.compile(
    r"[\s_/-]*(?:(?!(?:freebsd|openbsd|netbsd)\b)\S+\s+)?v?(\d+)\.(\d+)(?:\.(\d+))?(?=[-_\s(),;]|\.[a-z]|\.\d+\.g[0-9a-f]|$)",
    re.IGNORECASE,
)
# Channel and patch level after a derivative's release: "2.4.5-RELEASE-p1", "13.0-U6.1" (TrueNAS update)
DERIVATIVE_SUFFIX_RE = re.compile(
    r"(?:[-_\s](RELEASE|STABLE|CURRENT|DEVELOPMENT|ALPHA\d*|BETA\d*|RC\d*)\b)?(?:-(p\d+|U\d+(?:\.\d+)*)\b)?",
    re.IGNORECASE,
)
# GhostBSD names its FreeBSD base in the version: "26.1-R15.0p2" is GhostBSD 26.1 on FreeBSD 15.0-RELEASE-p2.
GHOSTBSD_BASE_RE = re.compile(r"-R(\d+\.\d+)(?:p(\d+))?\b")
BSD_VARIANTS = {
    "freebsd": "FreeBSD",
    "openbsd": "OpenBSD",
    "netbsd": "NetBSD",
}


def parse_bsd(text: str, data: dict[str, Any], p: OSData) -> OSData:
    """Populate an OSData instance with BSD-specific details."""
    osrel = _coerce_os_release(data.get("os_release")) if isinstance(data, dict) else None
    variant = _infer_variant(text, osrel)

    # Default shells before os-release enrichment
    canonical_name = BSD_VARIANTS.get(variant, "BSD")
    p.product = canonical_name
    p.vendor = canonical_name
    p.kernel_name = variant if variant else canonical_name.lower()

    # Prefer variant-anchored version pattern; fall back to generic semver
    x, y, z, suffix, anchored = _extract_version(text)
    p.version_major, p.version_minor, p.version_patch = x, y, z

    if suffix is not None:
        # The release follows the BSD name, so its own suffix is authoritative: an appliance banner
        # such as "pfSense 2.4.5-RELEASE-p1 pfSense FreeBSD 11.3-STABLE" carries a second, unrelated one.
        p.channel, p.version_build = suffix
    else:
        p.version_build = _extract_patch_level(text)
        p.channel = _extract_channel(text)

    # Apply os-release metadata (mirrors linux parser flow)
    if osrel:
        variant = _apply_os_release(osrel, p, variant)
        if not p.channel:
            p.channel = _extract_channel(osrel.get("VERSION"), osrel.get("PRETTY_NAME"))
        if not p.version_build:
            p.version_build = _extract_patch_level(str(osrel.get("VERSION") or ""), str(osrel.get("PRETTY_NAME") or ""))

    canonical_name = BSD_VARIANTS.get(variant, canonical_name)
    p.product = canonical_name
    p.vendor = canonical_name
    p.kernel_name = variant if variant else canonical_name.lower()

    derivative = match_derivative(text, osrel)
    inferred_from = None
    if derivative:
        inferred_from = _apply_derivative(p, derivative, base_anchored=anchored and variant is not None)

    if p.version_major is not None:
        p.precision = precision_from_parts(p.version_major, p.version_minor, p.version_patch, p.version_build)
    else:
        p.precision = PrecisionLevel.PRODUCT

    update_confidence(p, p.precision)
    if inferred_from:
        mark_inferred(p, "product", inferred_from)
    return p


# (bsd.toml row, text the match was made in, the match or None for os-release, inferred)
Derivative = tuple[dict[str, Any], str, re.Match[str] | None, bool]


def match_derivative(text: str, osrel: dict[str, Any] | None = None) -> Derivative | None:
    """Find a BSD derivative (data/bsd.toml) named in os-release or the text.

    os-release wins, then a name in the text, then an inferred pattern (a source branch name).
    """
    rows = datastore.tables().bsd_derivatives
    if osrel:
        ids = {str(osrel.get(k) or "").strip().lower() for k in ("ID", "NAME")}
        for d in rows:
            if d.row["id"] in ids or d.row["name"].lower() in ids:
                return d.row, text, None, False
    stripped = UNAME_HOST_RE.sub(r"\1", text)
    candidates = [d for d in rows if not any(x.search(stripped) for x in d.exclude)]
    for inferred, key in ((False, "match"), (True, "inferred")):
        for d in candidates:
            for pattern in getattr(d, key):
                m = pattern.search(stripped)
                if m:
                    return d.row, stripped, m, inferred
    return None


def _apply_derivative(p: OSData, derivative: Derivative, *, base_anchored: bool) -> str | None:
    """Name the derivative in product/vendor/version and move the base BSD release to kernel_version.

    Returns the reason when the derivative was only inferred, else None.
    """
    row, text, m, inferred = derivative
    base = (p.version_major, p.version_minor, p.version_patch, p.channel, p.version_build)
    # With os-release, the version fields hold the derivative's VERSION_ID, not the base BSD's release.
    own_base = base_anchored and m is not None and p.kernel_name == row["kernel"]
    kernel_version = _base_release(*base) if own_base else None

    version: tuple[int | None, int | None, int | None, str | None, str | None] = (None, None, None, None, None)
    if (row.get("version_from_base") and base_anchored) or m is None:
        # The base BSD's release, or os-release's VERSION_ID, which is the derivative's own release
        version = base
    if m is not None and (vm := DERIVATIVE_VERSION_RE.match(text, m.end())):
        major, minor, patch = (int(g) if g else None for g in vm.groups())
        sm = DERIVATIVE_SUFFIX_RE.match(text, vm.end())
        channel = sm.group(1).upper() if sm and sm.group(1) else None
        build = sm.group(2) if sm and sm.group(2) else None
        version = (major, minor, patch, channel, build.lower() if build and build[0] in "pP" else build)
        if kernel_version is None and (gm := GHOSTBSD_BASE_RE.match(text, vm.end())):
            kernel_version = f"{gm.group(1)}-RELEASE" + (f"-p{gm.group(2)}" if gm.group(2) else "")

    p.product = row["name"]
    p.vendor = row["vendor"]
    p.distro = row["id"]
    p.kernel_name = row["kernel"]
    p.kernel_version = kernel_version
    p.version_major, p.version_minor, p.version_patch, p.channel, p.version_build = version
    if inferred and m is not None:
        branch = text[m.start() :].split(maxsplit=1)[0]
        return f"{row['name']} source branch {branch!r}"
    return None


def _base_release(
    major: int | None, minor: int | None, patch: int | None, channel: str | None, build: str | None
) -> str | None:
    """Format the base BSD release as uname writes it: "14.0-CURRENT", "13.1-RELEASE-p9"."""
    if major is None:
        return None
    release = ".".join(str(x) for x in (major, minor, patch) if x is not None)
    return "-".join(x for x in (release, channel, build) if x)


def _coerce_os_release(obj: object) -> dict[str, Any] | None:
    if isinstance(obj, str):
        return parse_os_release(obj)
    if isinstance(obj, dict):
        return {str(k).upper(): v for k, v in obj.items()}
    return None


def _infer_variant(text: str, osrel: dict[str, Any] | None) -> str | None:
    variant = _variant_from_osrel(osrel)
    if variant:
        return variant

    tl = text.lower()
    if FREEBSD_RE.search(tl):
        return "freebsd"
    if OPENBSD_RE.search(tl):
        return "openbsd"
    if NETBSD_RE.search(tl):
        return "netbsd"
    return None


def _variant_from_osrel(osrel: dict[str, Any] | None) -> str | None:
    if not osrel:
        return None
    for key in ("ID", "NAME", "PRETTY_NAME"):
        val = osrel.get(key)
        variant = _variant_from_value(val)
        if variant:
            return variant
    return None


def _variant_from_value(value: object) -> str | None:
    if not value:
        return None
    text = str(value).lower()
    if "freebsd" in text:
        return "freebsd"
    if "openbsd" in text:
        return "openbsd"
    if "netbsd" in text:
        return "netbsd"
    return None


def _apply_os_release(osrel: dict[str, Any], p: OSData, variant: str | None) -> str | None:
    distro_id = osrel.get("ID")
    if distro_id:
        did = str(distro_id).lower()
        p.distro = did
        variant = variant or _variant_from_value(did)

    like = osrel.get("ID_LIKE")
    if like:
        if isinstance(like, list):
            p.like_distros = [str(item).lower() for item in like]
        else:
            p.like_distros = [str(like).lower()]

    pretty = osrel.get("PRETTY_NAME") or osrel.get("NAME")
    if pretty:
        p.pretty_name = str(pretty)
        if not p.codename:
            m = re.search(r"\(([^)]+)\)", str(pretty))
            if m:
                candidate = m.group(1).strip()
                if candidate:
                    p.codename = candidate.title()

    vcode = osrel.get("VERSION_CODENAME")
    if vcode:
        p.codename = str(vcode).title()

    # Version precedence: VERSION_ID > VERSION (captures suffixes like -RELEASE)
    if not _apply_version_id(osrel.get("VERSION_ID"), p):
        _apply_version_id(osrel.get("VERSION"), p)

    # os-release name hints might refine the variant
    name_hint = osrel.get("NAME") or osrel.get("PRETTY_NAME")
    return variant or _variant_from_value(name_hint)


def _apply_version_id(value: object, p: OSData) -> bool:
    if not value:
        return False
    major, minor, patch = parse_semver_like(str(value))
    updated = False
    if major is not None:
        p.version_major = major
        updated = True
    if minor is not None:
        p.version_minor = minor
        updated = True
    if patch is not None:
        p.version_patch = patch
        updated = True
    return updated


def _extract_version(
    text: str,
) -> tuple[int | None, int | None, int | None, tuple[str | None, str | None] | None, bool]:
    """Return (major, minor, patch, suffix, anchored).

    anchored is True when the release follows a BSD name (or sits in uname's release field) rather
    than being any dotted number. suffix is (channel, patch level) read right after an anchored
    release, or None when there is none and the caller should search the whole text.
    """
    text = SSH_NOISE_RE.sub(" ", text)
    for regex in (VARIANT_VERSION_RE, UNAME_VERSION_RE, DOTTED_VERSION_RE):
        m = regex.search(text)
        if m:
            major, minor, patch = (int(g) if g else None for g in m.groups())
            suffix = None
            if regex is not DOTTED_VERSION_RE:
                sm = RELEASE_SUFFIX_RE.match(text, m.end())
                if sm:
                    suffix = (sm.group(1).upper(), f"p{sm.group(2)}" if sm.group(2) else None)
            return major, minor, patch, suffix, regex is not DOTTED_VERSION_RE
    return None, None, None, None, False


def _extract_patch_level(*chunks: str) -> str | None:
    """FreeBSD "-pN" patch level as "pN"; the highest wins (freebsd-version -ku prints kernel and userland)."""
    levels = [int(m.group(1)) for chunk in chunks for m in PATCH_LEVEL_RE.finditer(chunk)]
    return f"p{max(levels)}" if levels else None


def _extract_channel(*chunks: object) -> str | None:
    for chunk in chunks:
        if not chunk:
            continue
        text = str(chunk)
        for m in BSD_CHANNEL_RE.finditer(text):
            if _channel_preceded_by_os(text, m.start()):
                continue
            return m.group(1).upper()
    return None


def _channel_preceded_by_os(text: str, idx: int) -> bool:
    """Ignore matches where the preceding token is the literal 'os' (e.g., 'os-release')."""
    pos = idx - 1
    letters: list[str] = []
    while pos >= 0 and text[pos].isalpha():
        letters.append(text[pos].lower())
        pos -= 1
    if not letters:
        return False
    prefix = "".join(reversed(letters))
    return prefix == "os"
