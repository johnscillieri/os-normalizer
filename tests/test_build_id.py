"""build_id is the firmware image or package file name, and only that (issues #191, #192).

Each case uses a file name as the vendor writes it, from a public source:

- Cisco: ``show version``'s "System image file is" line. ASA names from Cisco Community threads
  (asa9-16-1-smp-k8.bin, the .SPA image asa9-16-3-23-lfbff-k8.SPA); IOS XE install mode boots
  packages.conf, which isn't an image.
- Juniper: install packages from Juniper's install guides (junos-install-mx-x86-64-17.3R3.10.tgz,
  jinstall-9.2R1.8-domestic-signed.tgz).
- Fortinet: firmware images as Fortinet's KB and checksum tool name them
  (FGT_60D-v5-build1183-FORTINET.out, FGT_101F-v7.6.0.F-build3401-FORTINET.out,
  FGT_600E-v7.2.10.M-build1706-FORTINET.out, VM images FGT_VM64_AWS-..., FortiWiFi FWF_...).
- Huawei: the .cc system software in the boot menu's Display Startup and the CloudEngine
  troubleshooting guide (AR160E-V200R009C10SPC200.cc, CE12800-V100R002C00SPC200.cc).
"""

import pytest

from os_normalizer import normalize_os


@pytest.mark.parametrize(
    ("text", "build_id"),
    [
        # Cisco
        (
            "Cisco IOS Software, C2960 Software (C2960-LANBASEK9-M), Version 15.0(2)SE11, RELEASE SOFTWARE (fc3)\n"
            'System image file is "flash:/c2960-lanbasek9-mz.150-2.SE11.bin"',
            "c2960-lanbasek9-mz.150-2.SE11.bin",
        ),
        (
            'Cisco IOS XE Software, Version 17.03.04a\nSystem image file is "bootflash:cat9k_iosxe.17.03.04a.SPA.bin"',
            "cat9k_iosxe.17.03.04a.SPA.bin",
        ),
        ('Cisco IOS XE Software, Version 17.03.04a\nSystem image file is "bootflash:packages.conf"', None),
        (
            "Cisco Nexus Operating System (NX-OS) Software\nNXOS image file is: bootflash:///nxos.9.3.10.bin",
            "nxos.9.3.10.bin",
        ),
        (
            'Cisco Adaptive Security Appliance Software Version 9.16(1)\nSystem image file is "disk0:/asa9-16-1-smp-k8.bin"',
            "asa9-16-1-smp-k8.bin",
        ),
        (
            "Cisco Adaptive Security Appliance Software Version 9.16(3)23\n"
            'System image file is "disk0:/asa9-16-3-23-lfbff-k8.SPA"',
            "asa9-16-3-23-lfbff-k8.SPA",
        ),
        # Juniper
        ("Junos: 17.3R3.10 junos-install-mx-x86-64-17.3R3.10.tgz", "junos-install-mx-x86-64-17.3R3.10.tgz"),
        ("Junos: 17.3R1.10 junos-install-mx-x86-32-17.3R1.10.tgz", "junos-install-mx-x86-32-17.3R1.10.tgz"),
        (
            "JUNOS Software Release [9.2R1.8] jinstall-9.2R1.8-domestic-signed.tgz",
            "jinstall-9.2R1.8-domestic-signed.tgz",
        ),
        ("Junos: 21.4R3-S3", None),
        # Fortinet
        (
            "FortiGate-60D v5.4.8,build1183,180109 (GA) FGT_60D-v5-build1183-FORTINET.out",
            "FGT_60D-v5-build1183-FORTINET.out",
        ),
        (
            "FortiGate-101F v7.6.0,build3401,240724 (GA.F) FGT_101F-v7.6.0.F-build3401-FORTINET.out",
            "FGT_101F-v7.6.0.F-build3401-FORTINET.out",
        ),
        (
            "FortiGate-600E v7.2.10,build1706 (GA.M) FGT_600E-v7.2.10.M-build1706-FORTINET.out",
            "FGT_600E-v7.2.10.M-build1706-FORTINET.out",
        ),
        (
            "FortiGate-VM64-AWS v7.2.5,build1517 FGT_VM64_AWS-v7.2.5.M-build1517-FORTINET.out",
            "FGT_VM64_AWS-v7.2.5.M-build1517-FORTINET.out",
        ),
        ("FortiGate-60E v6.4.9,build1966,220329 (GA)", None),
        # Huawei: the system software file, never a copy of version_build (#191)
        (
            "Huawei Versatile Routing Platform Software VRP (R) software, Version 5.160 (AR160 V200R009C10SPC200)\n"
            "Startup system software: flash:/AR160E-V200R009C10SPC200.cc",
            "AR160E-V200R009C10SPC200.cc",
        ),
        (
            "Huawei Versatile Routing Platform Software VRP (R) software, Version 8.180 (CE12800 V100R002C00SPC200)\n"
            "Current startup system software: flash:/CE12800-V100R002C00SPC200.cc",
            "CE12800-V100R002C00SPC200.cc",
        ),
        ("Huawei Versatile Routing Platform Software VRP (R) software, Version 5.170 (S5720 V200R011C10SPC500)", None),
    ],
)
def test_build_id_is_the_image_file_name(text, build_id):
    assert normalize_os(text).build_id == build_id


def test_huawei_build_id_never_copies_version_build():
    r = normalize_os(
        "Huawei Versatile Routing Platform Software VRP (R) software, Version 5.170 (S5720 V200R011C10SPC500)"
    )
    assert r.version_build == "V200R011C10SPC500"
    assert r.build_id is None


def test_fortinet_build_number_without_version_is_not_a_version_build():
    # A build number alone used to give version_build="+build.0523" (#192).
    r = normalize_os("FortiOS build0523")
    assert r.product == "FortiOS"
    assert r.version_build is None


def test_image_name_keeps_version_and_cpe():
    r = normalize_os("FortiGate-101F v7.6.0,build3401,240724 (GA.F) FGT_101F-v7.6.0.F-build3401-FORTINET.out")
    assert (r.version_major, r.version_minor, r.version_patch) == (7, 6, 0)
    assert r.version_build == "7.6.0+build.3401"
    assert r.os_key == "cpe:2.3:o:fortinet:fortios:7.6.0:*:*:*:*:*:*:*"


@pytest.mark.parametrize(
    "text", ["FortiGate-100F v7.2.7,build1600,240207 (GA.M)", "FortiGate-101F v7.6.0,build3401 (GA.F)"]
)
def test_fortios_7_release_type_suffix_keeps_ga_channel(text):
    # FortiOS 7.x adds .M (mature) or .F (feature) to the release type; the channel is still GA.
    assert normalize_os(text).channel == "GA"
