"""Juniper Junos, Junos OS Evolved and ScreenOS parsing."""

import re

from os_normalizer._constants import OSFamily, PrecisionLevel
from os_normalizer._helpers import update_confidence
from os_normalizer._models import OSData

# Juniper detection: Junos text, the J-Web login page title, and ScreenOS / NetScreen banners.
JUNOS_RE = re.compile(r"\bjunos\b|juniper web device manager|\bnetscreen\b|\bscreenos\b", re.IGNORECASE)
SCREENOS_RE = re.compile(r"\bnetscreen\b|\bscreenos\b", re.IGNORECASE)
JWEB_RE = re.compile(r"juniper web device manager", re.IGNORECASE)

# One pattern for every Junos release shape seen in sysDescr, JUNOScript and `show version`:
#   17.4R2.4, 21.4R3-S3.4, 15.1R7-S13       (release, service release, build number)
#   15.1X49-D170.4, 12.1X44-D40.2            (X trains: the train joins the version, D is the update)
#   24.2R2-S4.2-EVO                          (Junos OS Evolved)
#   15.1F6, 18.1B1                           (feature and beta releases)
JUNOS_VER_RE = re.compile(
    r"\b(?P<maj>\d{1,2})\.(?P<min>\d{1,2})"
    r"(?:(?P<train>X\d{2,3})-?)?"
    r"(?P<rel>[RDFB]\d+(?:-S\d+)?)"
    r"(?:\.(?P<build>\d+))?"
    r"(?P<evo>-EVO)?(?![\w/]|\.\d)",  # not "21.4R3/junos" in a JUNOScript namespace
    re.IGNORECASE,
)
# Install package file name (#192): jinstall-9.2R1.8-domestic-signed.tgz,
# jinstall-host-qfx-5e-x86-64-20.4R3-secure-signed.tgz, junos-install-mx-x86-64-17.3R3.10.tgz
# (Junos on FreeBSD 10+), junos-srxsme-..., junos-evo-install-...iso.
JUNOS_PKG_RE = re.compile(r"\b((?:jinstall|junos)-[a-z0-9_.-]+\.(?:tgz|iso))\b", re.IGNORECASE)
# hw_model keeps the full model token as written, not just the series (#82): a family and its
# number, an optional letter suffix (SRX550M, SRX100B, SRX210HE2), then up to three hyphenated
# suffixes (QFX5120-48Y-8C, EX2300-C-12P, SRX380-POE-AC). J-series (J6350) has no letters after the
# number. Virtual platforms (vMX, vSRX, vQFX) have no number and keep their case as written.
JUNOS_MODEL_RE = re.compile(
    r"\b("
    r"(?:(?:EX|QFX|SRX|MX|PTX|ACX|NFX)\d{2,5}[A-Z]{0,2}\d?|J\d{4})(?:-[A-Z0-9]{1,4}){0,3}"
    r"|v(?:SRX|MX|QFX)\d?"
    r")\b",
    re.IGNORECASE,
)
# ACX7000 routers run only Junos OS Evolved. PTX10k is not listed: PTX10002-60C runs Junos OS, and
# PTX10008 shipped with Junos OS before Evolved, so the model alone doesn't decide it.
EVO_ONLY_MODEL_RE = re.compile(r"^ACX7\d{3}", re.IGNORECASE)

# ScreenOS: "ScreenOS 6.3.0r12", "Software Version: 6.3.0r12.0" (get system). NVD: screenos:6.3.0:r12.
SCREENOS_VER_RE = re.compile(
    r"(?:screenos|software version:?)\s*(?P<ver>\d{1,9}\.\d{1,9}\.\d{1,9})(?!\d)(?P<rel>r\d+)?(?:\.\d+)?", re.IGNORECASE
)

# ScreenOS hardware: NetScreen-5GT, NetScreen-ISG2000, SSG5, SSG-140, ISG1000.
SCREENOS_MODEL_RE = re.compile(r"\b(NetScreen-[A-Z0-9]+(?:-[A-Z0-9]+)?|SSG-?\d+[A-Z]*|ISG-?\d+)\b", re.IGNORECASE)


def parse_juniper(text: str, p: OSData) -> OSData:
    """Parse a Junos, Junos OS Evolved or ScreenOS banner into p."""
    p.vendor = "Juniper"
    p.family = p.family or OSFamily.NETWORK

    if SCREENOS_RE.search(text) and not re.search(r"\bjunos\b", text, re.IGNORECASE):
        return _parse_screenos(text, p)

    p.product = "Junos"
    p.kernel_name = "junos"

    vm = JUNOS_VER_RE.search(text)
    if vm:
        _apply_junos_release(vm, p)
    elif JWEB_RE.search(text):
        p.precision = PrecisionLevel.PRODUCT

    pkg = JUNOS_PKG_RE.search(text)
    if pkg:
        p.build_id = pkg.group(1)
        # A package name is a build beyond the version, so only "build" precision when there's a version.
        if p.version_major is not None:
            p.precision = PrecisionLevel.BUILD

    mdl = JUNOS_MODEL_RE.search(text)
    if mdl:
        p.hw_model = mdl.group(1)
        if EVO_ONLY_MODEL_RE.match(p.hw_model):
            p.product = "Junos OS Evolved"

    if p.precision == PrecisionLevel.UNKNOWN:
        p.precision = PrecisionLevel.PRODUCT
    update_confidence(p, p.precision)
    return p


def _apply_junos_release(vm: re.Match[str], p: OSData) -> None:
    """Set version fields from a Junos release match.

    The version is major.minor; the release level goes in evidence for the CPE update field
    (NVD: junos:21.4:r3-s3, junos:15.1x49:d170). version_build keeps the release as written.
    """
    ver = vm.group(0)
    p.evidence["version_raw"] = ver
    p.version_major = int(vm.group("maj"))
    p.version_minor = int(vm.group("min"))
    p.version_build = ver
    p.evidence["release"] = vm.group("rel").upper()
    if vm.group("train"):
        p.evidence["train"] = vm.group("train").upper()
    if vm.group("evo"):
        p.product = "Junos OS Evolved"
    p.precision = PrecisionLevel.BUILD if vm.group("build") else PrecisionLevel.PATCH


def _parse_screenos(text: str, p: OSData) -> OSData:
    """ScreenOS (NetScreen / SSG firewalls). The SSH banner ("SSH-2.0-NetScreen") has no version."""
    p.product = "ScreenOS"
    p.kernel_name = "screenos"
    p.precision = PrecisionLevel.PRODUCT
    vm = SCREENOS_VER_RE.search(text)
    if vm:
        p.evidence["version_raw"] = vm.group(0)
        p.version_major, p.version_minor, p.version_patch = (int(x) for x in vm.group("ver").split("."))
        if vm.group("rel"):
            p.version_build = f"{vm.group('ver')}{vm.group('rel').lower()}"
            p.evidence["release"] = vm.group("rel").lower()
        p.precision = PrecisionLevel.BUILD if vm.group("rel") else PrecisionLevel.PATCH
    mdl = SCREENOS_MODEL_RE.search(text)
    if mdl:
        p.hw_model = mdl.group(1)
    update_confidence(p, p.precision)
    return p
