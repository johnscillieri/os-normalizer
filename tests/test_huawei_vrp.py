"""Huawei VRP: display version / sysDescr parsing and NVD-style CPEs (issue #26)."""

import pytest

from os_normalizer import OSData, normalize_os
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
            family="network-os",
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
            precision="build",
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
            family="network-os",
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
            precision="build",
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
            family="network-os",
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
            precision="build",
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
            family="network-os",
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
            precision="build",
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
            family="network-os",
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
            precision="build",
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
            family="network-os",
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
            precision="build",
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


def test_patch_version_line_is_not_the_product_version():
    r = normalize_os(CE6850_DISPLAY_VERSION)
    assert r.version_build == "V200R005C10SPC800"
    assert r.evidence["patch"] == "V200R005SPH005"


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


def test_series_and_model_edition_candidates():
    series = tables().huawei_series
    assert _huawei_candidates("S5720", "SI", series) == ["s5720si", "s5720", "s5700"]
    assert _huawei_candidates("USG6000V1", None, series) == ["usg6000v1", "usg6000v", "usg6000"]
    assert _huawei_candidates("Unknown1", None, series) == []


def test_firmware_list_is_network_gear_only():
    firmware = tables().huawei_firmware
    assert "s5700_firmware" in firmware
    assert "cloudengine_6800_firmware" in firmware
    assert all(name.endswith("_firmware") for name in firmware)
    assert "rh2288_v3_firmware" not in firmware  # servers aren't VRP devices
