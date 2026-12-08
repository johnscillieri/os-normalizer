"""Vendor-specific network OS parsers.

Each module exposes a vendor detection regex (or set) and a `parse_*`
function that mutates and returns an OSData instance.
"""

from collections.abc import Mapping
from typing import Any

from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.models import OSData

from .cisco import (
    CISCO_IOS_RE,
    CISCO_IOS_XE_RE,
    CISCO_IOS_XR_RE,
    CISCO_NXOS_RE,
    is_cisco_asa,
    parse_cisco,
)
from .ddwrt import DDWRT_RE, parse_ddwrt
from .fortinet import FORTI_RE, parse_fortinet
from .huawei import HUAWEI_RE, parse_huawei
from .juniper import JUNOS_RE, parse_juniper
from .mikrotik import MIKROTIK_RE, is_mikrotik_data, parse_mikrotik
from .netgear import NETGEAR_RE, is_netgear_text, parse_netgear
from .paloalto import PANOS_RE, is_panos_text, parse_paloalto

__all__ = [
    "CISCO_IOS_RE",
    "CISCO_IOS_XE_RE",
    "CISCO_IOS_XR_RE",
    "CISCO_NXOS_RE",
    "DDWRT_RE",
    "FORTI_RE",
    "HUAWEI_RE",
    "JUNOS_RE",
    "MIKROTIK_RE",
    "NETGEAR_RE",
    "PANOS_RE",
    "is_cisco_asa",
    "is_mikrotik_data",
    "is_netgear_text",
    "is_panos_text",
    "parse_cisco",
    "parse_ddwrt",
    "parse_fortinet",
    "parse_huawei",
    "parse_juniper",
    "parse_mikrotik",
    "parse_netgear",
    "parse_network",
    "parse_paloalto",
]


def parse_network(text: str, data: Mapping[str, Any] | None, p: OSData) -> OSData:  # noqa: PLR0911 - one return per vendor
    """Detect vendor and delegate to the correct parser."""
    # MikroTik first: its print output has "current-firmware", which the Netgear check would claim.
    if MIKROTIK_RE.search(text) or is_mikrotik_data(data):
        return parse_mikrotik(text, data, p)
    # PAN-OS before Cisco/Netgear: "show system info" has keys both could misread.
    if is_panos_text(text):
        return parse_paloalto(text, p)
    tl = text.lower()
    if (
        "cisco" in tl
        or CISCO_IOS_XE_RE.search(text)
        or CISCO_IOS_XR_RE.search(text)
        or CISCO_IOS_RE.search(text)
        or CISCO_NXOS_RE.search(text)
        or is_cisco_asa(text)
    ):
        return parse_cisco(text, p)
    if JUNOS_RE.search(text):
        return parse_juniper(text, p)
    if FORTI_RE.search(text):
        return parse_fortinet(text, p)
    if HUAWEI_RE.search(text):
        return parse_huawei(text, p)
    # DD-WRT before Netgear: its banner names the board ("Board: Netgear R7000"), not the firmware.
    if DDWRT_RE.search(text):
        return parse_ddwrt(text, p)
    if is_netgear_text(text):
        return parse_netgear(text, p)

    # Unknown network vendor; keep coarse
    p.vendor = p.vendor or "Unknown-Network"
    p.product = p.product or "Network OS"
    if not isinstance(p.family, OSFamily):
        p.family = OSFamily(p.family) if p.family in OSFamily._value2member_map_ else None
    p.family = p.family or OSFamily.NETWORK
    p.precision = PrecisionLevel.FAMILY
    return p
