"""TrueNAS on Linux: SCALE 22.02-24.10 and TrueNAS 25.04+ (#60).

Live SNMP sysDescr from Shodan, 2026-12-06 (text only; CPU models trimmed). The FreeBSD-based
TrueNAS CORE 12/13 is not Linux.
"""

import pytest

from os_normalizer import normalize_os
from tests.case_utils import safe_id

# Each row: input, then product, major, minor, patch, kernel_version and precision, then os_key.
TRUENAS_LINUX_CASES = [
    (
        "TrueNAS-25.10.8. Hardware: x86_64 Intel(R) Xeon(R) Silver 4210 CPU @ 2.20GHz. Software: Linux "
        "6.12.113-production+truenas (revision #1 SMP PREEMPT_DYNAMIC Tue Nov  3 20:40:38 UTC 2026)",
        ("TrueNAS", 25, 10, 8, "6.12.113-production+truenas", "patch"),
        "cpe:2.3:o:ixsystems:truenas:25.10.8:*:*:*:*:*:x64:*",
    ),
    (
        "TrueNAS-25.04.2.6. Hardware: x86_64 QEMU Virtual CPU version 2.5+. Software: Linux "
        "6.12.15-production+truenas (revision #1 SMP PREEMPT_DYNAMIC Wed Oct 29 14:40:06 UTC 2025)",
        ("TrueNAS", 25, 4, 2, "6.12.15-production+truenas", "patch"),
        "cpe:2.3:o:ixsystems:truenas:25.04.2:*:*:*:*:*:x64:*",
    ),
    (
        "TrueNAS-27.0.0-RC.1. Hardware: x86_64 Intel(R) Xeon(R) CPU E3-1235L v5 @ 2.00GHz. Software: Linux "
        "6.18.52-production+truenas (revision #1 SMP PREEMPT_DYNAMIC Mon Oct  5 15:57:16 UTC 2026)",
        ("TrueNAS", 27, 0, 0, "6.18.52-production+truenas", "patch"),
        "cpe:2.3:o:ixsystems:truenas:27.0.0:*:*:*:*:*:x64:*",
    ),
    (
        "TrueNAS-SCALE-24.10.2. Hardware: x86_64 Intel(R) Xeon(R) Silver 4314 CPU @ 2.40GHz. Software: Linux "
        "6.6.44-production+truenas (revision #1 SMP PREEMPT_DYNAMIC Tue Jan 28 03:14:06 UTC 2025)",
        ("TrueNAS SCALE", 24, 10, 2, "6.6.44-production+truenas", "patch"),
        "cpe:2.3:o:ixsystems:truenas_scale:24.10.2:*:*:*:*:*:x64:*",
    ),
    (
        "TrueNAS-SCALE-22.02.4. Hardware: x86_64 QEMU Virtual CPU version 2.5+. Software: Linux "
        "5.10.142+truenas (revision #1 SMP Mon Sep 26 18:20:46 UTC 2022)",
        ("TrueNAS SCALE", 22, 2, 4, "5.10.142+truenas", "patch"),
        "cpe:2.3:o:ixsystems:truenas_scale:22.02.4:*:*:*:*:*:x64:*",
    ),
    # Without "Linux" in the text, a Linux-era release still names it
    (
        "TrueNAS-SCALE-24.10.2",
        ("TrueNAS SCALE", 24, 10, 2, None, "patch"),
        "cpe:2.3:o:ixsystems:truenas_scale:24.10.2:*:*:*:*:*:*:*",
    ),
    (
        "TrueNAS-25.10.1",
        ("TrueNAS", 25, 10, 1, None, "patch"),
        "cpe:2.3:o:ixsystems:truenas:25.10.1:*:*:*:*:*:*:*",
    ),
    # Redis INFO "os:" line: only the kernel's +truenas tag names it
    (
        "Linux 6.12.15-production+truenas x86_64",
        ("TrueNAS", None, None, None, "6.12.15-production+truenas", "family"),
        "cpe:2.3:o:ixsystems:truenas:*:*:*:*:*:*:x64:*",
    ),
]


@pytest.mark.parametrize(
    ("text", "fields", "os_key"),
    [pytest.param(*c, id=f"truenas_{i:02d}_{safe_id(c[0])}") for i, c in enumerate(TRUENAS_LINUX_CASES)],
)
def test_truenas_on_linux(text, fields, os_key):
    product, major, minor, patch, kernel_version, precision = fields
    r = normalize_os(text)
    assert r.family == "linux"
    assert (r.product, r.vendor) == (product, "iXsystems")
    assert (r.version_major, r.version_minor, r.version_patch) == (major, minor, patch)
    assert r.kernel_version == kernel_version
    assert r.precision == precision
    assert r.os_key == os_key


def test_truenas_core_banner_is_bsd_not_linux():
    """TrueNAS CORE 12/13 is FreeBSD, even in a live sysDescr banner.

    The plain "TrueNAS-13.0-U6.1" form is covered with full identity and CPE in test_bsd.py.
    """
    r = normalize_os(
        "TrueNAS-13.0-U6.4 (5021f909d2). Hardware: amd64 QEMU Virtual CPU version 2.5+ running at 3491 MHz."
        " Software: FreeBSD 13.1-RELEASE-p9 (revision 199506)"
    )
    assert r.family == "bsd"
    assert (r.product, r.vendor) == ("TrueNAS", "iXsystems")
    assert (r.version_major, r.version_minor) == (13, 0)


def test_bare_truenas_name_has_no_family():
    """A bare "TrueNAS" could be CORE (FreeBSD) or SCALE (Linux), so neither family is chosen."""
    assert normalize_os("TrueNAS").family is None
