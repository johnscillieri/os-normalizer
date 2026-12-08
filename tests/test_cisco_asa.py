"""Cisco ASA detection, version parsing and NVD CPEs (issue #45)."""

import pytest

from os_normalizer import normalize_os
from os_normalizer.constants import OSFamily, PrecisionLevel

ASA_CPE = "cpe:2.3:o:cisco:adaptive_security_appliance_software:{}:*:*:*:*:*:*:*"

# WebVPN portal cookies, as sent by ASA (the expiry date varies with the device's time zone).
WEBVPN_COOKIES = (
    "HTTP/1.1 200 OK\r\n"
    "Content-Type: text/html; charset=utf-8\r\n"
    "Transfer-Encoding: chunked\r\n"
    "Cache-Control: no-cache\r\n"
    "Pragma: no-cache\r\n"
    "Connection: Keep-Alive\r\n"
    "Set-Cookie: webvpn=; expires=Thu, 01 Jan 1970 22:00:00 GMT; path=/; secure\r\n"
    "Set-Cookie: webvpnc=; expires=Thu, 01 Jan 1970 22:00:00 GMT; path=/; secure\r\n"
    "Set-Cookie: webvpn_portal=; expires=Thu, 01 Jan 1970 22:00:00 GMT; path=/; secure\r\n"
    "Set-Cookie: webvpnSharePoint=; expires=Thu, 01 Jan 1970 22:00:00 GMT; path=/; secure\r\n"
    "Set-Cookie: webvpnlogin=1; path=/; secure\r\n"
)

# One real banner per format, from Shodan (pulled 2026-12-06; queries and counts are on issue #45).
# Banner text only: dates, tunnel group names, group aliases and config hashes are removed.
LIVE_CASES = [
    # SNMP sysDescr (`"Adaptive Security Appliance"`, 2 banners)
    (
        "Cisco Adaptive Security Appliance Version 9.6(4)3",
        "9.6(4)3",
        (9, 6, 4),
        PrecisionLevel.BUILD,
        ASA_CPE.format("9.6.4.3"),
    ),
    (
        "Cisco Adaptive Security Appliance Version 9.6(1)",
        "9.6(1)",
        (9, 6, 1),
        PrecisionLevel.PATCH,
        ASA_CPE.format("9.6.1"),
    ),
    # AnyConnect config-auth response with the ASA version (`product:"Cisco ASA" version:*`, 89 banners)
    (
        f"{WEBVPN_COOKIES}\r\n\r\nCisco AnyConnect:\n  Version: 9.3(1)\n",
        "9.3(1)",
        (9, 3, 1),
        PrecisionLevel.PATCH,
        ASA_CPE.format("9.3.1"),
    ),
    (
        f"{WEBVPN_COOKIES}\r\n\r\nCisco AnyConnect:\n  Version: 9.3(1)1\n",
        "9.3(1)1",
        (9, 3, 1),
        PrecisionLevel.BUILD,
        ASA_CPE.format("9.3.1.1"),
    ),
    # AnyConnect block without a version (32 banners)
    (
        f"{WEBVPN_COOKIES}\r\n\r\nCisco AnyConnect:\n",
        None,
        (None, None, None),
        PrecisionLevel.PRODUCT,
        ASA_CPE.format("*"),
    ),
    # WebVPN portal cookies only; the text never says "Cisco" (65 banners)
    (WEBVPN_COOKIES, None, (None, None, None), PrecisionLevel.PRODUCT, ASA_CPE.format("*")),
    # Telnet MOTD (1 banner; the site name after "ASA" is removed)
    (
        "Welcome to Cisco ASA\r\n\r\n\r\nUser Access Verification\r\n\r\nUsername: ",
        None,
        (None, None, None),
        PrecisionLevel.PRODUCT,
        ASA_CPE.format("*"),
    ),
]


@pytest.mark.parametrize(("text", "version", "parts", "precision", "os_key"), LIVE_CASES)
def test_live_asa(text, version, parts, precision, os_key):
    r = normalize_os(text)
    assert r.family == OSFamily.NETWORK
    assert r.vendor == "Cisco"
    assert r.product == "ASA"
    assert r.kernel_name == "asa"
    assert r.version_build == version
    assert (r.version_major, r.version_minor, r.version_patch) == parts
    assert r.precision == precision
    assert r.os_key == os_key


# The issue's examples and the interim/engineering spellings from Cisco release notes (not in the live set).
@pytest.mark.parametrize(
    ("text", "version", "cpe_version"),
    [
        ("Cisco Adaptive Security Appliance Software Version 9.16(4)", "9.16(4)", "9.16.4"),
        ("Cisco Adaptive Security Appliance Version 9.16(4)19", "9.16(4)19", "9.16.4.19"),
        ("Cisco Adaptive Security Appliance Software Version 9.18(3)56", "9.18(3)56", "9.18.3.56"),
        ("Cisco Adaptive Security Appliance Software Version 9.12(4.37)", "9.12(4.37)", "9.12.4.37"),
        ("Cisco Adaptive Security Appliance Software Version 9.20.2", "9.20.2", "9.20.2"),
    ],
)
def test_asa_version_spellings(text, version, cpe_version):
    r = normalize_os(text)
    assert r.product == "ASA"
    assert r.version_build == version
    assert r.evidence["version_raw"] == version
    assert r.os_key == ASA_CPE.format(cpe_version)


def test_issue_repro_closing_parenthesis_kept():
    r = normalize_os("Cisco Adaptive Security Appliance Software Version 9.16(4)")
    assert r.product == "ASA"
    assert r.version_build == "9.16(4)"
    assert r.os_key == "cpe:2.3:o:cisco:adaptive_security_appliance_software:9.16.4:*:*:*:*:*:*:*"


def test_ftd_is_not_asa():
    # FTD runs ASA code and its text can carry an ASA version; it must not be labelled ASA.
    r = normalize_os("Cisco Firepower Threat Defense, Version 7.2.4 (Build 165), ASA Version 9.18(3)39")
    assert r.vendor == "Cisco"
    assert r.product != "ASA"
    assert r.os_key is not None
    assert "adaptive_security_appliance" not in r.os_key


@pytest.mark.parametrize(
    "text",
    [
        # Other webvpn cookies alone (IOS SSL VPN sets "webvpn") are not enough.
        "HTTP/1.1 200 OK\r\nSet-Cookie: webvpn=; path=/\r\n",
        # Meraki MX's sysDescr says "Security Appliance" but isn't ASA (all 123 hits of that query).
        "Meraki MX67 Router/Security Appliance",
    ],
)
def test_not_asa(text):
    assert normalize_os(text).product != "ASA"
