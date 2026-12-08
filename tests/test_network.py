"""Network OS normalization tests."""

import pytest

from os_normalizer import OSData, normalize_os
from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.parsers.network import parse_network
from tests.case_utils import assert_osdata, build_params

NETWORK_OSDATA_CASES = [
    (
        "Cisco IOS XE Software, Version 17.9.1a (Amsterdam) C9300-24T, universalk9, c9300-universalk9.17.9.1a.SPA.bin",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Cisco",
            product="IOS XE",
            edition="universalk9",
            codename="Amsterdam",
            version_major=17,
            version_minor=9,
            version_patch=1,
            version_build="17.9.1a",
            kernel_name="ios-xe",
            hw_model="C9300-24T",
            build_id="c9300-universalk9.17.9.1a.SPA.bin",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "version_raw": "17.9.1a"},
            os_key="cpe:2.3:o:cisco:ios_xe:17.9.1a:*:universalk9:*:*:*:*:*",
        ),
    ),
    (
        "Cisco Nexus Operating System (NX-OS) Software nxos.9.3(5).bin N9K-C93180YC-FX",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Cisco",
            product="NX-OS",
            version_major=9,
            version_minor=3,
            version_patch=5,
            version_build="9.3(5)",
            kernel_name="nx-os",
            hw_model="N9K-C93180YC-FX",
            precision=PrecisionLevel.PATCH,
            confidence=0.8,
            evidence={"hit": "network-os", "version_raw": "9.3(5)"},
            os_key="cpe:2.3:o:cisco:nx-os:9.3\\(5\\):*:*:*:*:*:*:*",
        ),
    ),
    (
        "Junos: 20.4R3-S3 jinstall-ex-4300-20.4R3-S3.tgz EX4300-48T",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Juniper",
            product="Junos",
            version_major=20,
            version_minor=4,
            version_build="20.4R3-S3",
            kernel_name="junos",
            hw_model="EX4300-48T",
            build_id="jinstall-ex-4300-20.4R3-S3.tgz",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "version_raw": "20.4R3-S3", "release": "R3-S3"},
            os_key="cpe:2.3:o:juniper:junos:20.4:r3-s3:*:*:*:*:*:*",
        ),
    ),
    (
        "FortiGate-100F v7.2.7 build1600 (GA) FGT_7.2.7-build1600",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Fortinet",
            product="FortiOS",
            channel="GA",
            version_major=7,
            version_minor=2,
            version_patch=7,
            version_build="7.2.7+build.1600",
            kernel_name="fortios",
            hw_model="FG-100F",
            build_id="FGT_7.2.7-build1600",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os"},
            os_key="cpe:2.3:o:fortinet:fortios:7.2.7:*:*:*:*:*:*:*",
        ),
    ),
    (
        "Huawei VRP V800R012C00SPC500 S5720-28X-SI-AC",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=800,
            version_minor=12,
            version_patch=0,
            version_build="V800R012C00SPC500",
            kernel_name="vrp",
            hw_model="S5720-28X-SI-AC",
            build_id="V800R012C00SPC500",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "vrp_version": {"v": 800, "r": 12, "c": 0, "spc": "SPC500"}},
            os_key="cpe:2.3:o:huawei:s5700_firmware:v800r012c00spc500:*:*:*:*:*:*:*",
        ),
    ),
    (
        "NETGEAR Firmware V1.0.9.88_10.2.88 R7000",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Netgear",
            product="Firmware",
            version_major=1,
            version_minor=0,
            version_patch=9,
            version_build="1.0.9.88_10.2.88",
            kernel_name="firmware",
            hw_model="R7000",
            precision=PrecisionLevel.PATCH,
            confidence=0.8,
            evidence={"hit": "network-os"},
            os_key="cpe:2.3:o:netgear:r7000_firmware:1.0.9.88_10.2.88:*:*:*:*:*:*:*",
        ),
    ),
    # Legacy generator coverage (network vendors). Each vendor once crossed every version with every
    # model and edition (#93). One row per version is kept, rotating models and editions so each still
    # appears, plus the combinations that change the result (edition in the CPE, a model with no hw_model).
    # IOS XE: letter-suffixed (17.9.1a, 17.9.4a) and plain versions; an image name with the suffix split
    # off ("17.9.1.a"); C9300-24T and -48P; universalk9 and ipbase, which goes into the CPE edition field.
    (
        "Cisco IOS XE Software, Version 17.9.1a (Amsterdam) C9300-24T, ipbase, c9300-ipbase.17.9.1.a.SPA.bin",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Cisco",
            product="IOS XE",
            edition="ipbase",
            codename="Amsterdam",
            version_major=17,
            version_minor=9,
            version_patch=1,
            version_build="17.9.1a",
            kernel_name="ios-xe",
            hw_model="C9300-24T",
            build_id="c9300-ipbase.17.9.1.a.SPA.bin",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "version_raw": "17.9.1a"},
            os_key="cpe:2.3:o:cisco:ios_xe:17.9.1a:*:ipbase:*:*:*:*:*",
        ),
    ),
    (
        "Cisco IOS XE Software, Version 17.9.3 (Amsterdam) C9300-48P, universalk9, c9300-universalk9.17.9.3.SPA.bin",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Cisco",
            product="IOS XE",
            edition="universalk9",
            codename="Amsterdam",
            version_major=17,
            version_minor=9,
            version_patch=3,
            version_build="17.9.3",
            kernel_name="ios-xe",
            hw_model="C9300-48P",
            build_id="c9300-universalk9.17.9.3.SPA.bin",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "version_raw": "17.9.3"},
            os_key="cpe:2.3:o:cisco:ios_xe:17.9.3:*:universalk9:*:*:*:*:*",
        ),
    ),
    (
        "Cisco IOS XE Software, Version 17.9.4a (Amsterdam) C9300-48P, ipbase, c9300-ipbase.17.9.4.a.SPA.bin",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Cisco",
            product="IOS XE",
            edition="ipbase",
            codename="Amsterdam",
            version_major=17,
            version_minor=9,
            version_patch=4,
            version_build="17.9.4a",
            kernel_name="ios-xe",
            hw_model="C9300-48P",
            build_id="c9300-ipbase.17.9.4.a.SPA.bin",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "version_raw": "17.9.4a"},
            os_key="cpe:2.3:o:cisco:ios_xe:17.9.4a:*:ipbase:*:*:*:*:*",
        ),
    ),
    (
        "Cisco IOS XE Software, Version 17.6.5 (Amsterdam) C9300-24T, universalk9, c9300-universalk9.17.6.5.SPA.bin",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Cisco",
            product="IOS XE",
            edition="universalk9",
            codename="Amsterdam",
            version_major=17,
            version_minor=6,
            version_patch=5,
            version_build="17.6.5",
            kernel_name="ios-xe",
            hw_model="C9300-24T",
            build_id="c9300-universalk9.17.6.5.SPA.bin",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "version_raw": "17.6.5"},
            os_key="cpe:2.3:o:cisco:ios_xe:17.6.5:*:universalk9:*:*:*:*:*",
        ),
    ),
    (
        "Cisco Nexus Operating System (NX-OS) Software nxos.10.2(3).bin N9K-C93360YC-FX2",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Cisco",
            product="NX-OS",
            version_major=10,
            version_minor=2,
            version_patch=3,
            version_build="10.2(3)",
            kernel_name="nx-os",
            hw_model="N9K-C93360YC-FX2",
            precision=PrecisionLevel.PATCH,
            confidence=0.8,
            evidence={"hit": "network-os", "version_raw": "10.2(3)"},
            os_key="cpe:2.3:o:cisco:nx-os:10.2\\(3\\):*:*:*:*:*:*:*",
        ),
    ),
    (
        "Cisco IOS Software, C2960 Software (C2960-LANBASEK9-M), Version 15.2(7)E3, RELEASE SOFTWARE (fc1)",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Cisco",
            product="IOS",
            version_major=15,
            version_minor=2,
            version_patch=7,
            version_build="15.2(7)E3",
            kernel_name="ios",
            hw_model="C2960",
            precision=PrecisionLevel.PATCH,
            confidence=0.8,
            evidence={"hit": "network-os", "version_raw": "15.2(7)E3"},
            os_key="cpe:2.3:o:cisco:ios:15.2\\(7\\)E3:*:*:*:*:*:*:*",
        ),
    ),
    (
        "Cisco IOS Software, C2960 Software (C2960-LANBASEK9-M), Version 12.4(25d), RELEASE SOFTWARE (fc1)",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Cisco",
            product="IOS",
            version_major=12,
            version_minor=4,
            version_patch=25,
            version_build="12.4(25d)",
            kernel_name="ios",
            hw_model="C2960",
            precision=PrecisionLevel.PATCH,
            confidence=0.8,
            evidence={"hit": "network-os", "version_raw": "12.4(25d)"},
            os_key="cpe:2.3:o:cisco:ios:12.4\\(25d\\):*:*:*:*:*:*:*",
        ),
    ),
    # Junos: R-S, R-only and R1-S1 releases on EX, SRX and QFX models (an ex-4300 package on any model).
    (
        "Junos: 18.4R2-S4 jinstall-ex-4300-18.4R2-S4.tgz EX3400-24P",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Juniper",
            product="Junos",
            version_major=18,
            version_minor=4,
            version_build="18.4R2-S4",
            kernel_name="junos",
            hw_model="EX3400-24P",
            build_id="jinstall-ex-4300-18.4R2-S4.tgz",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "version_raw": "18.4R2-S4", "release": "R2-S4"},
            os_key="cpe:2.3:o:juniper:junos:18.4:r2-s4:*:*:*:*:*:*",
        ),
    ),
    (
        "Junos: 21.1R1 jinstall-ex-4300-21.1R1.tgz SRX300",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Juniper",
            product="Junos",
            version_major=21,
            version_minor=1,
            version_build="21.1R1",
            kernel_name="junos",
            hw_model="SRX300",
            build_id="jinstall-ex-4300-21.1R1.tgz",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "version_raw": "21.1R1", "release": "R1"},
            os_key="cpe:2.3:o:juniper:junos:21.1:r1:*:*:*:*:*:*",
        ),
    ),
    (
        "Junos: 19.4R3 jinstall-ex-4300-19.4R3.tgz QFX5120-48Y",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Juniper",
            product="Junos",
            version_major=19,
            version_minor=4,
            version_build="19.4R3",
            kernel_name="junos",
            hw_model="QFX5120-48Y",
            build_id="jinstall-ex-4300-19.4R3.tgz",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "version_raw": "19.4R3", "release": "R3"},
            os_key="cpe:2.3:o:juniper:junos:19.4:r3:*:*:*:*:*:*",
        ),
    ),
    (
        "Junos: 22.3R1-S1 jinstall-ex-4300-22.3R1-S1.tgz EX4300-48T",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Juniper",
            product="Junos",
            version_major=22,
            version_minor=3,
            version_build="22.3R1-S1",
            kernel_name="junos",
            hw_model="EX4300-48T",
            build_id="jinstall-ex-4300-22.3R1-S1.tgz",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "version_raw": "22.3R1-S1", "release": "R1-S1"},
            os_key="cpe:2.3:o:juniper:junos:22.3:r1-s1:*:*:*:*:*:*",
        ),
    ),
    # FortiOS: GA and Patch channels; models with (60E, 80F) and without (100F, 200E) the FGT token.
    (
        "FortiGate-60E FGT60E v7.0.13 build1520 (Patch) FGT_7.0.13-build1520",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Fortinet",
            product="FortiOS",
            channel="PATCH",
            version_major=7,
            version_minor=0,
            version_patch=13,
            version_build="7.0.13+build.1520",
            kernel_name="fortios",
            hw_model="FG-60E",
            build_id="FGT_7.0.13-build1520",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os"},
            os_key="cpe:2.3:o:fortinet:fortios:7.0.13:*:*:*:*:*:*:*",
        ),
    ),
    (
        "FortiGate-200E v6.4.14 build1960 (GA) FGT_6.4.14-build1960",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Fortinet",
            product="FortiOS",
            channel="GA",
            version_major=6,
            version_minor=4,
            version_patch=14,
            version_build="6.4.14+build.1960",
            kernel_name="fortios",
            hw_model="FG-200E",
            build_id="FGT_6.4.14-build1960",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os"},
            os_key="cpe:2.3:o:fortinet:fortios:6.4.14:*:*:*:*:*:*:*",
        ),
    ),
    (
        "FortiGate-80F FGT80F v7.4.3 build2580 (GA) FGT_7.4.3-build2580",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Fortinet",
            product="FortiOS",
            channel="GA",
            version_major=7,
            version_minor=4,
            version_patch=3,
            version_build="7.4.3+build.2580",
            kernel_name="fortios",
            hw_model="FG-80F",
            build_id="FGT_7.4.3-build2580",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os"},
            os_key="cpe:2.3:o:fortinet:fortios:7.4.3:*:*:*:*:*:*:*",
        ),
    ),
    (
        "FortiGate-100F v7.2.5 build1500 (GA) FGT_7.2.5-build1500",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Fortinet",
            product="FortiOS",
            channel="GA",
            version_major=7,
            version_minor=2,
            version_patch=5,
            version_build="7.2.5+build.1500",
            kernel_name="fortios",
            hw_model="FG-100F",
            build_id="FGT_7.2.5-build1500",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os"},
            os_key="cpe:2.3:o:fortinet:fortios:7.2.5:*:*:*:*:*:*:*",
        ),
    ),
    # Huawei VRP: each model maps to its own CPE product (S5700, CloudEngine 6800, AR1220); with and
    # without an SPC patch (no SPC gives PATCH precision); a nonzero C field (C10).
    (
        "Huawei VRP V200R019C10SPC300 S5720-28X-SI-AC",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=200,
            version_minor=19,
            version_patch=10,
            version_build="V200R019C10SPC300",
            kernel_name="vrp",
            hw_model="S5720-28X-SI-AC",
            build_id="V200R019C10SPC300",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "vrp_version": {"v": 200, "r": 19, "c": 10, "spc": "SPC300"}},
            os_key="cpe:2.3:o:huawei:s5700_firmware:v200r019c10spc300:*:*:*:*:*:*:*",
        ),
    ),
    (
        "Huawei VRP V800R012C00SPC500 CE6857-48S6C",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=800,
            version_minor=12,
            version_patch=0,
            version_build="V800R012C00SPC500",
            kernel_name="vrp",
            hw_model="CE6857-48S6C",
            build_id="V800R012C00SPC500",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "vrp_version": {"v": 800, "r": 12, "c": 0, "spc": "SPC500"}},
            os_key="cpe:2.3:o:huawei:cloudengine_6800_firmware:v800r012c00spc500:*:*:*:*:*:*:*",
        ),
    ),
    (
        "Huawei VRP V300R020C00 CE6857-48S6C",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=300,
            version_minor=20,
            version_patch=0,
            version_build="V300R020C00",
            kernel_name="vrp",
            hw_model="CE6857-48S6C",
            build_id="V300R020C00",
            precision=PrecisionLevel.PATCH,
            confidence=0.8,
            evidence={"hit": "network-os", "vrp_version": {"v": 300, "r": 20, "c": 0}},
            os_key="cpe:2.3:o:huawei:cloudengine_6800_firmware:v300r020c00:*:*:*:*:*:*:*",
        ),
    ),
    (
        "Huawei VRP V800R012C00SPC500 AR1220",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=800,
            version_minor=12,
            version_patch=0,
            version_build="V800R012C00SPC500",
            kernel_name="vrp",
            hw_model="AR1220",
            build_id="V800R012C00SPC500",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "vrp_version": {"v": 800, "r": 12, "c": 0, "spc": "SPC500"}},
            os_key="cpe:2.3:o:huawei:ar1220_firmware:v800r012c00spc500:*:*:*:*:*:*:*",
        ),
    ),
    (
        "Huawei VRP V500R021C00SPC200 AR1220",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Huawei",
            product="VRP",
            version_major=500,
            version_minor=21,
            version_patch=0,
            version_build="V500R021C00SPC200",
            kernel_name="vrp",
            hw_model="AR1220",
            build_id="V500R021C00SPC200",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            evidence={"hit": "network-os", "vrp_version": {"v": 500, "r": 21, "c": 0, "spc": "SPC200"}},
            os_key="cpe:2.3:o:huawei:ar1220_firmware:v500r021c00spc200:*:*:*:*:*:*:*",
        ),
    ),
    # Netgear: three version shapes; RAX50 keeps its full model (#83).
    (
        "NETGEAR Firmware V1.0.11.110_10.2.100 R7000",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Netgear",
            product="Firmware",
            version_major=1,
            version_minor=0,
            version_patch=11,
            version_build="1.0.11.110_10.2.100",
            kernel_name="firmware",
            hw_model="R7000",
            precision=PrecisionLevel.PATCH,
            confidence=0.8,
            evidence={"hit": "network-os"},
            os_key="cpe:2.3:o:netgear:r7000_firmware:1.0.11.110_10.2.100:*:*:*:*:*:*:*",
        ),
    ),
    (
        "NETGEAR Firmware V1.0.4.120_2.0.83 R8000",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Netgear",
            product="Firmware",
            version_major=1,
            version_minor=0,
            version_patch=4,
            version_build="1.0.4.120_2.0.83",
            kernel_name="firmware",
            hw_model="R8000",
            precision=PrecisionLevel.PATCH,
            confidence=0.8,
            evidence={"hit": "network-os"},
            os_key="cpe:2.3:o:netgear:r8000_firmware:1.0.4.120_2.0.83:*:*:*:*:*:*:*",
        ),
    ),
    (
        "NETGEAR Firmware V1.0.9.88_10.2.88 RAX50",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Netgear",
            product="Firmware",
            version_major=1,
            version_minor=0,
            version_patch=9,
            version_build="1.0.9.88_10.2.88",
            kernel_name="firmware",
            hw_model="RAX50",
            precision=PrecisionLevel.PATCH,
            confidence=0.8,
            evidence={"hit": "network-os"},
            os_key="cpe:2.3:o:netgear:rax50_firmware:1.0.9.88_10.2.88:*:*:*:*:*:*:*",
        ),
    ),
    (
        "NETGEAR Firmware V1.0.11.110_10.2.100 R6400",
        None,
        OSData(
            family=OSFamily.NETWORK,
            vendor="Netgear",
            product="Firmware",
            version_major=1,
            version_minor=0,
            version_patch=11,
            version_build="1.0.11.110_10.2.100",
            kernel_name="firmware",
            hw_model="R6400",
            precision=PrecisionLevel.PATCH,
            confidence=0.8,
            evidence={"hit": "network-os"},
            os_key="cpe:2.3:o:netgear:r6400_firmware:1.0.11.110_10.2.100:*:*:*:*:*:*:*",
        ),
    ),
]


@pytest.mark.parametrize(("text", "data", "expected"), build_params("network", NETWORK_OSDATA_CASES))
def test_network_normalize_os(text: str, data: dict | None, expected: OSData) -> None:
    """Ensure network inputs normalize into the expected OSData payloads."""
    result = normalize_os(text, data)
    assert_osdata(result, expected)


# A version ending in ")" keeps it (#65); a ")" closing surrounding text and a trailing "," or "." do not.
# The C2960 "Version 12.4(25d)," form is checked by the complete snapshot in NETWORK_OSDATA_CASES.
@pytest.mark.parametrize(
    ("text", "version_build", "os_key"),
    [
        (
            "Cisco IOS Software, C3750 Software, Version 15.0(2)",
            "15.0(2)",
            "cpe:2.3:o:cisco:ios:15.0\\(2\\):*:*:*:*:*:*:*",
        ),
        (
            "Cisco IOS Software, Version 15.2(4)M7, RELEASE SOFTWARE",
            "15.2(4)M7",
            "cpe:2.3:o:cisco:ios:15.2\\(4\\)M7:*:*:*:*:*:*:*",
        ),
        (
            "Cisco IOS Software (Version 15.0(2))",
            "15.0(2)",
            "cpe:2.3:o:cisco:ios:15.0\\(2\\):*:*:*:*:*:*:*",
        ),
        (
            "Cisco IOS Software, Version 15.0(2)SE11.",
            "15.0(2)SE11",
            "cpe:2.3:o:cisco:ios:15.0\\(2\\)SE11:*:*:*:*:*:*:*",
        ),
    ],
)
def test_cisco_ios_version_keeps_closing_paren(text: str, version_build: str, os_key: str) -> None:
    """The generic Cisco version regex keeps a version's own closing parenthesis."""
    result = normalize_os(text)
    assert result.version_build == version_build
    assert result.evidence["version_raw"] == version_build
    assert result.os_key == os_key


# Generic firmware mentions name no vendor (#77): they used to become Netgear with a Netgear CPE.
GENERIC_FIRMWARE_TEXTS = [
    "Acme firmware V1.2.3",
    "Firmware V2.0.1 build 5",
    "Unknown router, firmware v1.4.2",
    "Printer firmware version 3.1",
    "ACME-CAM firmware: V5.6.7_1.0.2",
]


@pytest.mark.parametrize("text", GENERIC_FIRMWARE_TEXTS)
def test_generic_firmware_is_unknown_not_netgear(text: str) -> None:
    r = normalize_os(text)
    # Fallback: no family, vendor or product; no os_key, as for any unrecognized text (#102).
    assert r.family is None
    assert r.vendor is None
    assert r.product is None
    assert r.precision == "unknown"
    assert r.os_key is None


@pytest.mark.parametrize("text", GENERIC_FIRMWARE_TEXTS)
def test_network_dispatch_keeps_generic_firmware_coarse(text: str) -> None:
    # Reached with the network family already known, a firmware mention still names no vendor.
    r = parse_network(text, None, OSData(family=OSFamily.NETWORK))
    assert r.vendor == "Unknown-Network"
    assert r.product == "Network OS"
    assert r.precision == "family"


@pytest.mark.parametrize(
    ("text", "vendor"),
    [
        ("Cisco IOS Software, firmware V15.2.4", "Cisco"),
        ("MikroTik RouterOS 7.14.3, current-firmware: 7.14.3", "MikroTik"),
        ("netgear R7000", "Netgear"),
    ],
)
def test_firmware_mention_keeps_vendor_signal(text: str, vendor: str) -> None:
    r = normalize_os(text)
    assert r.family == "network-os"
    assert r.vendor == vendor


# Netgear hw_model is the full model token as written (#83), for the families in NETGEAR_MODEL_RE.
# RAX50 used to give None: only R or N followed by three or four digits was read.
@pytest.mark.parametrize(
    ("text", "hw_model"),
    [
        ("NETGEAR Firmware V1.0.9.88_10.2.88 R7000", "R7000"),
        ("NETGEAR Firmware V1.0.9.88_10.2.88 RAX50", "RAX50"),
        ("NETGEAR RAX120 V1.2.3.28", "RAX120"),
        ("NETGEAR RAXE500 Firmware V1.2.9.22", "RAXE500"),
        ("NETGEAR RS700S", "RS700S"),
        ("NETGEAR R7000P", "R7000P"),
        ("NETGEAR R6400v2 Firmware V1.0.4.122_10.0.95", "R6400v2"),
        ("NETGEAR Orbi RBR50", "RBR50"),
        ("NETGEAR Orbi RBK752", "RBK752"),
        ("NETGEAR CBR40", "CBR40"),
        ("NETGEAR CAX80", "CAX80"),
        ("NETGEAR C7000v2", "C7000v2"),
        ("NETGEAR D7000", "D7000"),
        ("NETGEAR XR500", "XR500"),
        ("NETGEAR MR60", "MR60"),
        ("NETGEAR MK62", "MK62"),
        ("NETGEAR EX7000", "EX7000"),
        ("NETGEAR EAX80", "EAX80"),
        ("NETGEAR LAX20", "LAX20"),
        ("NETGEAR LBR20", "LBR20"),
        ("NETGEAR WNR2000v5", "WNR2000v5"),
        ("NETGEAR WNDR4300", "WNDR4300"),
        ("NETGEAR WAX610", "WAX610"),
        ("NETGEAR WAC104", "WAC104"),
        ("NETGEAR N300", "N300"),
        ("netgear r7000", "r7000"),  # case kept
        # Surrounding punctuation is not part of the model.
        ("NETGEAR (RAX50), Firmware V1.0.9.88_10.2.88", "RAX50"),
        ("NETGEAR model=RAX50; fw=V1.0.9.88_10.2.88", "RAX50"),
        ("NETGEAR RAX50-V1.0.9.88_10.2.88.chk", "RAX50"),
        ("NETGEAR R7000.", "R7000"),
        # An N speed class gives way to the real model.
        ("NETGEAR N300 WiFi Router WNR2000", "WNR2000"),
        # Not models: no model, too few or too many digits, joined to other text, serial ports.
        ("NETGEAR Firmware V1.0.9.88_10.2.88", None),
        ("NETGEAR R70", None),
        ("NETGEAR R12345", None),
        ("NETGEAR RAX5", None),
        ("NETGEAR XRAX50", None),
        ("NETGEAR RAX50X1", None),
        ("NETGEAR ABCR7000", None),
        ("NETGEAR console RS232", None),
        ("NETGEAR RS485", None),
    ],
)
def test_netgear_hw_model(text: str, hw_model: str | None) -> None:
    r = normalize_os(text)
    assert r.vendor == "Netgear"
    assert r.hw_model == hw_model


# A model token alone names no vendor: without "netgear" the text stays unknown (#77, #83).
@pytest.mark.parametrize("text", ["RAX50", "Firmware V1.0.9.88_10.2.88 RAX50", "Router R7000 firmware v1.0.4"])
def test_netgear_model_alone_is_not_netgear(text: str) -> None:
    r = normalize_os(text)
    assert r.vendor is None
    assert r.hw_model is None
    assert r.os_key is None  # unrecognized text has no os_key (#102)


# Netgear banners seen on Shodan (#147): ProSAFE switch sysDescr (which never says "NETGEAR"),
# switch and router HTTP titles, Basic-auth realms and UPnP descriptions. os_key follows NVD's
# per-model product (gs724tv4_firmware, r7000_firmware); netgear:firmware is only for no model.
NETGEAR_UPNP = (
    "HTTP/1.1 200 OK\r\nCache-Control: max-age=120\r\nST: upnp:rootdevice\r\nServer: proavpnpd/1.0\r\n"
    "Location: http://192.0.2.10:8080/rootDesc.xml\r\n\r\nUPnP Device:\n"
    "  Device Type: urn:schemas-upnp-org:device:InternetGatewayDevice:1\n"
    "  Friendly Name: M4300-8X8F-746200\n"
    "  Model Name: M4300-8X8F ProSAFE 8-port 10GBASE-T and 8-port 10G SFP+\n"
    "  Model Number: M4300-8X8F\n"
    "  Model Description: NETGEAR Switch\n"
    "  Manufacturer: NETGEAR\n"
)


@pytest.mark.parametrize(
    ("text", "hw_model", "version_build", "os_key"),
    [
        # SNMP sysDescr: model, ProSafe, description, firmware and boot code.
        (
            "GS724Tv4 ProSafe 24-port Gigabit Ethernet Smart Switch, 6.3.1.19, B1.0.0.4",
            "GS724Tv4",
            "6.3.1.19",
            "cpe:2.3:o:netgear:gs724tv4_firmware:6.3.1.19:*:*:*:*:*:*:*",
        ),
        (
            "M4100-26G-POE ProSafe 24-port Gigabit L2+ Intelligent Edge PoE Managed Switch, 10.0.1.16, B1.0.0.9",
            "M4100-26G-POE",
            "10.0.1.16",
            "cpe:2.3:o:netgear:m4100-26g-poe_firmware:10.0.1.16:*:*:*:*:*:*:*",
        ),
        (
            "S3300-28X ProSAFE 24-Port Gigabit Stackable Smart Switch with 4 10G uplinks, 6.4.0.19, B1.0.0.10",
            "S3300-28X",
            "6.4.0.19",
            "cpe:2.3:o:netgear:s3300-28x_firmware:6.4.0.19:*:*:*:*:*:*:*",
        ),
        (
            "XS712T ProSafe 12-Port 10 Gigabit Ethernet (10GbE) Smart Switch, 6.1.0.33, B6.1.0.3",
            "XS712T",
            "6.1.0.33",
            "cpe:2.3:o:netgear:xs712t_firmware:6.1.0.33:*:*:*:*:*:*:*",
        ),
        (
            "M5300-28GF3 ProSafe 24-port Gigabit Fiber L3 with 10 Gigabit Stacking, 11.0.0.23, B1.0.0.5",
            "M5300-28GF3",
            "11.0.0.23",
            "cpe:2.3:o:netgear:m5300-28gf3_firmware:11.0.0.23:*:*:*:*:*:*:*",
        ),
        ("GSM7248V2 - ProSafe 48G", "GSM7248V2", None, "cpe:2.3:o:netgear:gsm7248v2_firmware:*:*:*:*:*:*:*:*"),
        ("WC9500 ProSafe Wireless LAN Controller", "WC9500", None, "cpe:2.3:o:netgear:wc9500_firmware:*:*:*:*:*:*:*:*"),
        # Some smart switches answer with the bare model as the whole sysDescr.
        ("GS110TP", "GS110TP", None, "cpe:2.3:o:netgear:gs110tp_firmware:*:*:*:*:*:*:*:*"),
        ("GS108Tv2", "GS108Tv2", None, "cpe:2.3:o:netgear:gs108tv2_firmware:*:*:*:*:*:*:*:*"),
        # HTTP titles.
        ("NETGEAR GS748Tv5", "GS748Tv5", None, "cpe:2.3:o:netgear:gs748tv5_firmware:*:*:*:*:*:*:*:*"),
        ("NETGEAR GS108PEv3", "GS108PEv3", None, "cpe:2.3:o:netgear:gs108pev3_firmware:*:*:*:*:*:*:*:*"),
        ("NETGEAR GS728TPP", "GS728TPP", None, "cpe:2.3:o:netgear:gs728tpp_firmware:*:*:*:*:*:*:*:*"),
        ("NETGEAR M4300-8X8F", "M4300-8X8F", None, "cpe:2.3:o:netgear:m4300-8x8f_firmware:*:*:*:*:*:*:*:*"),
        ("NETGEAR M5300-52G3", "M5300-52G3", None, "cpe:2.3:o:netgear:m5300-52g3_firmware:*:*:*:*:*:*:*:*"),
        ("Netgear WC7500", "WC7500", None, "cpe:2.3:o:netgear:wc7500_firmware:*:*:*:*:*:*:*:*"),
        ("NETGEAR WAC510", "WAC510", None, "cpe:2.3:o:netgear:wac510_firmware:*:*:*:*:*:*:*:*"),
        ("NETGEAR Router R6850", "R6850", None, "cpe:2.3:o:netgear:r6850_firmware:*:*:*:*:*:*:*:*"),
        ("NETGEAR Router DGND3700v2", "DGND3700v2", None, "cpe:2.3:o:netgear:dgnd3700v2_firmware:*:*:*:*:*:*:*:*"),
        # Basic-auth realms.
        (
            'HTTP/1.0 401 Unauthorized\r\nWWW-Authenticate: Basic realm="NETGEAR R6400v2"\r\n',
            "R6400v2",
            None,
            "cpe:2.3:o:netgear:r6400v2_firmware:*:*:*:*:*:*:*:*",
        ),
        (
            'HTTP/1.1 401 Unauthorized\r\nWWW-Authenticate: Basic realm="NETGEAR C6300v2"\r\nServer: lighttpd\r\n',
            "C6300v2",
            None,
            "cpe:2.3:o:netgear:c6300v2_firmware:*:*:*:*:*:*:*:*",
        ),
        # UPnP: the Model Number wins over a Friendly Name with a MAC suffix.
        (NETGEAR_UPNP, "M4300-8X8F", None, "cpe:2.3:o:netgear:m4300-8x8f_firmware:*:*:*:*:*:*:*:*"),
        # Netgear named, no model: product precision and the generic key.
        ("Netgear Prosafe Plus Switch", None, None, "cpe:2.3:o:netgear:firmware:*:*:*:*:*:*:*:*"),
        (
            "NETGEAR ProSafe&#8482; - NETGEAR Configuration Manager Login",
            None,
            None,
            "cpe:2.3:o:netgear:firmware:*:*:*:*:*:*:*:*",
        ),
        (
            'HTTP/1.1 401 Unauthorized\r\nServer: uhttpd/1.0.0\r\nWWW-Authenticate: Basic realm="NETGEAR Orbi"\r\n',
            None,
            None,
            "cpe:2.3:o:netgear:firmware:*:*:*:*:*:*:*:*",
        ),
    ],
)
def test_netgear_shodan_banners(text: str, hw_model: str | None, version_build: str | None, os_key: str) -> None:
    r = normalize_os(text)
    assert r.family == OSFamily.NETWORK
    assert r.vendor == "Netgear"
    assert r.product == "Firmware"
    assert r.hw_model == hw_model
    assert r.version_build == version_build
    assert r.os_key == os_key
    assert r.precision == (PrecisionLevel.PRODUCT if version_build is None else PrecisionLevel.PATCH)


def test_netgear_prosafe_sysdescr_full() -> None:
    text = "GS724Tv4 ProSafe 24-port Gigabit Ethernet Smart Switch, 6.3.1.19, B1.0.0.4"
    assert normalize_os(text) == OSData(
        family=OSFamily.NETWORK,
        vendor="Netgear",
        product="Firmware",
        version_major=6,
        version_minor=3,
        version_patch=1,
        version_build="6.3.1.19",
        kernel_name="firmware",
        hw_model="GS724Tv4",
        precision=PrecisionLevel.PATCH,
        confidence=0.8,
        evidence={"hit": "network-os", "boot_version": "1.0.0.4"},
        os_key="cpe:2.3:o:netgear:gs724tv4_firmware:6.3.1.19:*:*:*:*:*:*:*",
    )


# Not Netgear: "ProSafe" without a Netgear model is another company's name, a bare M/S-series token
# may be another vendor's switch (Huawei S5735), and switch descriptions without a vendor stay unknown.
# Shodan labels the TP-Link FTP banner and the bare telnet prompt "Netgear broadband router", but
# neither names a vendor.
@pytest.mark.parametrize(
    "text",
    [
        "ProSafe Training School - First Aid & Workplace Safety Training",
        "ProSafe Mail Sign In",
        "S5735-L24T4S-A",
        "M4300-8X8F",
        "24-Port Gigabit Smart Switch with PoE and 4 SFP uplinks",
        "220 TP-LINK FTP version 1.0 ready at Tue Dec  8 14:46:20 2026\r\n530 Login failed.\r\n",
        "\r\nPassword: ",
        "GS110TP switch in rack 4",
        # "ReadyNAS" without "OS" may be a host name on another vendor's NAS (#171).
        "ReadyNas - Synology DiskStation",
        "ReadyNAS",
    ],
)
def test_not_netgear_banners(text: str) -> None:
    assert normalize_os(text).vendor != "Netgear"


# DD-WRT on a Netgear board (#147): the firmware is DD-WRT, not Netgear's. NVD versions DD-WRT by
# SVN revision (cpe:2.3:o:dd-wrt:dd-wrt:48599).
DDWRT_R7000 = (
    "\r\r\nDD-WRT v3.0-r44715 std (c) 2020 NewMedia-NET GmbH\r\nRelease: 11/03/20\r\n"
    "Board: Netgear R7000\r\n\r\nrouter login: "
)


def test_ddwrt_on_netgear_board() -> None:
    r = normalize_os(DDWRT_R7000)
    assert r == OSData(
        family=OSFamily.NETWORK,
        vendor="DD-WRT",
        product="DD-WRT",
        version_major=3,
        version_minor=0,
        version_build="r44715",
        hw_model="R7000",
        precision=PrecisionLevel.BUILD,
        confidence=0.85,
        evidence={"hit": "network-os", "revision": "44715", "board": "Netgear R7000"},
        os_key="cpe:2.3:o:dd-wrt:dd-wrt:44715:*:*:*:*:*:*:*",
    )


@pytest.mark.parametrize(
    ("text", "hw_model", "os_key"),
    [
        (
            "DD-WRT v3.0-r47608 std (c) 2021 NewMedia-NET GmbH\r\nRelease: 10/28/21\r\nBoard: Netgear R6700 v3\r\n",
            "R6700 v3",
            "cpe:2.3:o:dd-wrt:dd-wrt:47608:*:*:*:*:*:*:*",
        ),
        (
            "DD-WRT v3.0-r40270M kongat (c) 2019 NewMedia-NET GmbH\r\nRelease: 07/11/19\r\nBoard: Netgear R7800\r\n",
            "R7800",
            "cpe:2.3:o:dd-wrt:dd-wrt:40270:*:*:*:*:*:*:*",
        ),
        (
            "DD-WRT v3.0-r52894 std (c) 2023 NewMedia-NET GmbH\r\nRelease: 06/06/23\r\nBoard: Linksys WRT54G\r\n",
            "WRT54G",
            "cpe:2.3:o:dd-wrt:dd-wrt:52894:*:*:*:*:*:*:*",
        ),
        ("DD-WRT", None, "cpe:2.3:o:dd-wrt:dd-wrt:*:*:*:*:*:*:*:*"),
    ],
)
def test_ddwrt_banners(text: str, hw_model: str | None, os_key: str) -> None:
    r = normalize_os(text)
    assert r.vendor == "DD-WRT"
    assert r.hw_model == hw_model
    assert r.os_key == os_key


# ReadyNAS is a NAS, not router firmware (#147). FTP banners carry a host name, never a model.
@pytest.mark.parametrize(
    ("text", "version_build", "os_key"),
    [
        (
            "220 ProFTPD Server (NETGEAR ReadyNAS) [ReadyNAS-422]\r\n",
            None,
            "cpe:2.3:o:netgear:readynas_os:*:*:*:*:*:*:*:*",
        ),
        (
            "220 ProFTPD 1.3.3g Server (NETGEAR ReadyNAS) [nas]\r\n",
            None,
            "cpe:2.3:o:netgear:readynas_os:*:*:*:*:*:*:*:*",
        ),
        ("NETGEAR ReadyNAS", None, "cpe:2.3:o:netgear:readynas_os:*:*:*:*:*:*:*:*"),
        ("NETGEAR ReadyNAS OS 6.10.8", "6.10.8", "cpe:2.3:o:netgear:readynas_os:6.10.8:*:*:*:*:*:*:*"),
        ("NETGEAR ReadyNAS OS 6.10", "6.10", "cpe:2.3:o:netgear:readynas_os:6.10:*:*:*:*:*:*:*"),
        # The live SNMP sysDescr never says "NETGEAR" (#171).
        ("ReadyNAS OS", None, "cpe:2.3:o:netgear:readynas_os:*:*:*:*:*:*:*:*"),
        ("ReadyNAS OS 6.10.8", "6.10.8", "cpe:2.3:o:netgear:readynas_os:6.10.8:*:*:*:*:*:*:*"),
    ],
)
def test_netgear_readynas(text: str, version_build: str | None, os_key: str) -> None:
    r = normalize_os(text)
    assert r.vendor == "Netgear"
    assert r.product == "ReadyNAS OS"
    assert r.hw_model is None
    assert r.version_build == version_build
    assert r.os_key == os_key


# Netgear precision follows the version's parts (#166). Only ReadyNAS takes a two-part version; the
# router and switch patterns need three or four parts, and no pattern takes a one-part version.
@pytest.mark.parametrize(
    ("text", "version", "precision"),
    [
        ("NETGEAR ReadyNAS", (None, None, None), PrecisionLevel.PRODUCT),
        ("ReadyNAS OS", (None, None, None), PrecisionLevel.PRODUCT),
        ("NETGEAR ReadyNAS OS 6.10", (6, 10, None), PrecisionLevel.MINOR),
        ("NETGEAR ReadyNAS OS 6.10.8", (6, 10, 8), PrecisionLevel.PATCH),
        ("NETGEAR Firmware V1.0.9.88_10.2.88 R7000", (1, 0, 9), PrecisionLevel.PATCH),
        ("GS724Tv4 ProSafe 24-port Gigabit Ethernet Smart Switch, 6.3.1.19, B1.0.0.4", (6, 3, 1), PrecisionLevel.PATCH),
        # A two-part "V1.2" is not a firmware version to the router pattern, so precision stays PRODUCT.
        ("NETGEAR R7000 V1.2", (None, None, None), PrecisionLevel.PRODUCT),
    ],
)
def test_netgear_precision(text: str, version: tuple[int | None, ...], precision: PrecisionLevel) -> None:
    r = normalize_os(text)
    assert r.vendor == "Netgear"
    assert (r.version_major, r.version_minor, r.version_patch) == version
    assert r.precision == precision


# Called directly with no family, every vendor branch of parse_network fills in OSFamily.NETWORK.
# normalize_os always sets the family before dispatch, so only direct callers rely on this (#170).
@pytest.mark.parametrize(
    ("text", "vendor"),
    [
        ("MikroTik RouterOS 7.12", "MikroTik"),
        ("sw-version: 10.2.4\nmodel: PA-3220\nfamily: 3200", "Palo Alto Networks"),
        ("Cisco IOS XE Software, Version 17.9.4a", "Cisco"),
        ("JUNOS 20.4R3-S3", "Juniper"),
        ("FortiGate-60F v7.2.5,build1517", "Fortinet"),
        ("Huawei Versatile Routing Platform Software VRP (R) software, Version 8.180", "Huawei"),
        ("DD-WRT v3.0-r44715 std (11/03/20)", "DD-WRT"),
        ("NETGEAR Firmware V1.0.9.88_10.2.88 R7000", "Netgear"),
        ("some unknown switch banner", "Unknown-Network"),
    ],
)
def test_parse_network_defaults_missing_family(text: str, vendor: str) -> None:
    r = parse_network(text, None, OSData())
    assert r.vendor == vendor
    assert r.family is OSFamily.NETWORK


# hw_model keeps the full Junos model token, not just the series (#82). QFX models used to be
# cut at the first hyphen (QFX5120-48Y gave QFX5120), and EX models with a letter or more than one
# suffix (EX2300-C-12P, EX4300-48MP) or none (EX9208) were missed or cut.
@pytest.mark.parametrize(
    ("model_text", "hw_model"),
    [
        ("QFX5120-48Y", "QFX5120-48Y"),
        ("QFX5120-48Y-8C", "QFX5120-48Y-8C"),
        ("QFX5100-48S-6Q", "QFX5100-48S-6Q"),
        ("QFX10002-36Q", "QFX10002-36Q"),
        ("EX4300-48T", "EX4300-48T"),
        ("EX4300-48MP", "EX4300-48MP"),
        ("EX4300-48T-AFI", "EX4300-48T-AFI"),
        ("EX2300-C-12P", "EX2300-C-12P"),
        ("EX9208", "EX9208"),
        ("SRX300", "SRX300"),
        ("SRX550M", "SRX550M"),
        ("SRX320-POE", "SRX320-POE"),
        ("MX960", "MX960"),
        ("MX10003", "MX10003"),
        # `show version` prints the model in lowercase; it is kept as written.
        ("Model: qfx5120-48y-8c", "qfx5120-48y-8c"),
        # Surrounding punctuation and text are not part of the model.
        ("(QFX5120-48Y)", "QFX5120-48Y"),
        ("QFX5120-48Y, chassis", "QFX5120-48Y"),
        ("QFX5120-48Y- spare", "QFX5120-48Y"),
    ],
)
def test_juniper_hw_model_keeps_full_model(model_text: str, hw_model: str) -> None:
    r = normalize_os(f"Junos: 20.4R3-S3 jinstall-qfx-5e-20.4R3-S3.tgz {model_text}")
    assert r.hw_model == hw_model
    # Model extraction leaves the version, package, precision and CPE alone.
    assert r.version_build == "20.4R3-S3"
    assert r.build_id == "jinstall-qfx-5e-20.4R3-S3.tgz"
    assert r.precision == "build"
    assert r.os_key == "cpe:2.3:o:juniper:junos:20.4:r3-s3:*:*:*:*:*:*"


def test_juniper_package_name_is_not_a_model() -> None:
    # `ex-4300` in the jinstall package names the image family, not the device model.
    r = normalize_os("Junos: 20.4R3-S3 jinstall-ex-4300-20.4R3-S3.tgz")
    assert r.hw_model is None


def test_readynas_bare_sysdescr_family() -> None:
    # The whole SNMP sysDescr of a ReadyNAS on Shodan is "ReadyNAS OS" (#171).
    r = normalize_os("ReadyNAS OS")
    assert r.family == OSFamily.NETWORK
    assert r.vendor == "Netgear"
    assert r.product == "ReadyNAS OS"
    assert r.precision == PrecisionLevel.PRODUCT
