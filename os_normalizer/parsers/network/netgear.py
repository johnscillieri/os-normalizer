"""Netgear firmware parsing."""

import re

from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.helpers import apply_version_parts, update_confidence
from os_normalizer.models import OSData

NETGEAR_RE = re.compile(r"\bnetgear\b", re.IGNORECASE)  # "firmware" alone names no vendor (#77)
NETGEAR_VER_RE = re.compile(r"\bV(\d+\.\d+\.\d+(?:\.\d+)?(?:_\d+\.\d+\.\d+)?)\b", re.IGNORECASE)
# Model token, kept as written (#83): a family prefix, digits, up to two suffix letters and an optional
# hardware revision (R7000, R7000P, R6400v2, RAX50, RAXE500, RS700S, RBK752, WNR2000v5). A one-letter
# prefix needs three or four digits. A token joined to other letters or digits is not a model, and
# serial-port names (RS232, RS422, RS485) are not RS models.
NETGEAR_MODEL_RE = re.compile(
    r"(?<![A-Za-z0-9])(?!RS(?:232|422|485)(?![A-Za-z0-9]))("
    r"(?:(?:RAXE|RAX|RBR|RBS|RBK|RBE|CBR|CAX|WNDR|WNR|WAC|WAX|LAX|LBR|EAX|RS|XR|MR|MK|EX)[0-9]{2,4}"
    r"|[RNCD][0-9]{3,4})"
    r"[A-Z]{0,2}(?:V[0-9]{1,2})?"
    r")(?![A-Za-z0-9])",
    re.IGNORECASE,
)


def parse_netgear(text: str, p: OSData) -> OSData:
    """Parse a NETGEAR firmware banner into p."""
    p.vendor = "Netgear"
    p.product = "Firmware"
    if not isinstance(p.family, OSFamily):
        p.family = OSFamily(p.family) if p.family in OSFamily._value2member_map_ else None
    p.family = p.family or OSFamily.NETWORK
    p.kernel_name = "firmware"

    vm = NETGEAR_VER_RE.search(text)
    if vm:
        v = vm.group(1)
        nums = re.findall(r"\d+", v)
        apply_version_parts(p, nums)
        p.version_build = v
        p.precision = (
            PrecisionLevel.PATCH
            if p.version_patch is not None
            else (PrecisionLevel.MINOR if p.version_minor is not None else PrecisionLevel.MAJOR)
        )

    # N300/N600 also name a Wi-Fi speed class ("N300 WiFi Router WNR2000"), so a model with any other
    # prefix wins over an N token.
    models = [m.group(1) for m in NETGEAR_MODEL_RE.finditer(text)]
    if models:
        p.hw_model = next((m for m in models if m[0] not in "Nn"), models[0])

    update_confidence(p, PrecisionLevel.MINOR if p.precision == PrecisionLevel.MAJOR else p.precision)
    return p
