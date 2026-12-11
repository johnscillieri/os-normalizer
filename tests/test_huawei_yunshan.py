"""Huawei YunShan OS (VRP's successor): sysDescr parsing and CPEs (issue #27)."""

import pytest

from os_normalizer import normalize_os

# Live SNMP sysDescr values from Shodan: all 28 banners matching "Huawei YunShan OS" on port 161, pulled
# 2026-12-05 (4 unique strings). Banner text only: no IPs, hostnames or locations.
# Fields: text, version_build, kernel_version, hw_model, evidence["series"], os_key
YUNSHAN_LIVE_CASES = [
    # 20 banners
    (
        "Huawei YunShan OS \r\nVersion 1.25.0.1 (AR5700 V600R025C00SPC100) \r\nCopyright (C) 2021-2025 Huawei Technologies Co., Ltd. \r\nHUAWEI AR5710-S8T2X",
        "V600R025C00SPC100",
        "1.25.0.1",
        "AR5710-S8T2X",
        "AR5700",
        "cpe:2.3:o:huawei:ar5700_firmware:v600r025c00spc100:*:*:*:*:*:*:*",
    ),
    # 4 banners
    (
        "Huawei YunShan OS \r\nVersion 1.24.0.1 (Eudemon V600R024C00SPC100) \r\nCopyright (C) 2021-2024 Huawei Technologies Co., Ltd. \r\nHUAWEI Eudemon9000E-X8",
        "V600R024C00SPC100",
        "1.24.0.1",
        "Eudemon9000E-X8",
        "Eudemon",
        "cpe:2.3:o:huawei:eudemon9000e_firmware:v600r024c00spc100:*:*:*:*:*:*:*",
    ),
    # 3 banners
    (
        "Huawei YunShan OS \r\nVersion 1.25.0.1 (Eudemon V600R025C00SPC100) \r\nCopyright (C) 2021-2025 Huawei Technologies Co., Ltd. \r\nHUAWEI Eudemon9000E-X8",
        "V600R025C00SPC100",
        "1.25.0.1",
        "Eudemon9000E-X8",
        "Eudemon",
        "cpe:2.3:o:huawei:eudemon9000e_firmware:v600r025c00spc100:*:*:*:*:*:*:*",
    ),
    # 1 banner
    (
        "Huawei YunShan OS \r\nVersion 1.24.0.1 (AR6700 V600R024C00SPC100) \r\nCopyright (C) 2021-2024 Huawei Technologies Co., Ltd. \r\nHUAWEI AR6710-H4T4X2Y7",
        "V600R024C00SPC100",
        "1.24.0.1",
        "AR6710-H4T4X2Y7",
        "AR6700",
        "cpe:2.3:o:huawei:ar6700_firmware:v600r024c00spc100:*:*:*:*:*:*:*",
    ),
]


@pytest.mark.parametrize(
    ("text", "build", "kernel", "model", "series", "os_key"),
    YUNSHAN_LIVE_CASES,
    ids=[f"yunshan_live_{i:02d}" for i in range(len(YUNSHAN_LIVE_CASES))],
)
def test_yunshan_live_sysdescr(text, build, kernel, model, series, os_key):
    r = normalize_os(text)
    assert r.family == "network-os"
    assert r.vendor == "Huawei"
    assert r.product == "YunShan OS"
    assert r.kernel_name == "yunshan"
    assert r.kernel_version == kernel
    assert r.version_major == 600
    assert r.version_patch == 0
    assert r.version_build == build
    assert r.build_id is None  # a sysDescr has no system software file name (#191)
    assert r.hw_model == model
    assert r.evidence.get("series") == series
    assert r.precision == "build"
    assert r.os_key == os_key


def test_yunshan_display_version_with_uptime_line():
    text = (
        "Huawei YunShan OS\n"
        "Version 1.22.0.1 (S5732-H V600R022C10SPC500)\n"
        "Copyright (C) 2021-2022 Huawei Technologies Co., Ltd.\n"
        "HUAWEI S5732-H48UM2CC uptime is 1 day, 2 hours, 3 minutes"
    )
    r = normalize_os(text)
    assert r.product == "YunShan OS"
    assert r.kernel_version == "1.22.0.1"
    assert (r.version_major, r.version_minor, r.version_patch) == (600, 22, 10)
    assert r.hw_model == "S5732-H48UM2CC"
    assert r.os_key == "cpe:2.3:o:huawei:s5700_firmware:v600r022c10spc500:*:*:*:*:*:*:*"


def test_yunshan_without_huawei_or_model():
    r = normalize_os("YunShan OS V600R022C10")
    assert r.family == "network-os"
    assert r.vendor == "Huawei"
    assert r.product == "YunShan OS"
    assert r.kernel_version is None
    assert r.hw_model is None
    assert r.precision == "patch"
    assert r.os_key == "cpe:2.3:o:huawei:yunshan_os:v600r022c10:*:*:*:*:*:*:*"


def test_vrp_banner_is_not_yunshan():
    r = normalize_os(
        "Huawei Versatile Routing Platform Software\r\nVRP (R) software, Version 8.240 (NetEngine 8000 V800R024C00SPC500)"
    )
    assert r.product == "VRP"
    assert r.kernel_name == "vrp"
    assert r.kernel_version == "8.240"
