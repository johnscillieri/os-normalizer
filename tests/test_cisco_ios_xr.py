"""Cisco IOS XR detection, version/platform parsing and CPEs (issue #42)."""

import pytest

from os_normalizer import normalize_os
from os_normalizer.constants import OSFamily, PrecisionLevel

# One real SNMP sysDescr per format, from Shodan (`"Cisco IOS XR Software" port:161`, 371 banners,
# 29 unique, pulled 2026-12-06). Banner text only, verbatim, including the \r\n line breaks.
LIVE_CASES = [
    # 32-bit IOS XR: "(Cisco <platform> Series),  Version X.Y.Z[Default]" (187 banners)
    (
        "Cisco IOS XR Software (Cisco ASR9K Series),  Version 6.1.4[Default]\r\n"
        "Copyright (c) 2017 by Cisco Systems, Inc.",
        "6.1.4",
        "ASR9K",
        "Default",
        "cpe:2.3:o:cisco:ios_xr:6.1.4:*:*:*:*:*:*:*",
    ),
    # 64-bit eXR: "(<platform>), Version X.Y.Z  Copyright" (145 banners)
    (
        "Cisco IOS XR Software (NCS-5500), Version 7.2.2  Copyright (c) 2013-2021 by Cisco Systems, Inc.",
        "7.2.2",
        "NCS-5500",
        None,
        "cpe:2.3:o:cisco:ios_xr:7.2.2:*:*:*:*:*:*:*",
    ),
    # eXR, year-based release number (24.x)
    (
        "Cisco IOS XR Software (NCS-540), Version 24.3.2  Copyright (c) 2013-2024 by Cisco Systems, Inc.",
        "24.3.2",
        "NCS-540",
        None,
        "cpe:2.3:o:cisco:ios_xr:24.3.2:*:*:*:*:*:*:*",
    ),
    # eXR, two-digit minor, single space before Copyright
    (
        "Cisco IOS XR Software (NCS540L), Version 7.11.2 Copyright (c) 2013-2024 by Cisco Systems, Inc.",
        "7.11.2",
        "NCS540L",
        None,
        "cpe:2.3:o:cisco:ios_xr:7.11.2:*:*:*:*:*:*:*",
    ),
    # eXR, two-digit patch
    (
        "Cisco IOS XR Software (ASR9K), Version 7.9.21  Copyright (c) 2013-2023 by Cisco Systems, Inc.",
        "7.9.21",
        "ASR9K",
        None,
        "cpe:2.3:o:cisco:ios_xr:7.9.21:*:*:*:*:*:*:*",
    ),
    # Platform on its own line after the version (38 banners)
    (
        "Cisco IOS XR Software, Version 6.2.3\r\n (NCS-5002)\r\nCopyright (c) 2013-2017 by Cisco Systems, Inc.",
        "6.2.3",
        "NCS-5002",
        None,
        "cpe:2.3:o:cisco:ios_xr:6.2.3:*:*:*:*:*:*:*",
    ),
    # Model after a comma (1 banner)
    (
        "Cisco IOS XR Software, Version 7.5.2, ASR9001. Copyright (c) 2013-2022 by Cisco Systems, Inc.",
        "7.5.2",
        "ASR9001",
        None,
        "cpe:2.3:o:cisco:ios_xr:7.5.2:*:*:*:*:*:*:*",
    ),
]


@pytest.mark.parametrize(("text", "version", "model", "train", "os_key"), LIVE_CASES)
def test_live_sysdescr(text, version, model, train, os_key):
    r = normalize_os(text)
    assert r.family == OSFamily.NETWORK
    assert r.vendor == "Cisco"
    assert r.product == "IOS XR"
    assert r.kernel_name == "ios-xr"
    assert r.version_build == version
    assert r.precision == PrecisionLevel.PATCH
    assert r.hw_model == model
    assert r.evidence.get("platform") == model
    assert r.evidence.get("train") == train
    assert r.os_key == os_key


def test_live_http_server_header():
    # Real Shodan HTTP header (`"Cisco IOS XR" -port:161`); no version in it.
    r = normalize_os("HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nServer: Cisco IOS-XR\r\n")
    assert r.product == "IOS XR"
    assert r.kernel_name == "ios-xr"
    assert r.version_build is None
    assert r.os_key == "cpe:2.3:o:cisco:ios_xr:*:*:*:*:*:*:*:*"


def test_http_parentheses_are_not_the_platform():
    # Other parentheses in an HTTP response must not become hw_model.
    r = normalize_os("HTTP/1.1 200 OK\r\nServer: Cisco IOS-XR\r\nVia: 1.1 abc.cloudfront.net (CloudFront)\r\n")
    assert r.product == "IOS XR"
    assert r.hw_model is None


def test_issue_repro_not_classic_ios():
    r = normalize_os("Cisco IOS XR Software, Version 7.5.2")
    assert (r.product, r.kernel_name) == ("IOS XR", "ios-xr")
    assert (r.version_major, r.version_minor, r.version_patch) == (7, 5, 2)
    assert r.os_key == "cpe:2.3:o:cisco:ios_xr:7.5.2:*:*:*:*:*:*:*"


# The formats below were not in the live set; they follow `show version` output.
@pytest.mark.parametrize(
    ("text", "version", "train", "smu", "variant"),
    [
        ("Cisco IOS XR Software, Version 6.5.3[Fretta]", "6.5.3", "Fretta", None, None),
        ("Cisco IOS XR Software, Version 5.3.3[Default].CSCvd12345", "5.3.3", "Default", ["CSCvd12345"], None),
        (
            "Cisco IOS XR Software, Version 5.3.3.CSCvd12345.CSCvx11111",
            "5.3.3",
            None,
            ["CSCvd12345", "CSCvx11111"],
            None,
        ),
        (
            "Cisco IOS XR Software, Version 7.3.2 LNT\nCopyright (c) 2013-2021 by Cisco Systems, Inc.",
            "7.3.2",
            None,
            None,
            "LNT",
        ),
        ("Cisco IOS XR Software, Version 6.1.3.01", "6.1.3.01", None, None, None),
    ],
)
def test_version_suffixes(text, version, train, smu, variant):
    r = normalize_os(text)
    assert r.product == "IOS XR"
    assert r.version_build == version
    assert r.evidence.get("train") == train
    assert r.evidence.get("smu") == smu
    assert r.evidence.get("variant") == variant
    assert r.os_key == f"cpe:2.3:o:cisco:ios_xr:{version}:*:*:*:*:*:*:*"


def test_xr_without_cisco_is_network_not_apple_ios():
    r = normalize_os("IOS XR Software, Version 7.3.2 LNT")
    assert r.family == OSFamily.NETWORK
    assert r.product == "IOS XR"
    assert r.os_key == "cpe:2.3:o:cisco:ios_xr:7.3.2:*:*:*:*:*:*:*"


def test_xrv_9000():
    r = normalize_os("Cisco IOS XRv 9000 Software, Version 7.1.1")
    assert r.product == "IOS XR"
    assert r.hw_model == "XRv 9000"


@pytest.mark.parametrize(
    ("text", "product"),
    [
        ("Cisco IOS Software, C2960 Software (C2960-LANBASEK9-M), Version 15.2(4)M", "IOS"),
        ("Cisco IOS XE Software, Version 17.9.4a", "IOS XE"),
    ],
)
def test_other_cisco_lines_unchanged(text, product):
    assert normalize_os(text).product == product
