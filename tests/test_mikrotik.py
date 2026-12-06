"""MikroTik RouterOS: live scan banners and /system print output (issue #43)."""

import pytest

from os_normalizer import normalize_os, update_os
from os_normalizer.constants import OSFamily, PrecisionLevel

# One real banner per format from Shodan (pulled 2026-12-06), banner text only. Hostnames, identities,
# sysName/sysContact/sysLocation and keys were removed.
# Each case: text, version as (major, minor, patch), channel, hw_model, os_key.
LIVE_CASES = [
    # SNMP sysDescr, board only (v6 and most v7)
    ("RouterOS RB4011iGS+", None, None, "RB4011iGS+", "cpe:2.3:o:mikrotik:routeros:*:*:*:*:*:*:*:*"),
    ("RouterOS RB SXT 5nD r2", None, None, "RB SXT 5nD r2", "cpe:2.3:o:mikrotik:routeros:*:*:*:*:*:*:*:*"),
    ("RouterOS CHR", None, None, "CHR", "cpe:2.3:o:mikrotik:routeros:*:*:*:*:*:*:*:*"),
    # SNMP sysDescr with version and channel (newer v7)
    (
        "RouterOS CCR1036-8G-2S+ 7.23.8 (long-term)",
        (7, 23, 8),
        "long-term",
        "CCR1036-8G-2S+",
        "cpe:2.3:o:mikrotik:routeros:7.23.8:*:*:*:*:*:*:*",
    ),
    (
        "RouterOS RB5009UG+S+ 7.25.1",
        (7, 25, 1),
        None,
        "RB5009UG+S+",
        "cpe:2.3:o:mikrotik:routeros:7.25.1:*:*:*:*:*:*:*",
    ),
    ("RouterOS x86 7.24.2 (stable)", (7, 24, 2), "stable", "x86", "cpe:2.3:o:mikrotik:routeros:7.24.2:*:*:*:*:*:x64:*"),
    # FTP
    (
        "220 MikroTik FTP server (MikroTik 6.44.3) ready",
        (6, 44, 3),
        None,
        None,
        "cpe:2.3:o:mikrotik:routeros:6.44.3:*:*:*:*:*:*:*",
    ),
    (
        "220 MikroTik FTP server (MikroTik 7.16) ready\r\n530 Login incorrect\r\n"
        "500 'HELP': command not understood\r\n500 'FEAT': command not understood",
        (7, 16, None),
        None,
        None,
        "cpe:2.3:o:mikrotik:routeros:7.16:*:*:*:*:*:*:*",
    ),
    (
        "220 Smirnoff-MikroTik FTP server (MikroTik 6.43rc12) ready\r\n530 Login incorrect",
        (6, 43, None),
        None,
        None,
        "cpe:2.3:o:mikrotik:routeros:6.43:rc12:*:*:*:*:*:*",
    ),
    # Telnet
    (
        "MikroTik v6.34.3 (stable)\r\nLogin:",
        (6, 34, 3),
        "stable",
        None,
        "cpe:2.3:o:mikrotik:routeros:6.34.3:*:*:*:*:*:*:*",
    ),
    ("MikroTik v6.40.8 (bugfix)", (6, 40, 8), "bugfix", None, "cpe:2.3:o:mikrotik:routeros:6.40.8:*:*:*:*:*:*:*"),
    (
        "MikroTik v6.42.10 (long-term)",
        (6, 42, 10),
        "long-term",
        None,
        "cpe:2.3:o:mikrotik:routeros:6.42.10:*:*:*:*:*:*:*",
    ),
    ("MikroTik v5.26\r\nLogin:", (5, 26, None), None, None, "cpe:2.3:o:mikrotik:routeros:5.26:*:*:*:*:*:*:*"),
    ("MikroTik RouterOS 6.48.6 Login:", (6, 48, 6), None, None, "cpe:2.3:o:mikrotik:routeros:6.48.6:*:*:*:*:*:*:*"),
    # WebFig as Shodan renders it
    (
        "MikroTik RouterOS:\n  Version: 6.46.8",
        (6, 46, 8),
        None,
        None,
        "cpe:2.3:o:mikrotik:routeros:6.46.8:*:*:*:*:*:*:*",
    ),
    # Winbox package list
    (
        "MikroTik Winbox:\n  list:\n    advtool.jg: 7.24.4\n    icons24.png: \n    roteros.jg: 7.24.4\n    secure.jg: 7.24.4",
        (7, 24, 4),
        None,
        None,
        "cpe:2.3:o:mikrotik:routeros:7.24.4:*:*:*:*:*:*:*",
    ),
    (
        "MikroTik Winbox:\n  index:\n    roteros.dll: 6.49rc2\n  list:\n    roteros.jg: 6.49rc2",
        (6, 49, None),
        None,
        None,
        "cpe:2.3:o:mikrotik:routeros:6.49:rc2:*:*:*:*:*:*",
    ),
    # No version: SSH, PPTP, L2TP
    ("SSH-2.0-ROSSSH", None, None, None, "cpe:2.3:o:mikrotik:routeros:*:*:*:*:*:*:*:*"),
    ("PPTP:\n  Firmware: 1\n  Vendor: MikroTik", None, None, None, "cpe:2.3:o:mikrotik:routeros:*:*:*:*:*:*:*:*"),
    (
        "L2TP:\n  Message Type: SCCRP\n  Protocol Version: 1.0\n  Vendor: MikroTik\n  Firmware: 1\n"
        "  Framing Capabilities:\n    sync\n  Receive Window Size: 4",
        None,
        None,
        None,
        "cpe:2.3:o:mikrotik:routeros:*:*:*:*:*:*:*:*",
    ),
]


@pytest.mark.parametrize(("text", "version", "channel", "model", "os_key"), LIVE_CASES)
def test_live_banners(text, version, channel, model, os_key):
    r = normalize_os(text)
    assert r.family == OSFamily.NETWORK
    assert r.vendor == "MikroTik"
    assert r.product == "RouterOS"
    assert r.kernel_name == "routeros"
    assert (r.version_major, r.version_minor, r.version_patch) == (version or (None, None, None))
    assert r.channel == channel
    assert r.hw_model == model
    assert r.os_key == os_key
    if version is None:
        assert r.precision == PrecisionLevel.PRODUCT


# Device output, as captured in network-automation test fixtures (ntc-templates, Ansible community.routeros,
# Oxidized); serial numbers and identities removed.
RESOURCE_PRINT_V6 = """\
                   uptime: 6w5d11h55m45s
                  version: 6.48.6 (long-term)
               build-time: Dec/03/2021 12:15:05
              free-memory: 40.2MiB
             total-memory: 64.0MiB
                      cpu: MIPS 24Kc V7.4
                cpu-count: 1
            cpu-frequency: 650MHz
                 cpu-load: 1%
           free-hdd-space: 1196.0KiB
          total-hdd-space: 16.0MiB
  write-sect-since-reboot: 44663
         write-sect-total: 572180
               bad-blocks: 0%
        architecture-name: mipsbe
               board-name: hEX PoE lite
                 platform: MikroTik"""

RESOURCE_PRINT_V7 = """\
                   uptime: 3h5m54s
                  version: 7.18.2 (stable)
               build-time: 2025-03-11 11:59:04
         factory-software: 7.8
              free-memory: 876.2MiB
             total-memory: 1024.0MiB
                      cpu: ARM64
                cpu-count: 4
            cpu-frequency: 700MHz
                 cpu-load: 1%
           free-hdd-space: 993.4MiB
          total-hdd-space: 1024.0MiB
  write-sect-since-reboot: 176
         write-sect-total: 15565
               bad-blocks: 0%
        architecture-name: arm64
               board-name: RB5009UPr+S+
                 platform: MikroTik"""

# Old RouterOS quotes the values; the prompt line carries the router identity.
RESOURCE_PRINT_QUOTED = """\
[admin@router] /system resource> print
                   uptime: 2w1d23h34m57s
                  version: "5.0rc1"
              free-memory: 385272KiB
             total-memory: 516708KiB
                      cpu: "e500v2"
                cpu-count: 1
        architecture-name: "powerpc"
               board-name: "RB1100"
                 platform: "MikroTik\""""

RESOURCE_PRINT_CHR = """\
                   uptime: 5w3d20m51s
                  version: 7.12.2 (stable)
               build-time: Dec/20/2023 08:41:00
         factory-software: 7.1
                      cpu: Common
                cpu-count: 2
        architecture-name: x86_64
               board-name: CHR
                 platform: MikroTik"""

ROUTERBOARD_PRINT = """\
       routerboard: yes
        board-name: hEX PoE lite
             model: RouterBOARD 750UP r2
     firmware-type: qca9531L
  factory-firmware: 3.41
  current-firmware: 3.41
  upgrade-firmware: 6.48.6"""

ROUTERBOARD_PRINT_V7 = """\
;;; Firmware upgraded successfully, please reboot for changes to take effect!
       routerboard: yes
        board-name: hAP ac^3
             model: RBD53iG-5HacD2HnD
     firmware-type: ipq4000
  factory-firmware: 7.2.3
  current-firmware: 7.2.3
  upgrade-firmware: 7.5"""

NEIGHBOR_PRINT_DETAIL = (
    ' 0 interface=ether1 address=192.0.2.1 mac-address=12:34:56:78:90:AB identity="r1" platform="MikroTik" '
    'version="7.15.1 (stable) 2024-06-07 12:49:11" unpack=none age=7s uptime=1d8h37m20s board="RB450Gx4" '
    'ipv6=yes interface-name="ether1" system-description="MikroTik RouterOS 7.15.1 (stable) 2024-06-07 12:49:11 '
    'RB450Gx4" system-caps=bridge,router system-caps-enabled=router'
)

API_RESOURCE_PRINT = (
    "!re\n=uptime=1w1h10m14s\n=version=7.16 (stable)\n=build-time=2024-09-20 13:00:27\n"
    "=board-name=hAP ax^2\n=architecture-name=arm64\n=platform=MikroTik\n!done"
)

REST_RESOURCE = {
    "architecture-name": "arm",
    "board-name": "hAP",
    "build-time": "2024-09-20 13:00:27",
    "cpu": "ARM",
    "factory-software": "6.44",
    "platform": "MikroTik",
    "uptime": "1w1h10m14s",
    "version": "7.16 (stable)",
}

EXPORT_HEADER = """\
# 2025-03-10 15:04:16 by RouterOS 7.18.2
# software id = AAAA-BBBB
#
# model = RB5009UPr+S+
"""

# Oxidized's saved header: resource print and package update print, "#"-prefixed.
OXIDIZED_HEADER = """\
#                   version: 7.16 (stable)
#          factory-software: 7.1
#              total-memory: 384.0MiB
#                       cpu: QEMU
#                 cpu-count: 1
#           total-hdd-space: 89.2MiB
#         architecture-name: x86_64
#                board-name: CHR QEMU Standard PC (i440FX + PIIX, 1996)
#                  platform: MikroTik
#   installed-version: 7.16"""


@pytest.mark.parametrize(
    ("text", "data", "version", "channel", "model", "arch", "os_key"),
    [
        pytest.param(
            RESOURCE_PRINT_V6,
            None,
            (6, 48, 6),
            "long-term",
            "hEX PoE lite",
            "mipsbe",
            "cpe:2.3:o:mikrotik:routeros:6.48.6:*:*:*:*:*:mipsbe:*",
            id="resource_print_v6",
        ),
        pytest.param(
            RESOURCE_PRINT_V7,
            None,
            (7, 18, 2),
            "stable",
            "RB5009UPr+S+",
            "arm64",
            "cpe:2.3:o:mikrotik:routeros:7.18.2:*:*:*:*:*:arm64:*",
            id="resource_print_v7",
        ),
        pytest.param(
            RESOURCE_PRINT_QUOTED,
            None,
            (5, 0, None),
            None,
            "RB1100",
            "ppc",
            "cpe:2.3:o:mikrotik:routeros:5.0:rc1:*:*:*:*:ppc:*",
            id="resource_print_quoted",
        ),
        pytest.param(
            RESOURCE_PRINT_CHR,
            None,
            (7, 12, 2),
            "stable",
            "CHR",
            "x86_64",
            "cpe:2.3:o:mikrotik:routeros:7.12.2:*:*:*:*:*:x64:*",
            id="resource_print_chr",
        ),
        pytest.param(
            NEIGHBOR_PRINT_DETAIL,
            None,
            (7, 15, 1),
            "stable",
            "RB450Gx4",
            None,
            "cpe:2.3:o:mikrotik:routeros:7.15.1:*:*:*:*:*:*:*",
            id="ip_neighbor_print_detail",
        ),
        pytest.param(
            API_RESOURCE_PRINT,
            None,
            (7, 16, None),
            "stable",
            "hAP ax^2",
            "arm64",
            "cpe:2.3:o:mikrotik:routeros:7.16:*:*:*:*:*:arm64:*",
            id="api_resource_print",
        ),
        pytest.param(
            "",
            REST_RESOURCE,
            (7, 16, None),
            "stable",
            "hAP",
            "arm",
            "cpe:2.3:o:mikrotik:routeros:7.16:*:*:*:*:*:arm:*",
            id="rest_resource_dict",
        ),
        pytest.param(
            EXPORT_HEADER,
            None,
            (7, 18, 2),
            None,
            "RB5009UPr+S+",
            None,
            "cpe:2.3:o:mikrotik:routeros:7.18.2:*:*:*:*:*:*:*",
            id="export_header",
        ),
        pytest.param(
            OXIDIZED_HEADER,
            None,
            (7, 16, None),
            "stable",
            "CHR QEMU Standard PC (i440FX + PIIX, 1996)",
            "x86_64",
            "cpe:2.3:o:mikrotik:routeros:7.16:*:*:*:*:*:x64:*",
            id="oxidized_header",
        ),
    ],
)
def test_device_output(text, data, version, channel, model, arch, os_key):
    r = normalize_os(text, data)
    assert r.family == OSFamily.NETWORK
    assert r.vendor == "MikroTik"
    assert r.product == "RouterOS"
    assert (r.version_major, r.version_minor, r.version_patch) == version
    assert r.channel == channel
    assert r.hw_model == model
    assert r.arch == arch
    assert r.os_key == os_key


def test_rest_json_as_text():
    import json  # noqa: PLC0415 - only this test needs it

    r = normalize_os(json.dumps(REST_RESOURCE))
    assert (r.product, r.version_major, r.version_minor, r.hw_model, r.arch) == ("RouterOS", 7, 16, "hAP", "arm")


@pytest.mark.parametrize(
    ("text", "model", "board_name", "current_firmware"),
    [
        (ROUTERBOARD_PRINT, "RouterBOARD 750UP r2", "hEX PoE lite", "3.41"),
        (ROUTERBOARD_PRINT_V7, "RBD53iG-5HacD2HnD", "hAP ac^3", "7.2.3"),
    ],
)
def test_routerboard_print_firmware_is_not_the_os_version(text, model, board_name, current_firmware):
    r = normalize_os(text)
    assert r.vendor == "MikroTik"
    assert r.product == "RouterOS"
    assert r.hw_model == model
    assert r.evidence["board_name"] == board_name
    assert r.evidence["current_firmware"] == current_firmware
    # RouterBOOT firmware is the bootloader, not RouterOS
    assert r.version_major is None
    assert r.os_key == "cpe:2.3:o:mikrotik:routeros:*:*:*:*:*:*:*:*"


def test_routerboard_rest_dict():
    data = {"routerboard": "true", "board-name": "hAP", "model": "RBD52G-5HacD2HnD", "current-firmware": "7.15.3"}
    r = normalize_os("", data)
    assert (r.vendor, r.product, r.hw_model, r.version_major) == ("MikroTik", "RouterOS", "RBD52G-5HacD2HnD", None)
    assert r.evidence["current_firmware"] == "7.15.3"


def test_resource_and_routerboard_merge():
    r = update_os(normalize_os(RESOURCE_PRINT_V6), ROUTERBOARD_PRINT)
    assert (r.version_major, r.version_minor, r.version_patch) == (6, 48, 6)
    assert r.arch == "mipsbe"
    assert r.os_key == "cpe:2.3:o:mikrotik:routeros:6.48.6:*:*:*:*:*:mipsbe:*"


@pytest.mark.parametrize(
    ("text", "version", "os_key"),
    [
        ("MikroTik RouterOS 7.15rc2", (7, 15, None), "cpe:2.3:o:mikrotik:routeros:7.15:rc2:*:*:*:*:*:*"),
        ("RouterOS v7.0beta3", (7, 0, None), "cpe:2.3:o:mikrotik:routeros:7.0:beta3:*:*:*:*:*:*"),
        ("MikroTik RouterOS 6.49.10 (long-term)", (6, 49, 10), "cpe:2.3:o:mikrotik:routeros:6.49.10:*:*:*:*:*:*:*"),
    ],
)
def test_prerelease_goes_in_cpe_update(text, version, os_key):
    r = normalize_os(text)
    assert (r.version_major, r.version_minor, r.version_patch) == version
    assert r.os_key == os_key


def test_issue_examples():
    r = normalize_os("RouterOS RB4011iGS+")
    assert (r.family, r.vendor, r.product, r.hw_model) == (OSFamily.NETWORK, "MikroTik", "RouterOS", "RB4011iGS+")
    r = normalize_os("MikroTik FTP server (MikroTik 6.48.6) ready")
    assert r.os_key == "cpe:2.3:o:mikrotik:routeros:6.48.6:*:*:*:*:*:*:*"
    r = normalize_os("MikroTik RouterOS 7.13")
    assert (r.product, r.version_major, r.version_minor) == ("RouterOS", 7, 13)
    assert r.evidence["version_raw"] == "7.13"


def test_x86_board_on_v6_keeps_text_arch():
    assert normalize_os("RouterOS x86 6.49.10").arch == "x86"


@pytest.mark.parametrize(("text", "product"), [("MikroTik SwOS", "SwOS"), ("MikroTik SwOS Lite", "SwOS Lite")])
def test_swos_is_not_routeros(text, product):
    r = normalize_os(text)
    assert (r.vendor, r.product, r.kernel_name) == ("MikroTik", product, "swos")
    assert r.version_major is None


def test_webfig_title_is_not_a_board():
    r = normalize_os("RouterOS router configuration page")
    assert r.product == "RouterOS"
    assert r.hw_model is None
