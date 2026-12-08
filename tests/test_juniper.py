"""Juniper Junos, Junos OS Evolved and ScreenOS (#133).

Live strings come from Shodan (2026-12-07) with hostnames, contacts and addresses removed.
NVD writes Junos as version major.minor (plus the X train) and the release level as the update:
junos:21.4:r3-s3, junos:15.1x49:d170, junos_os_evolved:24.2:r2-s4. All CPEs below were checked
against the NVD CPE dictionary.
"""

import pytest

from os_normalizer import normalize_os

_COPY = "Copyright (c) 1996-2024 Juniper Networks, Inc."

LIVE = [
    # SNMP sysDescr, release with service release and build number
    (
        f"Juniper Networks, Inc. srx320-poe internet router, kernel JUNOS 24.4R2-S3.5, Build date: 2026-01-30 08:21:18 UTC {_COPY}",
        "Junos",
        (24, 4),
        "24.4R2-S3.5",
        "srx320-poe",
        "cpe:2.3:o:juniper:junos:24.4:r2-s3:*:*:*:*:*:*",
    ),
    # Service release with no build number
    (
        f"Juniper Networks, Inc. ex3300-48t-bf Ethernet Switch, kernel JUNOS 15.1R7-S13, Build date: 2022-06-01 08:47:41 UTC {_COPY}",
        "Junos",
        (15, 1),
        "15.1R7-S13",
        "ex3300-48t-bf",
        "cpe:2.3:o:juniper:junos:15.1:r7-s13:*:*:*:*:*:*",
    ),
    # MX204 reports its chassis id first and the model in brackets
    (
        f"Juniper Networks, Inc. JNP204 [MX204] internet router, kernel JUNOS 23.4R1.9, Build date: 2023-12-16 02:46:03 UTC {_COPY}",
        "Junos",
        (23, 4),
        "23.4R1.9",
        "MX204",
        "cpe:2.3:o:juniper:junos:23.4:r1:*:*:*:*:*:*",
    ),
    (
        f"Juniper Networks, Inc. mx80-t internet router, kernel JUNOS 20.4R3.8, Build date: 2021-09-07 17:51:25 UTC {_COPY}",
        "Junos",
        (20, 4),
        "20.4R3.8",
        "mx80-t",
        "cpe:2.3:o:juniper:junos:20.4:r3:*:*:*:*:*:*",
    ),
    # X trains: 15.1X49 (SRX), 14.1X53 (QFX/EX), 13.2X51, 12.3X48
    (
        f"Juniper Networks, Inc. srx345 internet router, kernel JUNOS 15.1X49-D170.4, Build date: 2019-02-22 23:24:25 UTC {_COPY}",
        "Junos",
        (15, 1),
        "15.1X49-D170.4",
        "srx345",
        "cpe:2.3:o:juniper:junos:15.1x49:d170:*:*:*:*:*:*",
    ),
    (
        f"Juniper Networks, Inc. qfx5100-48s-6q Ethernet Switch, kernel JUNOS 14.1X53-D30.3, Build date: 2015-10-02 11:32:08 UTC {_COPY}",
        "Junos",
        (14, 1),
        "14.1X53-D30.3",
        "qfx5100-48s-6q",
        "cpe:2.3:o:juniper:junos:14.1x53:d30:*:*:*:*:*:*",
    ),
    (
        f"Juniper Networks, Inc. ex4550-32t Ethernet Switch, kernel JUNOS 13.2X51-D35.3, Build date: 2015-04-09 23:43:21 UTC {_COPY}",
        "Junos",
        (13, 2),
        "13.2X51-D35.3",
        "ex4550-32t",
        "cpe:2.3:o:juniper:junos:13.2x51:d35:*:*:*:*:*:*",
    ),
    (
        f"Juniper Networks, Inc. srx240h2 internet router, kernel JUNOS 12.3X48-D105.4, Build date: 2020-07-29 01:48:01 UTC {_COPY}",
        "Junos",
        (12, 3),
        "12.3X48-D105.4",
        "srx240h2",
        "cpe:2.3:o:juniper:junos:12.3x48:d105:*:*:*:*:*:*",
    ),
    # Legacy (<= 12.x) kernel build string, with the release repeated in the build path
    (
        "Juniper Networks, Inc. srx210he2 internet router, kernel JUNOS 12.1X44-D40.2 #0: 2014-08-28 12:20:14 UTC"
        "     builder@alaranth.juniper.net:/volume/build/junos/12.1/service/12.1X44-D40.2/obj-octeon/junos/bsd/kernels/JSRXNLE/kernel"
        " Build date: 2014-08-28 12:33:10 UTC Copyright (c) 1996-2014 Juniper Networks, Inc.",
        "Junos",
        (12, 1),
        "12.1X44-D40.2",
        "srx210he2",
        "cpe:2.3:o:juniper:junos:12.1x44:d40:*:*:*:*:*:*",
    ),
    (
        "Juniper Networks, Inc. srx650 internet router, kernel JUNOS 10.4R4.5 #0: 2011-05-06 06:14:23 UTC"
        "     builder@warth.juniper.net:/volume/build/junos/10.4/release/10.4R4.5/obj-octeon/bsd/sys/compile/JSRXNLE"
        " Build date: 2011-05-06 05:47:15 UTC Copyright (c) 1996-2011 Juniper Networks, Inc.",
        "Junos",
        (10, 4),
        "10.4R4.5",
        "srx650",
        "cpe:2.3:o:juniper:junos:10.4:r4:*:*:*:*:*:*",
    ),
    # J-series
    (
        "Juniper Networks, Inc. j6350 internet router, kernel JUNOS 9.1R2.10 #0: 2008-07-01 05:01:02 UTC"
        "     builder@wagner.juniper.net:/volume/build/junos/9.1/release/9.1R2.10/obj-i386/sys/compile/JSERIES"
        " Build date: 2008-07-01 05:10:29 UTC Copyright (c) 1996-2008 Juniper Networks, Inc.",
        "Junos",
        (9, 1),
        "9.1R2.10",
        "j6350",
        "cpe:2.3:o:juniper:junos:9.1:r2:*:*:*:*:x86:*",
    ),
    # Virtual platforms and ACX
    (
        f"Juniper Networks, Inc. vmx internet router, kernel JUNOS 23.2R2.21, Build date: 2024-03-26 22:55:18 UTC {_COPY}",
        "Junos",
        (23, 2),
        "23.2R2.21",
        "vmx",
        "cpe:2.3:o:juniper:junos:23.2:r2:*:*:*:*:*:*",
    ),
    (
        f"Juniper Networks, Inc. vsrx internet router, kernel JUNOS 23.4R2-S3.9, Build date: 2024-11-19 07:11:46 UTC {_COPY}",
        "Junos",
        (23, 4),
        "23.4R2-S3.9",
        "vsrx",
        "cpe:2.3:o:juniper:junos:23.4:r2-s3:*:*:*:*:*:*",
    ),
    (
        f"Juniper Networks, Inc. acx1100 internet router, kernel JUNOS 21.1R1.11, Build date: 2021-03-18 19:38:15 UTC {_COPY}",
        "Junos",
        (21, 1),
        "21.1R1.11",
        "acx1100",
        "cpe:2.3:o:juniper:junos:21.1:r1:*:*:*:*:*:*",
    ),
    (
        f"Juniper Networks, Inc. qfx10002-36q Ethernet Switch, kernel JUNOS 23.4R2.13, Build date: 2024-07-05 17:12:30 UTC {_COPY}",
        "Junos",
        (23, 4),
        "23.4R2.13",
        "qfx10002-36q",
        "cpe:2.3:o:juniper:junos:23.4:r2:*:*:*:*:*:*",
    ),
    # Junos OS Evolved: "-EVO" after the release, and an empty type word
    (
        "Juniper Networks, Inc. acx7348 , kernel JUNOS 24.2R2-S4.2-EVO, Copyright (c) 1996-2025 Juniper Networks, Inc.",
        "Junos OS Evolved",
        (24, 2),
        "24.2R2-S4.2-EVO",
        "acx7348",
        "cpe:2.3:o:juniper:junos_os_evolved:24.2:r2-s4:*:*:*:*:*:*",
    ),
    # JUNOScript greeting (TCP 3221); the namespace "junos/21.4R3/junos" comes before the release
    (
        '<?xml version="1.0" encoding="us-ascii"?>\n<junoscript xmlns="http://xml.juniper.net/xnm/1.1/xnm"'
        ' xmlns:junos="http://xml.juniper.net/junos/21.4R3/junos" schemaLocation="http://xml.juniper.net/junos/21.4R3/junos"'
        ' os="JUNOS" release="21.4R3-S3.4" hostname="router" version="1.0">',
        "Junos",
        (21, 4),
        "21.4R3-S3.4",
        None,
        "cpe:2.3:o:juniper:junos:21.4:r3-s3:*:*:*:*:*:*",
    ),
    (
        '<?xml version="1.0" encoding="us-ascii"?>\n<junoscript xmlns="http://xml.juniper.net/xnm/1.1/xnm"'
        ' xmlns:junos="http://xml.juniper.net/junos/15.1X49/junos"'
        ' schemaLocation="http://xml.juniper.net/junos/15.1X49/junos junos/15.1X49/junos.xsd"'
        ' os="JUNOS" release="15.1X49-D150.2" hostname="router" version="1.0">',
        "Junos",
        (15, 1),
        "15.1X49-D150.2",
        None,
        "cpe:2.3:o:juniper:junos:15.1x49:d150:*:*:*:*:*:*",
    ),
    # Telnet login banner
    (
        "--- JUNOS 21.3R1.7 built 2021-08-19 06:12:44 UTC",
        "Junos",
        (21, 3),
        "21.3R1.7",
        None,
        "cpe:2.3:o:juniper:junos:21.3:r1:*:*:*:*:*:*",
    ),
    # J-Web login page titles: product only
    (
        "Log In - Juniper Web Device Manager",
        "Junos",
        (None, None),
        None,
        None,
        "cpe:2.3:o:juniper:junos:*:*:*:*:*:*:*:*",
    ),
    ("Juniper Web Device Manager", "Junos", (None, None), None, None, "cpe:2.3:o:juniper:junos:*:*:*:*:*:*:*:*"),
    # ScreenOS SSH banner: product only
    ("SSH-2.0-NetScreen", "ScreenOS", (None, None), None, None, "cpe:2.3:o:juniper:screenos:*:*:*:*:*:*:*:*"),
]


@pytest.mark.parametrize(("text", "product", "version", "build", "model", "os_key"), LIVE)
def test_live_banners(text, product, version, build, model, os_key):
    r = normalize_os(text)
    assert r.vendor == "Juniper"
    assert r.family == "network-os"
    assert r.product == product
    assert (r.version_major, r.version_minor) == version
    assert r.version_build == build
    assert r.hw_model == model
    assert r.os_key == os_key


@pytest.mark.parametrize(
    ("release", "precision", "os_key_tail"),
    [
        ("20.4R3-S3", "patch", "20.4:r3-s3"),
        ("20.4R3-S3.4", "build", "20.4:r3-s3"),
        ("17.4R2", "patch", "17.4:r2"),
        ("15.1X49-D170", "patch", "15.1x49:d170"),
        ("15.1F6", "patch", "15.1:f6"),
        ("18.1B1.4", "build", "18.1:b1"),
    ],
)
def test_release_shapes(release, precision, os_key_tail):
    r = normalize_os(f"Junos: {release}")
    assert r.version_build == release
    assert r.precision == precision
    assert r.os_key == f"cpe:2.3:o:juniper:junos:{os_key_tail}:*:*:*:*:*:*"


def test_package_name_release_keeps_service_release():
    # "-20.4R3-S3.tgz": the ".tgz" is not a build number and doesn't cut the release short
    r = normalize_os("Junos install pkg jinstall-ex-4300-20.4R3-S3.tgz EX4300-48T")
    assert r.version_build == "20.4R3-S3"
    assert r.precision == "build"
    assert r.os_key == "cpe:2.3:o:juniper:junos:20.4:r3-s3:*:*:*:*:*:*"


def test_evo_marker_wins_over_model():
    # PTX10k is not EVO-only by model, but the -EVO suffix decides it
    r = normalize_os("Juniper Networks, Inc. ptx10001-36mr internet router, kernel JUNOS 22.2R1-S1.3-EVO")
    assert r.product == "Junos OS Evolved"
    assert r.hw_model == "ptx10001-36mr"
    assert r.os_key == "cpe:2.3:o:juniper:junos_os_evolved:22.2:r1-s1:*:*:*:*:*:*"


def test_ptx_without_evo_marker_stays_junos():
    r = normalize_os("Juniper Networks, Inc. ptx10002-60c internet router, kernel JUNOS 21.2R3-S2.9")
    assert r.product == "Junos"
    assert r.hw_model == "ptx10002-60c"


def test_acx7000_model_is_evolved_without_version():
    r = normalize_os("Junos ACX7100-48L")
    assert r.product == "Junos OS Evolved"
    assert r.hw_model == "ACX7100-48L"
    assert r.os_key == "cpe:2.3:o:juniper:junos_os_evolved:*:*:*:*:*:*:*:*"


@pytest.mark.parametrize(
    ("text", "model"),
    [
        ("Junos 15.1X49-D170 SRX300-SYS-JB", "SRX300-SYS-JB"),  # SKU suffix kept as written
        ("Junos 20.4R3 NFX250", "NFX250"),
        ("Junos 20.4R3 vQFX", "vQFX"),
        ("Junos 20.4R3 SRX100H2", "SRX100H2"),
    ],
)
def test_more_model_families(text, model):
    assert normalize_os(text).hw_model == model


@pytest.mark.parametrize(
    ("text", "version", "model", "precision", "os_key"),
    [
        # Documented ScreenOS formats (no live text on Shodan): "get system" and the version string
        (
            "Product Name: NetScreen-5GT\nSoftware Version: 6.3.0r12.0, Type: Firewall+VPN",
            (6, 3, 0),
            "NetScreen-5GT",
            "build",
            "cpe:2.3:o:juniper:screenos:6.3.0:r12:*:*:*:*:*:*",
        ),
        ("ScreenOS 6.2.0 SSG5", (6, 2, 0), "SSG5", "patch", "cpe:2.3:o:juniper:screenos:6.2.0:*:*:*:*:*:*:*"),
        ("SSH-2.0-NetScreen", (None, None, None), None, "product", "cpe:2.3:o:juniper:screenos:*:*:*:*:*:*:*:*"),
    ],
)
def test_screenos(text, version, model, precision, os_key):
    r = normalize_os(text)
    assert r.product == "ScreenOS"
    assert (r.version_major, r.version_minor, r.version_patch) == version
    assert r.hw_model == model
    assert r.precision == precision
    assert r.os_key == os_key
