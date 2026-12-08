"""DD-WRT parsing: the third-party router firmware, often seen on Netgear boards (#147)."""

import re

from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.helpers import update_confidence
from os_normalizer.models import OSData

# Telnet banner: "DD-WRT v3.0-r44715 std (c) 2020 NewMedia-NET GmbH\r\nRelease: 11/03/20\r\nBoard: Netgear R7000".
DDWRT_RE = re.compile(r"\bDD-WRT\b", re.IGNORECASE)
DDWRT_VER_RE = re.compile(r"\bDD-WRT\s+v(\d+)\.(\d+)-r(\d+)", re.IGNORECASE)
DDWRT_BOARD_RE = re.compile(r"^\s*Board:\s*(\S[^\r\n]*?)\s*$", re.IGNORECASE | re.MULTILINE)


def parse_ddwrt(text: str, p: OSData) -> OSData:
    """Parse a DD-WRT banner into p. The board is the hardware, not the firmware's vendor."""
    p.vendor = "DD-WRT"
    p.product = "DD-WRT"
    if not isinstance(p.family, OSFamily):
        p.family = OSFamily(p.family) if p.family in OSFamily._value2member_map_ else None
    p.family = p.family or OSFamily.NETWORK
    p.precision = PrecisionLevel.PRODUCT

    vm = DDWRT_VER_RE.search(text)
    if vm:
        p.version_major = int(vm.group(1))
        p.version_minor = int(vm.group(2))
        # NVD versions DD-WRT by SVN revision (cpe:2.3:o:dd-wrt:dd-wrt:48599), so the revision is the build.
        p.version_build = f"r{vm.group(3)}"
        p.evidence["revision"] = vm.group(3)
        p.precision = PrecisionLevel.BUILD

    bm = DDWRT_BOARD_RE.search(text)
    if bm:
        board = bm.group(1)
        p.evidence["board"] = board
        # "Netgear R7000" gives R7000: the first word is the board's maker when more words follow.
        _maker, _, model = board.partition(" ")
        p.hw_model = model.strip() or board

    update_confidence(p, p.precision)
    return p
