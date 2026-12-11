"""VMware ESXi specific parsing logic.

Formats handled (see tests/test_esxi.py for a real sample of each):

- product strings: SNMP sysDescr (``VMware ESXi 7.0.3 build-20036589 VMware, Inc. x86_64``),
  ``vmware -v``/``-vl`` (second line ``VMware ESXi 7.0 Update 3``), the SOAP ``/sdk``
  ``AboutInfo`` (``<fullName>``, ``<version>``, ``<build>``) and Shodan's rendering of it
  (``Full Name:``/``FullName:`` lines and an ``Alternate Names:`` block);
- ``esxcli system version get`` (``Build: Releasebuild-20036589``, ``Update: 3``);
- ``uname -a`` (``VMkernel host 7.0.3 #1 SMP Release build-20036589 ...``);
- older names: ``VMware ESX Server 3i`` (ESXi 3.5) and classic ``VMware ESX 4.1.0``.

The release level (``Update 3c``, ``GA``, ``8.0b``) goes in ``release``. An exact level also goes in
``evidence["release"]``, which feeds the CPE update field. In order of preference, it comes from:

1. the ``Alternate Names`` list, which names the installed image;
2. a lettered ``vmware -vl`` line (``VMware ESXi 7.0 Update 3d``);
3. the build number, looked up in ``data/vmware.toml`` (``build-20036589`` is 7.0 Update 3f), which
   also gives the 5.x/6.x patch bulletin (``evidence["bulletin"]``).

``vmware -vl`` and esxcli usually give only the update number (a 7.0 Update 3g host prints
``Update 3``). That sets ``release`` alone, since it can't tell Update 3 from 3g.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from os_normalizer import _datastore as datastore
from os_normalizer._constants import PrecisionLevel
from os_normalizer._helpers import parse_semver_like, precision_from_parts, update_confidence

if TYPE_CHECKING:
    from collections.abc import Mapping

    from os_normalizer._models import OSData

# "VMware ESXi 7.0.3 build-20036589", "VMware ESX 4.1.0 build-348481", "VMware ESX Server 3i 3.5.0 build-207095",
# ESXi 9's "VMware ESXi 9.1.0.0200.25557999" (version, patch level, build), and a release level before the
# build: "VMware ESXi 8.0 Update 2 build-22380479", "VMware ESXi 7.0 Update 3 (build-20036589)" (#194).
ESXI_PRODUCT_RE = re.compile(
    r"VMware\s+(ESXi|ESX\s+Server\s+3i|ESX)\s+(\d+\.\d+(?:\.\d+)?)"
    r"(?:\.(\d{1,4})\.(\d{6,9})\b|\.\d+)?"
    r"(?:\s+(?:Update\s*\d+[a-z]?|GA)\b)?"
    r"(?:\s+\(?\s*build\s*[-#]?(\d{1,9})(?!\d))?",
    re.IGNORECASE,
)
# uname -a: "VMkernel host 7.0.3 #1 SMP Release build-20036589 ..." ("#1" is not the build). The
# "VMkernel host" prefix is optional: some tools print the output without it.
VMKERNEL_RE = re.compile(
    r"(?:VMkernel\s+\S+\s+)?(?<!\d)(\d+\.\d+\.\d+)\s+#(\d{1,9})\s+SMP\b(?:\s+Release\s+build-(\d{1,9})(?!\d))?",
    re.IGNORECASE,
)
# key: value lines (esxcli, PowerCLI "Build : x", Shodan's summary) and SOAP AboutInfo elements.
_FIELD = r"(?:^[ \t]*{name}[ \t]*[:=][ \t]*|<{name}>)"
VERSION_LINE_RE = re.compile(_FIELD.format(name="Version") + r"(\d+(?:\.\d+){1,3})", re.IGNORECASE | re.MULTILINE)
BUILD_LINE_RE = re.compile(
    _FIELD.format(name="Build") + r"(?:Releasebuild-|build-)?(\d{1,9})(?!\d)", re.IGNORECASE | re.MULTILINE
)
UPDATE_LINE_RE = re.compile(_FIELD.format(name="Update") + r"(\d+)\s*$", re.IGNORECASE | re.MULTILINE)
PATCH_LINE_RE = re.compile(_FIELD.format(name="Patch") + r"(\d+)\s*$", re.IGNORECASE | re.MULTILINE)
API_VERSION_RE = re.compile(
    r"(?:^[ \t]*API[ \t]*Version[ \t]*:[ \t]*|<apiVersion>)([\w.]+)", re.IGNORECASE | re.MULTILINE
)
# vmware -vl second line: "VMware ESXi 7.0 Update 3", "VMware ESXi 6.7.0 Update 3", "VMware ESXi 8.0 GA".
RELEASE_LINE_RE = re.compile(r"VMware\s+ESXi?\s+\d+\.\d+(?:\.\d+)?\s+(Update\s*\d+[a-z]?|GA)\b(?!\S)", re.IGNORECASE)
# Shodan's Alternate Names block: one release name per indented line.
ALT_NAMES_RE = re.compile(r"^[ \t]*Alternate\s*Names:[ \t]*\n((?:[ \t]+\S.*(?:\n|$))+)", re.IGNORECASE | re.MULTILINE)
# Update levels such as ESXi 6.0 U3e, ESXi 7.0 Update 3c, ESXi 6.7 P01 (Update 3b), ESXi 6.5 U2 GA
_ALT_UPDATE_RE = re.compile(r"\b(?:Update\s*|U)(\d+)([a-z]?)\b", re.IGNORECASE)
# "ESXi 6.0 GA", "ESXi 5.1.0 GA"
_ALT_GA_RE = re.compile(r"^ESXi?(?:/ESX)?\s+\d+\.\d+(?:\.\d+)?\s+GA$", re.IGNORECASE)
# Lettered patch releases: "ESXi 8.0b", "ESXi 6.0.0b", "ESXi 5.1.0a"
_ALT_LETTER_RE = re.compile(r"^ESXi?\s+(\d+\.\d+(?:\.\d+)?)([a-z])$", re.IGNORECASE)
# Patch bulletin: "ESXi600-201803001", "ESXi 670-202011002"
_ALT_BULLETIN_RE = re.compile(r"^ESXi\s?(\d{3}-\d{9})$", re.IGNORECASE)


def _release_from_alternate_names(names: list[str]) -> tuple[str | None, str | None]:
    """Return (release level, patch bulletin) from Shodan's Alternate Names lines."""
    release: str | None = None
    bulletin: str | None = None
    for name in names:
        if m := _ALT_BULLETIN_RE.match(name):
            bulletin = bulletin or f"ESXi{m.group(1)}"
        elif m := _ALT_UPDATE_RE.search(name):
            release = release or f"Update {m.group(1)}{m.group(2).lower()}"
        elif _ALT_GA_RE.match(name):
            release = release or "GA"
        elif m := _ALT_LETTER_RE.match(name):
            release = release or f"{m.group(1)}{m.group(2).lower()}"
    return release, bulletin


def _build_row(build: str | None, version: str | None) -> dict[str, Any] | None:
    """Return the data/vmware.toml row for a build, unless the banner's version names another line."""
    if not build or not build.isdigit():
        return None
    row = datastore.tables().esxi_builds.get(int(build))
    if row is None or not version:
        return row
    line = str(row.get("version", ""))
    return row if version == line or version.startswith(f"{line}.") else None


def parse_esxi(  # noqa: C901, PLR0912, PLR0915 - one step per banner field
    text: str,
    data: Mapping[str, Any],  # noqa: ARG001 - shared parser signature (text, data, p)
    p: OSData,
) -> OSData:
    """Populate an OSData instance with ESXi-specific details."""
    p.vendor = p.vendor or "VMware"
    p.kernel_name = "vmkernel"

    version: str | None = None
    build: str | None = None
    product = "VMware ESXi"

    version_line = VERSION_LINE_RE.search(text)
    build_line = BUILD_LINE_RE.search(text)
    if version_line:
        version = version_line.group(1)
    if build_line:
        build = build_line.group(1)

    prod_match = ESXI_PRODUCT_RE.search(text)
    if prod_match:
        name = prod_match.group(1).lower()
        if name == "esx":
            # Classic ESX (with a Linux service console) ended at 4.1; NVD lists it as vmware:esx.
            product = "VMware ESX"
        version = version or prod_match.group(2)
        build = build or prod_match.group(5) or prod_match.group(4)
        if prod_match.group(3):
            p.evidence["patch_level"] = prod_match.group(3)

    kernel_match = VMKERNEL_RE.search(text)
    if kernel_match:
        version = version or kernel_match.group(1)
        build = build or kernel_match.group(3)

    p.product = p.product or product

    # Release level: exact from Alternate Names, otherwise the update number from vmware -vl / esxcli.
    release: str | None = None
    alt = ALT_NAMES_RE.search(text)
    if alt:
        names = [line.strip() for line in alt.group(1).splitlines() if line.strip()]
        exact, bulletin = _release_from_alternate_names(names)
        if exact:
            release = exact
            p.evidence["release"] = exact
        if bulletin:
            p.evidence["bulletin"] = bulletin
    line_level: str | None = None
    if rel := RELEASE_LINE_RE.search(text):
        upd_num = re.match(r"(?i)update\s*(\d+)([a-z]?)", rel.group(1))
        line_level = f"Update {upd_num.group(1)}{upd_num.group(2).lower()}" if upd_num else "GA"
        if release is None and upd_num and upd_num.group(2):
            # "Update 3d" names the exact release; a bare "Update 3" or "GA" may be any patch on it.
            release = line_level
            p.evidence["release"] = line_level
    # The table lists ESXi builds; NVD has no update levels for classic ESX (vmware:esx:4.1:*).
    if product == "VMware ESXi" and (row := _build_row(build, version)) is not None:
        p.evidence["release_name"] = row["name"]
        if release is None and row.get("release"):
            release = row["release"]
            p.evidence["release"] = release
        if row.get("bulletin") and "bulletin" not in p.evidence:
            p.evidence["bulletin"] = row["bulletin"]
        release = release or row.get("level")
    release = release or line_level
    if release is None and (upd := UPDATE_LINE_RE.search(text)):
        release = f"Update {upd.group(1)}" if upd.group(1) != "0" else "GA"
    if release:
        p.release = release

    if patch := PATCH_LINE_RE.search(text):
        p.evidence["patch"] = patch.group(1)
    if api := API_VERSION_RE.search(text):
        p.evidence["api_version"] = api.group(1)

    if build:
        p.version_build = build

    if version:
        p.kernel_version = version
        major, minor, patch_num = parse_semver_like(version)
        if major is not None:
            p.version_major = major
        if minor is not None:
            p.version_minor = minor
        if patch_num is not None:
            p.version_patch = patch_num
        p.precision = precision_from_parts(p.version_major, p.version_minor, p.version_patch, p.version_build)
    else:
        p.precision = PrecisionLevel.PRODUCT

    update_confidence(p, p.precision)
    return p
