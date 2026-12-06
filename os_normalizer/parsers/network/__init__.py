"""Vendor-specific network OS parsers.

Each module exposes a vendor detection regex (or set) and a `parse_*`
function that mutates and returns an OSData instance.
"""

from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.models import OSData

from .cisco import (
    CISCO_IOS_RE,
    CISCO_IOS_XE_RE,
    CISCO_IOS_XR_RE,
    CISCO_NXOS_RE,
    parse_cisco,
)
from .fortinet import FORTI_RE, parse_fortinet
from .huawei import HUAWEI_RE, parse_huawei
from .juniper import JUNOS_RE, parse_juniper
from .netgear import NETGEAR_RE, parse_netgear

__all__ = [
    "CISCO_IOS_RE",
    "CISCO_IOS_XE_RE",
    "CISCO_IOS_XR_RE",
    "CISCO_NXOS_RE",
    "FORTI_RE",
    "HUAWEI_RE",
    "JUNOS_RE",
    "NETGEAR_RE",
    "parse_cisco",
    "parse_fortinet",
    "parse_huawei",
    "parse_juniper",
    "parse_netgear",
    "parse_network",
]


def parse_network(text: str, data: dict | None, p: OSData) -> OSData:  # noqa: ARG001 - shared parser signature (text, data, p)
    """Detect vendor and delegate to the correct parser."""
    tl = text.lower()
    if (
        "cisco" in tl
        or CISCO_IOS_XE_RE.search(text)
        or CISCO_IOS_XR_RE.search(text)
        or CISCO_IOS_RE.search(text)
        or CISCO_NXOS_RE.search(text)
    ):
        return parse_cisco(text, p)
    if JUNOS_RE.search(text):
        return parse_juniper(text, p)
    if FORTI_RE.search(text):
        return parse_fortinet(text, p)
    if HUAWEI_RE.search(text):
        return parse_huawei(text, p)
    if NETGEAR_RE.search(text):
        return parse_netgear(text, p)

    # Unknown network vendor; keep coarse
    p.vendor = p.vendor or "Unknown-Network"
    p.product = p.product or "Network OS"
    if not isinstance(p.family, OSFamily):
        p.family = OSFamily(p.family) if p.family in OSFamily._value2member_map_ else None
    p.family = p.family or OSFamily.NETWORK
    p.precision = PrecisionLevel.FAMILY
    return p
