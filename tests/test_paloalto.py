"""Palo Alto Networks PAN-OS: live scan banners and show system info output (issue #44)."""

import pytest

from os_normalizer import normalize_os
from os_normalizer.constants import OSFamily, PrecisionLevel

ANY_PANOS = "cpe:2.3:o:paloaltonetworks:pan-os:*:*:*:*:*:*:*:*"

# One real banner per format from Shodan (pulled 2026-12-06), banner text only. sysName, sysContact,
# sysLocation, engine IDs and uptimes were removed. None of the live banners carries a version.
# Each case: text, hw_model.
LIVE_CASES = [
    # SNMP sysDescr: the model series, not the exact model
    ("Palo Alto Networks PA-400 series firewall", "PA-400"),
    ("Palo Alto Networks PA-220 series firewall", "PA-220"),
    ("Palo Alto Networks PA-500f series firewall", "PA-500f"),
    ("Palo Alto Networks PA-5400f series firewall", "PA-5400f"),
    ("Palo Alto Networks PA-7000-B series firewall", "PA-7000-B"),
    ("Palo Alto Networks VM-Series firewall", "VM-Series"),
    ("Palo Alto Networks WildFire Appliance", "WildFire Appliance"),
    # Shodan's rendering of the SNMP response
    (
        "SNMP:\n  Description: Palo Alto Networks PA-1400 series firewall\n  Versions:\n    3\n"
        "  Enterprise: 8072\n  Objectid: 1.3.6.1.4.1.25461.2.3.62\n  Enterprise Name: net-snmp",
        "PA-1400",
    ),
    # Shodan's product string
    ("Palo Alto Networks PA-3400", "PA-3400"),
    # SSH: "0.2" is the SSH implementation, not PAN-OS
    ("SSH-2.0-PaloAltoNetworks_0.2", None),
    ("SSH-2.0-PaloAltoNetworks_0.2\r\nKey type: ssh-rsa", None),
]


@pytest.mark.parametrize(("text", "model"), LIVE_CASES)
def test_live_banners(text, model):
    r = normalize_os(text)
    assert r.family == OSFamily.NETWORK
    assert r.vendor == "Palo Alto Networks"
    assert r.product == "PAN-OS"
    assert r.kernel_name == "pan-os"
    assert r.hw_model == model
    assert (r.version_major, r.version_minor, r.version_patch) == (None, None, None)
    assert r.precision == PrecisionLevel.PRODUCT
    assert r.os_key == ANY_PANOS


# Documented formats that do carry a version. Each case: text, (major, minor, patch), hotfix, hw_model, os_key.
VERSION_CASES = [
    ("PAN-OS 10.2.7", (10, 2, 7), None, None, "cpe:2.3:o:paloaltonetworks:pan-os:10.2.7:*:*:*:*:*:*:*"),
    ("PAN-OS 10.2.7-h3", (10, 2, 7), "h3", None, "cpe:2.3:o:paloaltonetworks:pan-os:10.2.7:h3:*:*:*:*:*:*"),
    (
        "Palo Alto Networks PA-850 running PAN-OS version 11.1.2-h1",
        (11, 1, 2),
        "h1",
        "PA-850",
        "cpe:2.3:o:paloaltonetworks:pan-os:11.1.2:h1:*:*:*:*:*:*",
    ),
    ("PAN-OS 11.1", (11, 1, None), None, None, "cpe:2.3:o:paloaltonetworks:pan-os:11.1:*:*:*:*:*:*:*"),
    # CLI "show system info"
    (
        "hostname: fw01\nip-address: 192.0.2.1\nmodel: PA-850\nserial: 000000000000\nsw-version: 10.2.4-h4\n"
        "global-protect-client-package-version: 0.0.0\napp-version: 8700-8000\nmulti-vsys: off\n",
        (10, 2, 4),
        "h4",
        "PA-850",
        "cpe:2.3:o:paloaltonetworks:pan-os:10.2.4:h4:*:*:*:*:*:*",
    ),
    # XML API <show><system><info>
    (
        '<response status="success"><result><system><hostname>fw01</hostname><model>PA-VM</model>'
        "<sw-version>11.0.3</sw-version><app-version>8800-8500</app-version></system></result></response>",
        (11, 0, 3),
        None,
        "PA-VM",
        "cpe:2.3:o:paloaltonetworks:pan-os:11.0.3:*:*:*:*:*:*:*",
    ),
]


@pytest.mark.parametrize(("text", "version", "hotfix", "model", "os_key"), VERSION_CASES)
def test_versions(text, version, hotfix, model, os_key):
    r = normalize_os(text)
    assert r.family == OSFamily.NETWORK
    assert r.product == "PAN-OS"
    assert (r.version_major, r.version_minor, r.version_patch) == version
    assert r.evidence.get("hotfix") == hotfix
    assert r.hw_model == model
    assert r.precision == (
        PrecisionLevel.BUILD if hotfix else PrecisionLevel.PATCH if version[2] is not None else PrecisionLevel.MINOR
    )
    assert r.os_key == os_key


@pytest.mark.parametrize(
    "text",
    [
        "GlobalProtect Portal",
        "HTTP/1.1 302 Moved Temporarily\r\nLocation: /global-protect/login.esp",
    ],
)
def test_globalprotect_portal(text):
    r = normalize_os(text)
    assert r.product == "PAN-OS"
    assert r.os_key == ANY_PANOS


# Real Shodan strings that name the vendor but are not a PAN-OS host
@pytest.mark.parametrize(
    "text",
    [
        "User-Agent: Hello from Palo Alto Networks, find out more about our scans in "
        "https://docs-cortex.paloaltonetworks.com/r/1/Cortex-Xpanse/Scanning-activity",
        "<h1>Palo Alto Networks URL Filtering</h1>",
        "location: https://pan-os-backend.example.azurecontainerapps.io/",
        "Powered by Palo Alto Networks Security Platform",
    ],
)
def test_vendor_mentions_are_not_panos(text):
    assert normalize_os(text).product != "PAN-OS"


def test_sw_version_without_panos_model_is_not_panos():
    assert normalize_os("model: XYZ-1000\nsw-version: 1.2.3").product != "PAN-OS"
