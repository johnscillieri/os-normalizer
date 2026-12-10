"""Version numbers are at most 9 digits, and a longer run of digits is never a version (issue #175).

Python's int() refuses strings over sys.get_int_max_str_digits() (4300) digits, so a banner with a
very long number made normalize_os raise. Each version part is now read with a bounded quantifier
(MAX_VERSION_DIGITS), and never from inside a longer run: a 10-digit run gives no version part rather
than its first or last 9 digits.
"""

import sys

import pytest

from os_normalizer import normalize_os
from os_normalizer._helpers import MAX_VERSION_DIGITS, parse_semver_like

NINE = "7" * 9
TEN = "7" * 10
HUGE = "7" * 5000
N9 = int(NINE)

# (text template, data template, version parts with a 9-digit run, version parts with a 10-digit run)
CASES = [
    ("Windows NT {}.0", None, (N9, 0, None), (None, None, None)),
    ("Ubuntu {}.04", None, (N9, 4, None), (None, None, None)),
    ("macOS {}.1", None, (N9, 1, None), (None, None, None)),
    ("FreeBSD {}.1-RELEASE", None, (N9, 1, None), (None, None, None)),
    ("pfSense {}.1", None, (N9, 1, None), (None, None, None)),
    ("Android {}", None, (N9, None, None), (None, None, None)),
    ("iPhone OS {}_1", None, (N9, 1, None), (None, None, None)),
    ("HarmonyOS {}.0", None, (N9, 0, None), (None, None, None)),
    ("Cisco IOS Software, Version {}.2(4)M7", None, (N9, 2, 4), (None, None, None)),
    ("Cisco IOS XR Software (Cisco ASR9K Series),  Version {}.1.4[Default]", None, (N9, 1, 4), (None, None, None)),
    ("Cisco Adaptive Security Appliance Version {}.16(4)19", None, (N9, 16, 4), (None, None, None)),
    ("FortiOS v{}.2.3", None, (N9, 2, 3), (None, None, None)),
    ("MikroTik RouterOS {}.1", None, (N9, 1, None), (None, None, None)),
    ("VMware ESXi {}.0.0 build-1", None, (N9, 0, 0), (None, None, None)),
    ("DD-WRT v{}.0-r44715 std", None, (N9, 0, None), (None, None, None)),
    ("NETGEAR Firmware V{}.0.9.88 R7000", None, (N9, 0, 9), (None, None, None)),
    ("ScreenOS {}.3.0r12", None, (N9, 3, 0), (None, None, None)),
    (
        "GS724Tv4 ProSafe 24-port Gigabit Ethernet Smart Switch, {}.3.1.19, B1.0.0.4",
        None,
        (N9, 3, 1),
        (None, None, None),
    ),
    ("NETGEAR ReadyNAS OS {}.10.8", None, (N9, 10, 8), (None, None, None)),
    ("ReadyNAS OS 6.{}.8", None, (6, N9, 8), (None, None, None)),
    # The build is not a version part, so only the build is dropped.
    ("VMware ESXi 8.0.1 build-{}", None, (8, 0, 1), (8, 0, 1)),
    # SunOS 5.11 is Solaris 11 whatever the second release field says, so only that field is dropped.
    ("SunOS host 5.11 {}.4.0 i86pc", None, (N9, 4, 0), (11, None, None)),
    # The C part of a VRP release is the patch.
    (
        "Huawei Versatile Routing Platform Software VRP (R) software, Version 5.170 (S5720 V200R011C{})",
        None,
        (200, 11, N9),
        (200, 11, None),
    ),
    ("", {"ID": "ubuntu", "VERSION_ID": "{}"}, (N9, None, None), (None, None, None)),
    ("", {"platform": "MikroTik", "version": "{}.1"}, (N9, 1, None), (None, None, None)),
]


def _run(text: str, data: dict[str, str] | None, digits: str):
    filled = {k: v.format(digits) for k, v in data.items()} if data else None
    return normalize_os(text.format(digits), filled)


def _parts(r) -> tuple[int | None, int | None, int | None]:
    return r.version_major, r.version_minor, r.version_patch


def test_bound_is_nine_digits():
    assert MAX_VERSION_DIGITS == 9
    assert len(NINE) == MAX_VERSION_DIGITS
    assert len(HUGE) > sys.get_int_max_str_digits()


@pytest.mark.parametrize(("text", "data", "at_bound", "_over"), CASES)
def test_nine_digit_part_is_read(text, data, at_bound, _over):
    assert _parts(_run(text, data, NINE)) == at_bound


@pytest.mark.parametrize(("text", "data", "_at", "over_bound"), CASES)
def test_ten_digit_part_is_not_a_version(text, data, _at, over_bound):
    # Not the run's first or last 9 digits either.
    assert _parts(_run(text, data, TEN)) == over_bound


@pytest.mark.parametrize(("text", "data", "_at", "over_bound"), CASES)
def test_huge_part_does_not_raise(text, data, _at, over_bound):
    assert _parts(_run(text, data, HUGE)) == over_bound


def test_darwin_kernel_version_bound():
    # Darwin 777777777 is past the Apple data, so version_for_darwin derives the macOS major from it.
    r = normalize_os(f"Darwin Kernel Version {NINE}.0.0")
    assert (r.kernel_version, r.version_major) == (f"{NINE}.0.0", N9 + 1)
    for digits in (TEN, HUGE):
        r = normalize_os(f"Darwin Kernel Version {digits}.0.0")
        assert (r.kernel_version, r.version_major) == (None, None)


def test_esxi_build_bound():
    assert normalize_os(f"VMkernel esx 7.0.3 #1 SMP Release build-{NINE}").version_build == NINE
    for digits in (TEN, HUGE):
        r = normalize_os(f"VMkernel esx 7.0.3 #1 SMP Release build-{digits}")
        assert (r.version_major, r.version_minor, r.version_patch, r.version_build) == (7, 0, 3, None)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (f"{NINE}.2.3", (N9, 2, 3)),
        (f"{TEN}.2.3", (None, None, None)),
        (f"1.{TEN}", (1, None, None)),
        (f"1.2.{TEN}", (1, 2, None)),
        (f"{HUGE}.1", (None, None, None)),
    ],
)
def test_parse_semver_like_bound(text, expected):
    assert parse_semver_like(text) == expected
