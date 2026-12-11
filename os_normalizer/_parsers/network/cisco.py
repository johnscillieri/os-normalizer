"""Cisco network OS parsing (IOS, IOS XE, IOS XR, NX-OS, ASA)."""

import re

from os_normalizer._constants import CISCO_TRAIN_NAMES, OSFamily, PrecisionLevel
from os_normalizer._helpers import apply_version_parts, update_confidence
from os_normalizer._models import OSData

# Detection and parsing regex
CISCO_IOS_XE_RE = re.compile(r"(ios[\s-]?xe)", re.IGNORECASE)
# "IOS XR", "IOS-XR", "IOS XRv 9000"
CISCO_IOS_XR_RE = re.compile(r"\bios[\s-]?xrv?\b", re.IGNORECASE)
CISCO_IOS_RE = re.compile(r"\bios\b(?![\s-]?x[er])", re.IGNORECASE)
CISCO_NXOS_RE = re.compile(r"\bnx-?os\b|\bNexus Operating System\b", re.IGNORECASE)
# A version number part: at most 9 digits, never part of a longer run (an absurd number gives no version).
_N = r"(?<!\d)\d{1,9}(?!\d)"
# "Version 12.4(25d)", "15.0(2)", "15.2(4)M7", "7.0(3)I7(5a)", "16.9.4". Parentheses match only as a
# closed group, so the version keeps its ")" but not one that closes surrounding text, and a "."
# must be followed by a letter or digit, so a sentence-ending "." is left out.
CISCO_VERSION_RE = re.compile(
    rf"\bVersion\s+({_N}\.(?:[a-zA-Z]|{_N}|\.(?=[0-9a-zA-Z])|\((?:[a-zA-Z.]|{_N})*\))+)"
    rf"|\bnxos\.({_N}\.{_N}(?:\.{_N}|\({_N}\)))",
    re.IGNORECASE,
)
# IOS XR: "Version 6.1.4[Default]", "Version 7.3.2 LNT", "Version 5.3.3.CSCvd12345", "Version 24.3.2"
IOS_XR_VERSION_RE = re.compile(
    rf"\bVersion\s+({_N}(?:\.{_N}){{1,3}})((?:\[[^\]\r\n]*\]|\.CSC[a-z]{{2}}\d+)*)(?:\s+(LNT)\b)?",
    re.IGNORECASE,
)
# Platform, only where an XR banner puts it (anything else in parentheses, e.g. HTTP headers, is ignored):
# in parentheses right after "IOS XR Software" (Cisco ASR9K Series / NCS-5500), in parentheses on the
# line after the version (NCS-5002), after a comma following the version (ASR9001), or XRv 9000.
IOS_XR_PLATFORM_RES = (
    re.compile(r"\bIOS[\s-]?XR\s+Software\s*\(\s*([A-Za-z][\w -]*?)\s*\)", re.IGNORECASE),
    re.compile(r"\bVersion\s+\d[\w.\[\]]*[ \t]*\r?\n[ \t]*\(\s*([A-Za-z][\w -]*?)\s*\)"),
    re.compile(r"\bVersion\s+\d[\d.]*(?:\[[^\]]*\])?,\s*([A-Za-z][\w-]*\d[\w-]*)"),
    re.compile(r"\bIOS[\s-]?(XRv[\s-]?\d+)\b", re.IGNORECASE),
)
# ASA: SNMP sysDescr "Cisco Adaptive Security Appliance Version 9.6(4)3", a "Cisco ASA" banner/MOTD,
# or the WebVPN portal, whose cookies (webvpnlogin, webvpn_portal) are often the only signal.
CISCO_ASA_RE = re.compile(r"\bAdaptive Security Appliance\b|\bCisco ASA\b", re.IGNORECASE)
ASA_WEBVPN_RE = re.compile(r"^Set-Cookie:\s*webvpn(?:login|_portal)=", re.IGNORECASE | re.MULTILINE)
# FTD runs ASA code and can mention an ASA version, but it is a different product.
CISCO_FTD_RE = re.compile(r"\bFirepower Threat Defense\b", re.IGNORECASE)
# "Version 9.16(4)19", interim "Version 9.12(4.37)", AnyConnect "Version: 9.3(1)", dotted "Version 9.20.2"
ASA_VERSION_RE = re.compile(
    rf"\bVersion:?\s+({_N}\.{_N}(?:\({_N}(?:\.{_N})?\)\d{{0,9}}|(?:\.{_N}){{1,2}})?)(?![\w.(])",
    re.IGNORECASE,
)
# Image file name: c2960-lanbasek9-mz.150-2.SE11.bin, cat9k_iosxe.17.03.04a.SPA.bin, nxos.9.3.10.bin,
# asa9-16-1-smp-k8.bin and ASA's asa9-16-3-23-lfbff-k8.SPA (#192). IOS XE install mode boots
# packages.conf, which isn't an image, so it gives none.
CISCO_IMAGE_RE = re.compile(r"(?<![a-z0-9_.-])[.-]*([a-z0-9][a-z0-9_.-]+\.(?:bin|spa))\b", re.IGNORECASE)
CISCO_MODEL_RE = re.compile(
    r"\b(N9K-[A-Z0-9-]+|C\d{3,4}[\w-]+|ASR\d{3,4}[\w-]*|ISR\d{3,4}[\w/-]*|Catalyst\s?\d{3,4}[\w-]*)\b",
    re.IGNORECASE,
)
CISCO_EDITION_RE = re.compile(
    r"\b(universalk9|ipbase|adv(ip)?services|metroipaccess|securityk9|datak9)\b",
    re.IGNORECASE,
)


def parse_cisco(text: str, p: OSData) -> OSData:  # noqa: C901, PLR0912 - one branch per Cisco OS and banner field
    """Parse a Cisco IOS, IOS XE, IOS XR, or NX-OS banner into p."""
    p.vendor = "Cisco"
    p.family = p.family or OSFamily.NETWORK

    # Detect product line (IOS XR before IOS: "IOS XR" contains "IOS")
    if CISCO_IOS_XR_RE.search(text):
        return _parse_ios_xr(text, p)
    if is_cisco_asa(text):
        return _parse_asa(text, p)
    if CISCO_IOS_XE_RE.search(text):
        p.product, p.kernel_name = "IOS XE", "ios-xe"
    elif CISCO_NXOS_RE.search(text):
        p.product, p.kernel_name = "NX-OS", "nx-os"
    elif CISCO_IOS_RE.search(text):
        p.product, p.kernel_name = "IOS", "ios"
    else:
        p.product = p.product or "Cisco OS"

    # Version (Version X or nxos.X from text)
    vm = CISCO_VERSION_RE.search(text)
    if vm:
        ver = vm.group(1) or vm.group(2)
        if ver:
            p.evidence["version_raw"] = ver
            apply_version_parts(p, re.findall(r"\d+", ver))
            p.version_build = ver
            p.precision = (
                PrecisionLevel.PATCH
                if p.version_patch is not None
                else (PrecisionLevel.MINOR if p.version_minor is not None else PrecisionLevel.MAJOR)
            )

    # Image filename
    img = CISCO_IMAGE_RE.search(text)
    if img:
        p.build_id = img.group(1)
        # An image name is a build beyond the version, so only "build" precision when there's a version.
        if p.version_major is not None:
            p.precision = PrecisionLevel.BUILD

    # If NX-OS and only got version via filename, parse nxos.A.B.C.bin
    if not p.version_major and p.build_id:
        m = re.search(r"nxos\.(\d{1,9})\.(\d{1,9})\.(\d{1,9})(?!\d)", p.build_id, re.IGNORECASE)
        if m:
            p.version_major = int(m.group(1))
            p.version_minor = int(m.group(2))
            p.version_patch = int(m.group(3))
            p.version_build = f"{p.version_major}.{p.version_minor}.{p.version_patch}"
            p.precision = PrecisionLevel.PATCH

    # Model
    mm = CISCO_MODEL_RE.search(text)
    if mm:
        p.hw_model = mm.group(1)

    # Feature-set edition, such as universalk9 or ipbase
    fl = CISCO_EDITION_RE.search(text)
    if fl:
        p.edition = fl.group(1).lower()

    # Train codename
    tl = text.lower()
    for train in CISCO_TRAIN_NAMES:
        if train.lower() in tl:
            p.codename = train
            break

    # Boost confidence based on precision
    update_confidence(
        p,
        p.precision if p.precision in (PrecisionLevel.BUILD, PrecisionLevel.PATCH) else PrecisionLevel.MINOR,
    )
    return p


def is_cisco_asa(text: str) -> bool:
    """Return True for Cisco ASA text: sysDescr, a "Cisco ASA" banner, or the WebVPN portal cookies."""
    return bool((CISCO_ASA_RE.search(text) or ASA_WEBVPN_RE.search(text)) and not CISCO_FTD_RE.search(text))


def _parse_asa(text: str, p: OSData) -> OSData:
    p.product, p.kernel_name = "ASA", "asa"
    p.precision = PrecisionLevel.PRODUCT

    vm = ASA_VERSION_RE.search(text)
    if vm:
        ver = vm.group(1)
        nums = re.findall(r"\d+", ver)
        p.evidence["version_raw"] = ver
        apply_version_parts(p, nums)
        p.version_build = ver
        # 9.16(4)19 and 9.12(4.37) carry a fourth number (maintenance or interim build).
        p.precision = (PrecisionLevel.BUILD, PrecisionLevel.PATCH, PrecisionLevel.MINOR)[min(max(4 - len(nums), 0), 2)]

    if img := CISCO_IMAGE_RE.search(text):
        p.build_id = img.group(1)

    update_confidence(p, p.precision)
    return p


def _xr_platform(text: str) -> str | None:
    """Platform/model from an IOS XR banner, e.g. "ASR9K", "NCS-5500", "ASR9001"."""
    for rx in IOS_XR_PLATFORM_RES:
        m = rx.search(text)
        if m:
            plat = re.sub(r"^Cisco\s+|\s+Series$", "", m.group(1).strip(), flags=re.IGNORECASE)
            if plat:
                return plat
    return None


def _parse_ios_xr(text: str, p: OSData) -> OSData:
    p.product, p.kernel_name = "IOS XR", "ios-xr"

    vm = IOS_XR_VERSION_RE.search(text)
    if vm:
        ver, suffix, lnt = vm.groups()
        train = re.search(r"\[([^\]]*)\]", suffix)
        smu = re.findall(r"CSC[a-z]{2}\d+", suffix, re.IGNORECASE)
        p.evidence["version_raw"] = vm.group(0).split(None, 1)[1]
        nums = [int(n) for n in ver.split(".")]
        p.version_major = nums[0]
        p.version_minor = nums[1]
        p.version_patch = nums[2] if len(nums) > 2 else None  # noqa: PLR2004
        p.version_build = ver
        p.precision = PrecisionLevel.PATCH if p.version_patch is not None else PrecisionLevel.MINOR
        if train:
            p.evidence["train"] = train.group(1)
        if smu:
            p.evidence["smu"] = smu
        if lnt:
            p.evidence["variant"] = "LNT"

    plat = _xr_platform(text)
    if plat:
        p.hw_model = plat
        p.evidence["platform"] = plat

    update_confidence(p, p.precision if p.precision == PrecisionLevel.PATCH else PrecisionLevel.MINOR)
    return p
