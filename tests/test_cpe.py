"""Tests for CPE 2.3 generation via OSData.os_key."""

import pytest

from os_normalizer import OSData, merge_os, normalize_os
from os_normalizer.constants import OSFamily
from os_normalizer.cpe import build_cpe23


def test_cpe_windows_11_with_channel():
    text = "Windows NT 10.0 build 22631 Enterprise x64"
    p = normalize_os(text)
    # Expect product to include channel and version to reflect kernel+build; target_hw maps to x64
    assert p.os_key == "cpe:2.3:o:microsoft:windows_11_23h2:10.0.22631:*:*:*:*:*:x64:*"


def test_cpe_windows_11_from_cpe_title():
    text = "Microsoft Windows 11 22h2 10.0.22621.2715 on x64"
    p = normalize_os(text)
    assert p.os_key == "cpe:2.3:o:microsoft:windows_11_22h2:10.0.22621.2715:*:*:*:*:*:x64:*"


def test_cpe_macos_15_sequoia():
    text = "Darwin 24.0.0; macOS Sequoia arm64"
    p = normalize_os(text)
    assert p.os_key == "cpe:2.3:o:apple:macos:15.0:*:*:*:*:*:arm64:*"


def test_cpe_cisco_ios_xe():
    text = (
        "Cisco IOS XE Software, Version 17.9.1a (Amsterdam) C9300-24T, universalk9, c9300-universalk9.17.9.1a.SPA.bin"
    )
    p = normalize_os(text)
    assert p.os_key == "cpe:2.3:o:cisco:ios_xe:17.9.1a:*:universalk9:*:*:*:*:*"


def test_cpe_juniper_junos():
    text = "Junos: 20.4R3-S3 jinstall-ex-4300-20.4R3-S3.tgz EX4300-48T"
    p = normalize_os(text)
    assert p.os_key == "cpe:2.3:o:juniper:junos:20.4:r3-s3:*:*:*:*:*:*"


def test_cpe_fortinet_fortios():
    text = "FortiGate-100F v7.2.7 build1600 (GA) FGT_7.2.7-build1600"
    p = normalize_os(text)
    assert p.os_key == "cpe:2.3:o:fortinet:fortios:7.2.7:*:*:*:*:*:*:*"


@pytest.mark.parametrize(
    ("family", "expected"),
    [
        (OSFamily.WINDOWS, "cpe:2.3:o:microsoft:windows_10:*:*:*:*:*:*:*:*"),
        # OSData.family is typed OSFamily, but a caller-built OSData may hold the plain string.
        ("windows", "cpe:2.3:o:microsoft:windows_10:*:*:*:*:*:*:*:*"),
        ("Windows", "cpe:2.3:o:microsoft:windows_10:*:*:*:*:*:*:*:*"),
        # A family OSFamily doesn't know becomes the vendor; with no family the vendor is unknown (#102).
        ("plan9", "cpe:2.3:o:plan9:windows_10:*:*:*:*:*:*:*:*"),
        (None, None),
    ],
)
def test_cpe_accepts_family_as_enum_or_string(family, expected):
    p = OSData(family=family, product="Windows 10")
    assert build_cpe23(p) == expected


@pytest.mark.parametrize("text", ["", "aaaa", "\x00", "!!!", "firmware v1.2.3"])
def test_unrecognized_input_has_no_os_key(text):
    """Unknown vendor/product gives os_key=None, not a cpe:2.3:o:unknown:unknown placeholder (#102)."""
    p = normalize_os(text)
    assert p.family is None
    assert p.os_key is None


def test_merge_of_unknown_results_has_no_os_key():
    assert merge_os(normalize_os("aaaa"), normalize_os("")).os_key is None


@pytest.mark.parametrize(
    ("p", "expected"),
    [
        # A known family with no product keeps its family key: it names a real vendor/product.
        (OSData(family=OSFamily.LINUX), "cpe:2.3:o:linux:linux:*:*:*:*:*:*:*:*"),
        # ... even when the vendor/product text has nothing usable as a CPE token.
        (OSData(family=OSFamily.LINUX, vendor="!!!", product="???"), "cpe:2.3:o:linux:linux:*:*:*:*:*:*:*:*"),
        # No family: a key only when both vendor and product are known.
        (OSData(vendor="Acme", product="Thing OS"), "cpe:2.3:o:acme:thing_os:*:*:*:*:*:*:*:*"),
        (OSData(vendor="Acme"), None),
        (OSData(product="Thing OS"), None),
        (OSData(vendor="!!!", product="Thing OS"), None),
        (OSData(), None),
    ],
)
def test_build_cpe23_unknown_vendor_or_product(p, expected):
    assert build_cpe23(p) == expected
