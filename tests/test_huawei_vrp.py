"""Huawei VRP: display version / sysDescr parsing and NVD-style CPEs (issue #26)."""

import pytest

from os_normalizer import OSData, normalize_os
from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.cpe import _huawei_candidates
from os_normalizer.datastore import tables
from tests.case_utils import build_params

S5720_DISPLAY_VERSION = """\
Huawei Versatile Routing Platform Software
VRP (R) software, Version 5.170 (S5720 V200R011C10SPC500)
Copyright (C) 2000-2018 HUAWEI TECH Co., Ltd.
HUAWEI S5720-28X-SI-AC Routing Switch uptime is 0 week, 0 day, 1 hour, 2 minutes"""

CE6850_DISPLAY_VERSION = """\
Huawei Versatile Routing Platform Software
VRP (R) software, Version 8.180 (CE6850EI V200R005C10SPC800)
Copyright (C) 2012-2018 Huawei Technologies Co., Ltd.
HUAWEI CE6850-48S6Q-HI uptime is 10 days, 2 hours, 5 minutes
Patch Version: V200R005SPH005"""

AR2200_DISPLAY_VERSION = """\
Huawei Versatile Routing Platform Software
VRP (R) software, Version 5.160 (AR2200 V200R009C00SPC500)
Copyright (C) 2011-2018 HUAWEI TECH CO., LTD
Huawei AR2220E Router uptime is 2 weeks, 1 day, 3 hours, 4 minutes"""

NE40E_DISPLAY_VERSION = """\
Huawei Versatile Routing Platform Software
VRP (R) software, Version 8.191 (NE40E V800R011C10SPC100)
Copyright (C) 2012-2019 Huawei Technologies Co., Ltd.
HUAWEI NE40E-X8A uptime is 120 days, 1 hour, 0 minutes"""

USG_DISPLAY_VERSION = """\
Huawei Versatile Security Platform Software
Software Version: USG6000V1 V500R001C20SPC300 (VRP (R) Software, Version 5.170)
Copyright (C) 2014-2018 Huawei Technologies Co., Ltd.."""

S5735_SYSDESCR = (
    "Huawei Versatile Routing Platform Software VRP (R) software, Version 5.170 (S5735 V200R021C00SPC100) "
    "Copyright (C) 2000-2021 HUAWEI TECH Co., Ltd."
)

HUAWEI_CASES = [
    (
        S5720_DISPLAY_VERSION,
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=200,
            version_minor=11,
            version_patch=10,
            version_build="V200R011C10SPC500",
            kernel_name="vrp",
            kernel_version="5.170",
            hw_model="S5720-28X-SI-AC",
            build_id="V200R011C10SPC500",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={
                "hit": "network-os",
                "series": "S5720",
                "vrp_version": {"v": 200, "r": 11, "c": 10, "spc": "SPC500"},
            },
            os_key="cpe:2.3:o:huawei:s5700_firmware:v200r011c10spc500:*:*:*:*:*:*:*",
        ),
    ),
    (
        CE6850_DISPLAY_VERSION,
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=200,
            version_minor=5,
            version_patch=10,
            version_build="V200R005C10SPC800",
            kernel_name="vrp",
            kernel_version="8.180",
            hw_model="CE6850-48S6Q-HI",
            build_id="V200R005C10SPC800",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={
                "hit": "network-os",
                "patch": "V200R005SPH005",
                "series": "CE6850EI",
                "vrp_version": {"v": 200, "r": 5, "c": 10, "spc": "SPC800"},
            },
            os_key="cpe:2.3:o:huawei:cloudengine_6800_firmware:v200r005c10spc800:*:*:*:*:*:*:*",
        ),
    ),
    (
        AR2200_DISPLAY_VERSION,
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=200,
            version_minor=9,
            version_patch=0,
            version_build="V200R009C00SPC500",
            kernel_name="vrp",
            kernel_version="5.160",
            hw_model="AR2220E",
            build_id="V200R009C00SPC500",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={
                "hit": "network-os",
                "series": "AR2200",
                "vrp_version": {"v": 200, "r": 9, "c": 0, "spc": "SPC500"},
            },
            os_key="cpe:2.3:o:huawei:ar2200_firmware:v200r009c00spc500:*:*:*:*:*:*:*",
        ),
    ),
    (
        NE40E_DISPLAY_VERSION,
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=800,
            version_minor=11,
            version_patch=10,
            version_build="V800R011C10SPC100",
            kernel_name="vrp",
            kernel_version="8.191",
            hw_model="NE40E-X8A",
            build_id="V800R011C10SPC100",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={
                "hit": "network-os",
                "series": "NE40E",
                "vrp_version": {"v": 800, "r": 11, "c": 10, "spc": "SPC100"},
            },
            os_key="cpe:2.3:o:huawei:ne40e_firmware:v800r011c10spc100:*:*:*:*:*:*:*",
        ),
    ),
    (
        USG_DISPLAY_VERSION,
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=500,
            version_minor=1,
            version_patch=20,
            version_build="V500R001C20SPC300",
            kernel_name="vrp",
            kernel_version="5.170",
            hw_model="USG6000V1",
            build_id="V500R001C20SPC300",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={
                "hit": "network-os",
                "series": "USG6000V1",
                "vrp_version": {"v": 500, "r": 1, "c": 20, "spc": "SPC300"},
            },
            os_key="cpe:2.3:o:huawei:usg6000v_firmware:v500r001c20spc300:*:*:*:*:*:*:*",
        ),
    ),
    (
        S5735_SYSDESCR,
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=200,
            version_minor=21,
            version_patch=0,
            version_build="V200R021C00SPC100",
            kernel_name="vrp",
            kernel_version="5.170",
            hw_model="S5735",
            build_id="V200R021C00SPC100",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={
                "hit": "network-os",
                "series": "S5735",
                "vrp_version": {"v": 200, "r": 21, "c": 0, "spc": "SPC100"},
            },
            os_key="cpe:2.3:o:huawei:s5700_firmware:v200r021c00spc100:*:*:*:*:*:*:*",
        ),
    ),
]


@pytest.mark.parametrize(("text", "data", "expected"), build_params("huawei", HUAWEI_CASES))
def test_huawei_display_version(text: str, data: dict | None, expected: OSData) -> None:
    result = normalize_os(text, data)
    assert result == expected
    assert result.os_key == expected.os_key


# Version shapes seen in NVD's Huawei CPEs: (input, version_patch, precision, os_key version)
@pytest.mark.parametrize(
    ("version", "patch", "precision", "cpe_version"),
    [
        ("V200R011C10SPC500", 10, "build", "v200r011c10spc500"),
        ("V200R011C10", 10, "patch", "v200r011c10"),
        ("V300R001", None, "minor", "v300r001"),
        ("V800R007SPH017", None, "build", "v800r007sph017"),
        ("V200R005C10SPC800T", 10, "build", "v200r005c10spc800t"),
        ("V200R011C10SPC500PWE", 10, "build", "v200r011c10spc500pwe"),
        ("V200R007C00SPCc00", 0, "build", "v200r007c00spcc00"),
        ("V200R021C00SPC100B023", 0, "build", "v200r021c00spc100b023"),
        ("v200r011c10spc500", 10, "build", "v200r011c10spc500"),
    ],
)
def test_vrp_version_shapes(version, patch, precision, cpe_version):
    r = normalize_os(f"Huawei VRP {version} S5720-28X-SI-AC")
    assert r.version_build == version
    assert r.version_patch == patch
    assert r.precision == precision
    assert r.os_key == f"cpe:2.3:o:huawei:s5700_firmware:{cpe_version}:*:*:*:*:*:*:*"


def test_sph_part_recorded():
    r = normalize_os("Huawei NE40E V800R007SPH017")
    assert r.evidence["vrp_version"] == {"v": 800, "r": 7, "sph": "SPH017"}
    assert r.os_key == "cpe:2.3:o:huawei:ne40e_firmware:v800r007sph017:*:*:*:*:*:*:*"


# The CE6850 banner above lists the product version first and has a series/version pair, so it cannot
# tell whether the patch line is excluded. These inputs can (issue #84).
def test_patch_only_line_is_not_the_product_version():
    r = normalize_os("Huawei VRP\nPatch Version: V200R005SPH005")
    assert r.evidence["patch"] == "V200R005SPH005"
    assert "vrp_version" not in r.evidence
    assert r.version_major is None
    assert r.version_minor is None
    assert r.version_patch is None
    assert r.version_build is None
    assert r.precision == "product"
    assert r.os_key == "cpe:2.3:o:huawei:vrp:*:*:*:*:*:*:*:*"


def test_patch_line_before_product_version_does_not_override_it():
    r = normalize_os("Huawei VRP\nPatch Version: V200R005SPH005\nV200R005C10SPC800")
    assert r.evidence["patch"] == "V200R005SPH005"
    assert r.evidence["vrp_version"] == {"v": 200, "r": 5, "c": 10, "spc": "SPC800"}
    assert r.version_major == 200
    assert r.version_minor == 5
    assert r.version_patch == 10
    assert r.version_build == "V200R005C10SPC800"
    assert r.precision == "build"
    assert r.os_key == "cpe:2.3:o:huawei:vrp:v200r005c10spc800:*:*:*:*:*:*:*"


def test_detected_without_the_word_huawei():
    r = normalize_os("Versatile Security Platform Software, Software Version: USG6000V1 V500R001C20SPC300")
    assert r.vendor == "Huawei"
    assert r.os_key == "cpe:2.3:o:huawei:usg6000v_firmware:v500r001c20spc300:*:*:*:*:*:*:*"


def test_no_model_falls_back_to_vrp_token():
    r = normalize_os("Huawei AR Series Router, VRP V200R010C10SPC700")
    assert r.hw_model is None
    assert r.os_key == "cpe:2.3:o:huawei:vrp:v200r010c10spc700:*:*:*:*:*:*:*"


def test_no_version():
    r = normalize_os("Huawei VRP")
    assert r.precision == "product"
    assert r.os_key == "cpe:2.3:o:huawei:vrp:*:*:*:*:*:*:*:*"


@pytest.mark.parametrize(
    ("model", "product"),
    [
        ("S12708", "s12708_firmware"),  # exact series known
        ("S5735-L24P4S-A1", "s5700_firmware"),  # rounded to the family
        ("AR161", "ar160_firmware"),  # rounded to tens before hundreds
        ("AR1220", "ar1220_firmware"),
        ("CE6881-48S6CQ", "cloudengine_6800_firmware"),
        ("CE16808", "cloudengine_16808_firmware"),  # not in NVD: most specific candidate
    ],
)
def test_series_lookup(model, product):
    r = normalize_os(f"Huawei VRP V200R021C00SPC100 {model}")
    assert r.hw_model == model
    assert r.os_key.split(":")[4] == product


def test_series_candidates():
    series = tables().huawei_series
    assert _huawei_candidates("S5720", series) == ["s5720", "s5700"]
    assert _huawei_candidates("S5735-L24P4S-A1", series) == ["s5735", "s5730", "s5700"]
    assert _huawei_candidates("USG6000V1", series) == ["usg6000v1", "usg6000v", "usg6000"]
    assert _huawei_candidates("NetEngine 8000", series) == ["netengine_8000"]
    assert _huawei_candidates("Unknown1", series) == []


def test_edition_does_not_pick_the_edition_product():
    # s5720ei_firmware exists in NVD but only lists V200R006 releases; current ones are under s5700_firmware.
    r = normalize_os("Huawei VRP V200R011C10SPC600 S5720-56C-PWR-EI-AC")
    assert r.os_key == "cpe:2.3:o:huawei:s5700_firmware:v200r011c10spc600:*:*:*:*:*:*:*"


def test_firmware_list_is_network_gear_only():
    firmware = tables().huawei_firmware
    assert "s5700_firmware" in firmware
    assert "cloudengine_6800_firmware" in firmware
    assert all(name.endswith("_firmware") for name in firmware)
    assert "rh2288_v3_firmware" not in firmware  # servers aren't VRP devices


# Real SNMP sysDescr values (OID 1.3.6.1.2.1.1.1.0) from devices captured in LibreNMS's test suite,
# https://github.com/librenms/librenms/tree/master/tests/snmpsim (file named above each case). Kept verbatim,
# including \r\n line endings and the stray quotes some captures have; identical values are listed once.
# Fields: text, version_build, version_patch, kernel_version, hw_model, evidence["series"], precision, os_key
REAL_SYSDESCR_CASES = [
    # vrp.snmprec
    (
        "Huawei AR1220 Huawei Versatile Routing Platform Software  VRP (R) software,Version 5.120 (AR1220 V200R003C01SPC900) Copyright (C) 2011-2013 Huawei Technologies Co., Ltd",
        "V200R003C01SPC900",
        1,
        "5.120",
        "AR1220",
        "AR1220",
        "build",
        "cpe:2.3:o:huawei:ar1220_firmware:v200r003c01spc900:*:*:*:*:*:*:*",
    ),
    # vrp_1.snmprec
    (
        "VRP Software Version",
        None,
        None,
        None,
        None,
        None,
        "product",
        "cpe:2.3:o:huawei:vrp:*:*:*:*:*:*:*:*",
    ),
    # vrp_2.snmprec
    (
        "Software Version VRP",
        None,
        None,
        None,
        None,
        None,
        "product",
        "cpe:2.3:o:huawei:vrp:*:*:*:*:*:*:*:*",
    ),
    # vrp_3.snmprec
    (
        "Versatile Routing Platform Software",
        None,
        None,
        None,
        None,
        None,
        "product",
        "cpe:2.3:o:huawei:vrp:*:*:*:*:*:*:*:*",
    ),
    # vrp_4.snmprec
    (
        "S2700-9TP-EI-AC Huawei Versatile Routing Platform Software VRP (R) software,Version 5.70 (S2700 V100R006C05) Copyright (C) 2003-2013 Huawei Technologies Co., Ltd.",
        "V100R006C05",
        5,
        "5.70",
        "S2700-9TP-EI-AC",
        "S2700",
        "patch",
        "cpe:2.3:o:huawei:s2700_firmware:v100r006c05:*:*:*:*:*:*:*",
    ),
    # vrp_5720-32x-ei.snmprec
    (
        "S5720-32X-EI-24S-AC\nHuawei Versatile Routing Platform Software \r\n VRP (R) software,Version 5.170 (S5720 V200R010C00SPC600) \r\n Copyright (C) 2007 Huawei Technologies Co., Ltd.",
        "V200R010C00SPC600",
        0,
        "5.170",
        "S5720-32X-EI-24S-AC",
        "S5720",
        "build",
        "cpe:2.3:o:huawei:s5700_firmware:v200r010c00spc600:*:*:*:*:*:*:*",
    ),
    # vrp_5720-vrf.snmprec, vrp_5720.snmprec, vrp_nac.snmprec
    (
        "S5720-56C-PWR-EI-AC\nHuawei Versatile Routing Platform Software \r\n VRP (R) software,Version 5.170 (S5720 V200R010C00SPC600) \r\n Copyright (C) 2007 Huawei Technologies Co., Ltd.",
        "V200R010C00SPC600",
        0,
        "5.170",
        "S5720-56C-PWR-EI-AC",
        "S5720",
        "build",
        "cpe:2.3:o:huawei:s5700_firmware:v200r010c00spc600:*:*:*:*:*:*:*",
    ),
    # vrp_ac6605-26.snmprec
    (
        "Huawei AC6605-26-PWR Huawei Versatile Routing Platform Software  VRP (R) software,Version 5.170 (AC6605-26-PWR V200R010C00SPC500) Copyright (C) 2011-2019 Huawei Technologies Co., Ltd",
        "V200R010C00SPC500",
        0,
        "5.170",
        "AC6605-26-PWR",
        "AC6605-26-PWR",
        "build",
        "cpe:2.3:o:huawei:ac6605_firmware:v200r010c00spc500:*:*:*:*:*:*:*",
    ),
    # vrp_ar169fgwl.snmprec
    (
        "Huawei AR169FGW-L Huawei Versatile Routing Platform Software  VRP (R) software,Version 5.170 (AR160 V200R009C00SPC500) Copyright (C) 2011-2018 Huawei Technologies Co., Ltd",
        "V200R009C00SPC500",
        0,
        "5.170",
        "AR169FGW-L",
        "AR160",
        "build",
        "cpe:2.3:o:huawei:ar160_firmware:v200r009c00spc500:*:*:*:*:*:*:*",
    ),
    # vrp_ar169sfp.snmprec
    (
        "Huawei AR169F Huawei Versatile Routing Platform Software  VRP (R) software,Version 5.170 (AR160 V200R009C00SPC500) Copyright (C) 2011-2018 Huawei Technologies Co., Ltd",
        "V200R009C00SPC500",
        0,
        "5.170",
        "AR169F",
        "AR160",
        "build",
        "cpe:2.3:o:huawei:ar160_firmware:v200r009c00spc500:*:*:*:*:*:*:*",
    ),
    # vrp_ce12804-entity.snmprec, vrp_ce12804-withvrf.snmprec
    (
        "Huawei Versatile Routing Platform Software\nVRP (R) software, Version 8.150 (CE12800 V200R002C50SPC800) \r\nCopyright (C) 2012-2017 Huawei Technologies Co., Ltd. \r\nHUAWEICE12804",
        "V200R002C50SPC800",
        50,
        "8.150",
        "CE12804",
        "CE12800",
        "build",
        "cpe:2.3:o:huawei:cloudengine_12800_firmware:v200r002c50spc800:*:*:*:*:*:*:*",
    ),
    # vrp_ne.snmprec
    (
        "Huawei Versatile Routing Platform Software",
        None,
        None,
        None,
        None,
        None,
        "product",
        "cpe:2.3:o:huawei:vrp:*:*:*:*:*:*:*:*",
    ),
    # vrp_ne05e.snmprec
    (
        '"Huawei Versatile Routing Platform Software\nVRP (R) software, Version 8.220 (NE05E-SQ V800R022C00SPC600) \r\nCopyright (C) 2012-2022 Huawei Technologies Co., Ltd. \r\nHUAWEI NE05E-SQ \r\n"',
        "V800R022C00SPC600",
        0,
        "8.220",
        "NE05E-SQ",
        "NE05E-SQ",
        "build",
        "cpe:2.3:o:huawei:ne05e_firmware:v800r022c00spc600:*:*:*:*:*:*:*",
    ),
    # vrp_ne8000-m8.snmprec
    (
        "Huawei Versatile Routing Platform Software\nVRP (R) software, Version 8.200 (NetEngine 8000 V800R012C10SPC300) \r\nCopyright (C) 2012-2020 Huawei Technologies Co., Ltd. \r\nHUAWEI NetEngine 8000 M8",
        "V800R012C10SPC300",
        10,
        "8.200",
        "NetEngine 8000 M8",
        "NetEngine 8000",
        "build",
        "cpe:2.3:o:huawei:netengine_8000_firmware:v800r012c10spc300:*:*:*:*:*:*:*",
    ),
    # vrp_ne8000.snmprec
    (
        "Huawei Versatile Routing Platform Software\nVRP (R) software, Version 8.200 (NetEngine 8000 V800R012C10SPC300) \r\nCopyright (C) 2012-2020 Huawei Technologies Co., Ltd. \r\nHUAWEI NetEngine 8000 F1A-8H20Q",
        "V800R012C10SPC300",
        10,
        "8.200",
        "NetEngine 8000 F1A-8H20Q",
        "NetEngine 8000",
        "build",
        "cpe:2.3:o:huawei:netengine_8000_firmware:v800r012c10spc300:*:*:*:*:*:*:*",
    ),
    # vrp_power.snmprec
    (
        '"S5720-56C-PWR-EI-AC\nHuawei Versatile Routing Platform Software \r\n VRP (R) software,Version 5.170 (S5720 V200R019C10SPC500) \r\n Copyright (C) 2007 Huawei Technologies Co., Ltd."',
        "V200R019C10SPC500",
        10,
        "5.170",
        "S5720-56C-PWR-EI-AC",
        "S5720",
        "build",
        "cpe:2.3:o:huawei:s5700_firmware:v200r019c10spc500:*:*:*:*:*:*:*",
    ),
    # vrp_route.snmprec
    (
        "S5720-56C-PWR-EI-AC\nHuawei Versatile Routing Platform Software \r\n VRP (R) software,Version 5.170 (S5720 V200R011C10SPC600) \r\n Copyright (C) 2007 Huawei Technologies Co., Ltd.",
        "V200R011C10SPC600",
        10,
        "5.170",
        "S5720-56C-PWR-EI-AC",
        "S5720",
        "build",
        "cpe:2.3:o:huawei:s5700_firmware:v200r011c10spc600:*:*:*:*:*:*:*",
    ),
    # vrp_s5328c-ei.snmprec
    (
        '"S5328C-EI\nHuawei Versatile Routing Platform Software \r\n VRP (R) software,Version 5.110 (S5300 V200R001C00SPC300) \r\n Copyright (C) 2007 Huawei Technologies Co., Ltd."',
        "V200R001C00SPC300",
        0,
        "5.110",
        "S5328C-EI",
        "S5300",
        "build",
        "cpe:2.3:o:huawei:s5300_firmware:v200r001c00spc300:*:*:*:*:*:*:*",
    ),
    # vrp_slas.snmprec
    (
        "S5720-56C-PWR-EI-AC\nHuawei Versatile Routing Platform Software \r\n VRP (R) software,Version 5.170 (S5720 V200R019C10SPC500) \r\n Copyright (C) 2007 Huawei Technologies Co., Ltd.",
        "V200R019C10SPC500",
        10,
        "5.170",
        "S5720-56C-PWR-EI-AC",
        "S5720",
        "build",
        "cpe:2.3:o:huawei:s5700_firmware:v200r019c10spc500:*:*:*:*:*:*:*",
    ),
]


@pytest.mark.parametrize(
    ("text", "build", "patch", "kernel", "model", "series", "precision", "os_key"),
    REAL_SYSDESCR_CASES,
    ids=[f"real_{i:02d}" for i in range(len(REAL_SYSDESCR_CASES))],
)
def test_real_sysdescr(text, build, patch, kernel, model, series, precision, os_key):
    r = normalize_os(text)
    assert r.vendor == "Huawei"
    assert r.product == "VRP"
    assert r.version_build == build
    assert r.version_patch == patch
    assert r.kernel_version == kernel
    assert r.hw_model == model
    assert r.evidence.get("series") == series
    assert r.precision == precision
    assert r.os_key == os_key


# Live SNMP sysDescr values from Shodan (snmp.description of "Huawei Versatile Routing Platform" banners on
# port 161, pulled 2026-12-05; issue #31). Banner text only: no IPs, hostnames or locations. One example per
# format; the full set was 649 banners / 184 unique strings.
# Fields: text, version_build, kernel_version, hw_model, evidence["series"], evidence["patch"], os_key
LIVE_SYSDESCR_CASES = [
    # NE40E&80E series (126 banners)
    (
        "Huawei Versatile Routing Platform Software\r\nVRP (R) software, Version 5.160 (NE40E&80E V600R008C10SPC300)\r\nCopyright (C) 2000-2014 Huawei Technologies Co., Ltd.\r\nHUAWEI NE40E",
        "V600R008C10SPC300",
        "5.160",
        "NE40E",
        "NE40E&80E",
        None,
        "cpe:2.3:o:huawei:ne40e_firmware:v600r008c10spc300:*:*:*:*:*:*:*",
    ),
    # NetEngine 8000, the most common banner
    (
        "Huawei Versatile Routing Platform Software \r\nVRP (R) software, Version 8.240 (NetEngine 8000 V800R024C00SPC500) \r\nCopyright (C) 2012-2024 Huawei Technologies Co., Ltd. \r\nHUAWEI NetEngine 8000 M14",
        "V800R024C00SPC500",
        "8.240",
        "NetEngine 8000 M14",
        "NetEngine 8000",
        None,
        "cpe:2.3:o:huawei:netengine_8000_firmware:v800r024c00spc500:*:*:*:*:*:*:*",
    ),
    # series after version, no parentheses
    (
        "Huawei Versatile Routing Platform Software\r\nSoftware Version: VRP (R) Software, Version 5.170 USG6500 V500R001C60SPC500\r\nCopyright (C) 2014-2018 Huawei Technologies Co., Ltd.",
        "V500R001C60SPC500",
        "5.170",
        "USG6500",
        "USG6500",
        None,
        "cpe:2.3:o:huawei:usg6500_firmware:v500r001c60spc500:*:*:*:*:*:*:*",
    ),
    # same, older USG wording
    (
        "Huawei Versatile Routing Platform \r\nSoftware Version: VRP (R) software, Version 5.30 USG2110-F V300R001C00SPC100 \r\nCopyright (C) 2008-2012 Huawei Technologies Co., Ltd.",
        "V300R001C00SPC100",
        "5.30",
        "USG2110-F",
        "USG2110-F",
        None,
        "cpe:2.3:o:huawei:usg2100_firmware:v300r001c00spc100:*:*:*:*:*:*:*",
    ),
    # series with a space
    (
        "Huawei Versatile Routing Platform Software\r\nSoftware Version: VRP (R) Software, Version 3.30 Eudemon 1000E V100R002C01SPC200\r\nCopyright (C) 2008-2010 Huawei Technologies Co., Ltd.",
        "V100R002C01SPC200",
        "3.30",
        "Eudemon 1000E",
        "Eudemon 1000E",
        None,
        "cpe:2.3:o:huawei:eudemon1000e_firmware:v100r002c01spc200:*:*:*:*:*:*:*",
    ),
    # SBC series and a 'Patch:' line
    (
        "Huawei Versatile Routing Platform Software\r\nVRP (R) Software, Version 5.30(SBC V200R007C01SPC180)\r\nCopyright (c) 2002-2008 HUAWEI TECH CO., LTD.\r\n\r\nPatch: V200R007C01SPH192",
        "V200R007C01SPC180",
        "5.30",
        "SBC",
        "SBC",
        "V200R007C01SPH192",
        "cpe:2.3:o:huawei:sbc_firmware:v200r007c01spc180:*:*:*:*:*:*:*",
    ),
    # ME60 series
    (
        "Huawei Versatile Routing Platform Software\r\nVRP (R) software, Version 5.160 (ME60 V600R007C00SPC600)\r\nCopyright (C) 2000-2014 Huawei Technologies Co., Ltd.\r\nMultiserviceEngine 60-X8",
        "V600R007C00SPC600",
        "5.160",
        "ME60",
        "ME60",
        None,
        "cpe:2.3:o:huawei:me60_firmware:v600r007c00spc600:*:*:*:*:*:*:*",
    ),
    # ASG series
    (
        "HUAWEI Versatile Routing Platform \r\nSoftware Version: VRP (R) software, Version 5.30 ASG2100 V100R001C10SPC200 \r\nCopyright (C) 2012-2016 Huawei Technologies Co., Ltd.",
        "V100R001C10SPC200",
        "5.30",
        "ASG2100",
        "ASG2100",
        None,
        "cpe:2.3:o:huawei:asg2100_firmware:v100r001c10spc200:*:*:*:*:*:*:*",
    ),
    # MA5200G series
    (
        "Quidway MA5200G-8\r\nHuawei Versatile Routing Platform Software\r\nVRP (R) software, Version 5.30 (MA5200G V300R003C01B085)\r\nCopyright (C) 2000-2008 Huawei Technologies Co., Ltd",
        "V300R003C01B085",
        "5.30",
        "MA5200G-8",
        "MA5200G",
        None,
        "cpe:2.3:o:huawei:ma5200g_firmware:v300r003c01b085:*:*:*:*:*:*:*",
    ),
    # ATN series
    (
        "Huawei Versatile Routing Platform Software\r\nVRP (R) software, Version 5.160 (ATN V200R005C10SPC100)\r\nCopyright (C) 2014-2015 Huawei Technologies Co., Ltd.\r\nATN910B",
        "V200R005C10SPC100",
        "5.160",
        "ATN910B",
        "ATN",
        None,
        "cpe:2.3:o:huawei:atn910b_firmware:v200r005c10spc100:*:*:*:*:*:*:*",
    ),
    # glued series and version
    (
        "Huawei Versatile Routing Platform \r\nSoftware Version: VRP (R) software, Version 5.30(SVN5560V200R001C01) \r\nCopyright (C) 2008-2012 Huawei Technologies Co., Ltd",
        "V200R001C01",
        "5.30",
        "SVN5560",
        "SVN5560",
        None,
        "cpe:2.3:o:huawei:svn5560_firmware:v200r001c01:*:*:*:*:*:*:*",
    ),
    # Quidway model prefix
    (
        "Quidway S9303\r\nHuawei Versatile Routing Platform Software\r\nVRP (R) Software, Version 5.170 (S9300 V200R010C00SPC600)\r\nCopyright (c) 2000-2016 Huawei Technologies Co., Ltd",
        "V200R010C00SPC600",
        "5.170",
        "S9303",
        "S9300",
        None,
        "cpe:2.3:o:huawei:s9300_firmware:v200r010c00spc600:*:*:*:*:*:*:*",
    ),
    # '+' in the series
    (
        "Huawei AR207G-HSPA+7 Huawei Versatile Routing Platform Software  VRP (R) software,Version 5.160 (AR207G-HSPA+7 V200R007C00SPC900) Copyright (C) 2011-2016 Huawei Technologies Co., Ltd",
        "V200R007C00SPC900",
        "5.160",
        "AR207G-HSPA+7",
        "AR207G-HSPA+7",
        None,
        "cpe:2.3:o:huawei:ar200_firmware:v200r007c00spc900:*:*:*:*:*:*:*",
    ),
    # old VRP 5.20 banner
    (
        "Huawei Versatile Routing Platform Software\r\nVRP Software Version 5.20, Release 2207P02\r\nQuidway Series Router AR29-21\r\nCopyright(c) 1998-2010 Huawei Technologies Co., Ltd.",
        None,
        "5.20",
        "AR29-21",
        None,
        None,
        "cpe:2.3:o:huawei:ar29_firmware:*:*:*:*:*:*:*:*",
    ),
    # old VRP 3.10 banner
    (
        "Huawei Versatile Routing Platform Software, Software Version 3.10, Release 2107\r\nQuidway S2008TP-MI\r\nCopyright (c) 1998-2008 Huawei Technologies Co.,Ltd. All rights reserved.",
        None,
        "3.10",
        "S2008TP-MI",
        None,
        None,
        "cpe:2.3:o:huawei:s2008tp_firmware:*:*:*:*:*:*:*:*",
    ),
    # old VRP 3.10 banner, Product Version line
    (
        "Huawei Versatile Routing Platform Software Version 3.10\r\nQuidway S3552F Product Version 0020\r\nCopyright (c) 2000-2004 By HUAWEI TECH CO., LTD.\r\nCompiled Sep 14 2005 16:37:14, RELEASE SOFTWARE",
        None,
        "3.10",
        "S3552F",
        None,
        None,
        "cpe:2.3:o:huawei:s3552f_firmware:*:*:*:*:*:*:*:*",
    ),
    # no series or version string
    (
        "Huawei Versatile Routing Platform Software\r\nVRP E-200 Software Version V200R001B01D036SP02 Software.\r\nCopyright (c) 2002-2004 By 8060 Team Beijing Institute HuaWei Tech, Inc.\r\nCompiled May 27 2006 12:37:15 By E-200 GROUP",
        "V200R001B01D036SP02",
        None,
        None,
        None,
        None,
        "cpe:2.3:o:huawei:vrp:v200r001b01d036sp02:*:*:*:*:*:*:*",
    ),
]


@pytest.mark.parametrize(
    ("text", "build", "kernel", "model", "series", "patch", "os_key"),
    LIVE_SYSDESCR_CASES,
    ids=[f"live_{i:02d}" for i in range(len(LIVE_SYSDESCR_CASES))],
)
def test_live_sysdescr(text, build, kernel, model, series, patch, os_key):
    r = normalize_os(text)
    assert r.vendor == "Huawei"
    assert r.product == "VRP"
    assert r.version_build == build
    assert r.kernel_version == kernel
    assert r.hw_model == model
    assert r.evidence.get("series") == series
    assert r.evidence.get("patch") == patch
    assert r.os_key == os_key


def test_series_that_is_just_a_prefix():
    series = tables().huawei_series
    assert _huawei_candidates("SBC", series) == ["sbc"]
    assert _huawei_candidates("Eudemon", series) == ["eudemon"]
    assert _huawei_candidates("Secoway", series) == []  # starts with "S" but isn't a series
