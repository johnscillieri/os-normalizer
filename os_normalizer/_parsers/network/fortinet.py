"""Fortinet FortiOS parsing."""

import re

from os_normalizer._constants import OSFamily, PrecisionLevel
from os_normalizer._helpers import apply_version_parts, update_confidence
from os_normalizer._models import OSData

FORTI_RE = re.compile(r"\bforti(os|gate)\b", re.IGNORECASE)
FORTI_VER_RE = re.compile(r"(?<![\w.])v?(\d{1,9}\.\d{1,9}(?:\.\d{1,9})?)\b", re.IGNORECASE)
FORTI_BUILD_RE = re.compile(r"\bbuild\s?(\d{3,5})\b", re.IGNORECASE)
# Firmware image file name (#192): FGT_60D-v5-build1183-FORTINET.out, FGT_101F-v7.6.0.F-build3401-FORTINET.out,
# FGT_600E-v7.2.10.M-build1706-FORTINET.out, FGT_VM64_AWS-v7.2.5.M-build1517-FORTINET.out, FWF_ for FortiWiFi.
FORTI_IMG_RE = re.compile(
    r"\b((?:FGT|FWF)_[A-Z0-9_]+-v\d{1,3}(?:\.\d{1,3}){0,2}(?:\.[A-Z])?-build\d{3,5}-FORTINET\.out)\b",
    re.IGNORECASE,
)
FORTI_MODEL_RE = re.compile(r"\b(FortiGate-?\d+[A-Z]?|FG-\d+[A-Z]?)\b", re.IGNORECASE)
# "(GA)", and on 7.x "(GA.M)"/"(GA.F)" (mature/feature release; the letter is dropped).
FORTI_CHANNEL_RE = re.compile(r"\((GA|Patch|Beta)(?:\.[A-Z])?\)", re.IGNORECASE)


def parse_fortinet(text: str, p: OSData) -> OSData:
    """Parse a FortiGate/FortiOS banner into p."""
    p.vendor = "Fortinet"
    p.product = "FortiOS"
    p.family = p.family or OSFamily.NETWORK
    p.kernel_name = "fortios"

    ver = FORTI_VER_RE.search(text)
    if ver:
        v = ver.group(1)
        nums = re.findall(r"\d+", v)
        apply_version_parts(p, nums)
        p.version_build = v
        p.precision = (
            PrecisionLevel.PATCH
            if p.version_patch is not None
            else (PrecisionLevel.MINOR if p.version_minor is not None else PrecisionLevel.MAJOR)
        )

    bld = FORTI_BUILD_RE.search(text)
    if bld and p.version_build:  # a build number alone is no version (#192: "+build.0523")
        p.version_build = (p.version_build or "") + f"+build.{bld.group(1)}"
        p.precision = PrecisionLevel.BUILD

    img = FORTI_IMG_RE.search(text)
    if img:
        p.build_id = img.group(1)
        p.precision = PrecisionLevel.BUILD

    mdl = FORTI_MODEL_RE.search(text)
    if mdl:
        p.hw_model = mdl.group(1).replace("FortiGate-", "FG-")

    ch = FORTI_CHANNEL_RE.search(text)
    if ch:
        p.channel = ch.group(1).upper()

    update_confidence(
        p,
        p.precision if p.precision in (PrecisionLevel.BUILD, PrecisionLevel.PATCH) else PrecisionLevel.MINOR,
    )
    return p
