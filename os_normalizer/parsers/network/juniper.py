"""Juniper Junos parsing."""

import re

from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.helpers import apply_version_parts, update_confidence
from os_normalizer.models import OSData

JUNOS_RE = re.compile(r"\bjunos\b", re.IGNORECASE)
JUNOS_VER_RE = re.compile(r"\b(\d{1,2}\.\d{1,2}R\d+(?:-\w+\d+)?)\b", re.IGNORECASE)
JUNOS_PKG_RE = re.compile(r"\b(jinstall-[a-z0-9_.-]+\.tgz)\b", re.IGNORECASE)
# hw_model keeps the full model token as written, not just the series (#82): a family,
# its number with an optional letter (SRX550M), then up to three hyphenated suffixes
# (QFX5120-48Y-8C, EX2300-C-12P, EX4300-48T-AFI). Bare models (MX960, EX9208) match too.
JUNOS_MODEL_RE = re.compile(r"\b((?:EX|QFX|SRX|MX)\d{2,5}[A-Z]?(?:-[A-Z0-9]{1,4}){0,3})\b", re.IGNORECASE)


def parse_juniper(text: str, p: OSData) -> OSData:
    """Parse a Junos banner into p."""
    p.vendor = "Juniper"
    p.product = "Junos"
    if not isinstance(p.family, OSFamily):
        p.family = OSFamily(p.family) if p.family in OSFamily._value2member_map_ else None
    p.family = p.family or OSFamily.NETWORK
    p.kernel_name = "junos"

    vm = JUNOS_VER_RE.search(text)
    if vm:
        ver = vm.group(1)
        p.evidence["version_raw"] = ver
        nums = re.findall(r"\d+", ver)
        apply_version_parts(p, nums, fields=2)
        p.version_build = ver
        p.precision = PrecisionLevel.MINOR

    pkg = JUNOS_PKG_RE.search(text)
    if pkg:
        p.build_id = pkg.group(1)
        p.precision = PrecisionLevel.BUILD

    mdl = JUNOS_MODEL_RE.search(text)
    if mdl:
        p.hw_model = mdl.group(1)

    update_confidence(
        p,
        p.precision if p.precision in (PrecisionLevel.BUILD, PrecisionLevel.MINOR) else PrecisionLevel.MAJOR,
    )
    return p
