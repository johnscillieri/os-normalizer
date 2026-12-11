"""VMware ESXi normalization tests."""

import pytest

from os_normalizer import OSData, OSFamily, PrecisionLevel, normalize_os
from tests.case_utils import assert_osdata, build_params

ESXI_CASES = [
    (
        "VMkernel esx-prod03 7.0.3 #20842708 SMP Release build-20842708 Oct 24 2023 03:17:39 x86_64 x86_64 x86_64",
        {},
        OSData(
            family=OSFamily.ESXI,
            vendor="VMware",
            product="VMware ESXi",
            version_major=7,
            version_minor=0,
            version_patch=3,
            version_build="20842708",
            kernel_name="vmkernel",
            kernel_version="7.0.3",
            arch="x86_64",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            release="Update 3i",
            evidence={"hit": "esxi", "release": "Update 3i", "release_name": "ESXi 7.0 Update 3i"},
            os_key="cpe:2.3:o:vmware:esxi:7.0:update_3i:*:*:*:*:x64:*",
        ),
    ),
    (
        "VMware ESXi 8.0.1 build-22088125",
        {},
        OSData(
            family=OSFamily.ESXI,
            vendor="VMware",
            product="VMware ESXi",
            version_major=8,
            version_minor=0,
            version_patch=1,
            version_build="22088125",
            kernel_name="vmkernel",
            kernel_version="8.0.1",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            release="Update 1c",
            evidence={"hit": "esxi", "release": "Update 1c", "release_name": "ESXi 8.0 Update 1c"},
            os_key="cpe:2.3:o:vmware:esxi:8.0:update_1c:*:*:*:*:*:*",
        ),
    ),
    (
        "Product: VMware ESXi\nVersion: 7.0.3\nBuild: 20842708\nUpdate: 3",
        {},
        OSData(
            family=OSFamily.ESXI,
            vendor="VMware",
            product="VMware ESXi",
            version_major=7,
            version_minor=0,
            version_patch=3,
            version_build="20842708",
            kernel_name="vmkernel",
            kernel_version="7.0.3",
            release="Update 3i",
            precision=PrecisionLevel.BUILD,
            confidence=0.85,
            # "Update: 3" alone can't tell Update 3 from 3i; the build can (data/vmware.toml).
            evidence={"hit": "esxi", "release": "Update 3i", "release_name": "ESXi 7.0 Update 3i"},
            os_key="cpe:2.3:o:vmware:esxi:7.0:update_3i:*:*:*:*:*:*",
        ),
    ),
]


@pytest.mark.parametrize(("text", "data", "expected"), build_params("esxi", ESXI_CASES))
def test_esxi_normalization(text: str, data: dict | None, expected: OSData) -> None:
    result = normalize_os(text, data)
    assert_osdata(result, expected)


# One real string per format. Network formats are from Shodan (2026-12-06), text only: the /sdk
# summary is Shodan's rendering of the SOAP AboutInfo plus the host's Alternate Names list.
# Columns: text, (major, minor, patch), build, product, release, os_key.
LIVE_CASES = [
    # SNMP sysDescr
    (
        "VMware ESXi 8.0.3 build-24677879 VMware, Inc. x86_64",
        (8, 0, 3),
        "24677879",
        "VMware ESXi",
        "Update 3e",
        "cpe:2.3:o:vmware:esxi:8.0:update_3e:*:*:*:*:x64:*",
    ),
    # SNMP sysDescr, classic ESX (service console) is its own NVD product
    (
        "VMware ESX 4.1.0 build-348481 VMware, Inc. x86_64",
        (4, 1, 0),
        "348481",
        "VMware ESX",
        None,
        "cpe:2.3:o:vmware:esx:4.1:*:*:*:*:*:x64:*",
    ),
    # /sdk summary, 7.0+: NVD's update_<level>
    (
        "VMware ESXi:\n  Full Name: VMware ESXi 8.0.2 build-23305546\n  Name: VMware ESXi\n  Version: 8.0.2\n"
        "  Build: 23305546\n  OS Type: vmnix-x86\n  Product Line Id: embeddedEsx\n  Vendor: VMware, Inc.\n"
        "  API Type: HostAgent\n  API Version: 8.0.2.0\n  Locale Build: 000\n  Locale Version: INTL\n"
        "  License Product Name: VMware ESX Server\n  License Product Version: 8.0\n  Alternate Names:\n"
        "    ESXi 8.0 Update 2b\n    ESXi 8.0.2 P03\n  Release Date: 2024-02-29T00:00:00",
        (8, 0, 2),
        "23305546",
        "VMware ESXi",
        "Update 2b",
        "cpe:2.3:o:vmware:esxi:8.0:update_2b:*:*:*:*:*:*",
    ),
    (
        "VMware ESXi:\n  Full Name: VMware ESXi 7.0.3 build-21424296\n  Name: VMware ESXi\n  Version: 7.0.3\n"
        "  Build: 21424296\n  OS Type: vmnix-x86\n  Product Line Id: embeddedEsx\n  Vendor: VMware, Inc.\n"
        "  API Type: HostAgent\n  API Version: 7.0.3.0\n  Locale Build: 000\n  Locale Version: INTL\n"
        "  Alternate Names:\n    ESXi 7.0 Update 3l\n    ESXi 7.0.3 P07\n  Release Date: 2023-03-30T00:00:00",
        (7, 0, 3),
        "21424296",
        "VMware ESXi",
        "Update 3l",
        "cpe:2.3:o:vmware:esxi:7.0:update_3l:*:*:*:*:*:*",
    ),
    # lettered patch release: NVD esxi:8.0:b
    (
        "VMware ESXi:\n  Full Name: VMware ESXi 8.0.0 build-21203435\n  Name: VMware ESXi\n  Version: 8.0.0\n"
        "  Build: 21203435\n  OS Type: vmnix-x86\n  Product Line Id: embeddedEsx\n  Vendor: VMware, Inc.\n"
        "  API Type: HostAgent\n  API Version: 8.0.0.2\n  Locale Build: 000\n  Locale Version: INTL\n"
        "  Alternate Names:\n    ESXi 8.0.0 P01\n    ESXi 8.0b\n  Release Date: 2023-02-14T00:00:00",
        (8, 0, 0),
        "21203435",
        "VMware ESXi",
        "8.0b",
        "cpe:2.3:o:vmware:esxi:8.0:b:*:*:*:*:*:*",
    ),
    # 6.x: NVD uses the patch bulletin
    (
        "VMware ESXi:\n  Full Name: VMware ESXi 6.0.0 build-7967664\n  Name: VMware ESXi\n  Version: 6.0.0\n"
        "  Build: 7967664\n  OS Type: vmnix-x86\n  Product Line Id: embeddedEsx\n  Vendor: VMware, Inc.\n"
        "  API Type: HostAgent\n  API Version: 6.0\n  Locale Build: 000\n  Locale Version: INTL\n"
        "  Alternate Names:\n    ESXi 6.0 U3e\n    ESXi600-201803001\n  Release Date: 2018-03-20T00:00:00",
        (6, 0, 0),
        "7967664",
        "VMware ESXi",
        "Update 3e",
        "cpe:2.3:o:vmware:esxi:6.0:600-201803001:*:*:*:*:*:*",
    ),
    (
        "VMware ESXi:\n  Full Name: VMware ESXi 6.7.0 build-15160138\n  Name: VMware ESXi\n  Version: 6.7.0\n"
        "  Build: 15160138\n  OS Type: vmnix-x86\n  Product Line Id: embeddedEsx\n  Vendor: VMware, Inc.\n"
        "  API Type: HostAgent\n  API Version: 6.7.3\n  Locale Build: 000\n  Locale Version: INTL\n"
        "  Alternate Names:\n    ESXi 6.7 P01 (Update 3b)\n    ESXi670-201912001\n  Release Date: 2019-12-05T00:00:00",
        (6, 7, 0),
        "15160138",
        "VMware ESXi",
        "Update 3b",
        "cpe:2.3:o:vmware:esxi:6.7:670-201912001:*:*:*:*:*:*",
    ),
    # GA: NVD "-"
    (
        "VMware ESXi:\n  Full Name: VMware ESXi 5.0.0 build-469512\n  Name: VMware ESXi\n  Version: 5.0.0\n"
        "  Build: 469512\n  OS Type: vmnix-x86\n  Product Line Id: embeddedEsx\n  Vendor: VMware, Inc.\n"
        "  API Type: HostAgent\n  API Version: 5.0\n  Locale Build: 000\n  Locale Version: INTL\n"
        "  Alternate Names:\n    ESXi 5.0 GA\n  Release Date: 2011-08-24T00:00:00",
        (5, 0, 0),
        "469512",
        "VMware ESXi",
        "GA",
        "cpe:2.3:o:vmware:esxi:5.0:-:*:*:*:*:*:*",
    ),
    # 4.x/5.x without a bulletin: NVD esxi:4.1:2
    (
        "VMware ESXi:\n  Full Name: VMware ESXi 4.1.0 build-502767\n  Name: VMware ESXi\n  Version: 4.1.0\n"
        "  Build: 502767\n  OS Type: vmnix-x86\n  Product Line Id: embeddedEsx\n  Vendor: VMware, Inc.\n"
        "  API Type: HostAgent\n  API Version: 4.1\n  Locale Build: 000\n  Locale Version: INTL\n"
        "  Alternate Names:\n    ESXi/ESX 4.1 Update 2\n  Release Date: 2011-10-27T00:00:00",
        (4, 1, 0),
        "502767",
        "VMware ESXi",
        "Update 2",
        "cpe:2.3:o:vmware:esxi:4.1:2:*:*:*:*:*:*",
    ),
    # no Alternate Names: the build gives the release (7.0 Update 3l, security-only build)
    (
        "VMware ESXi:\n  Full Name: VMware ESXi 7.0.3 build-21422485\n  Name: VMware ESXi\n  Version: 7.0.3\n"
        "  Build: 21422485\n  OS Type: vmnix-x86\n  Product Line Id: embeddedEsx\n  Vendor: VMware, Inc.\n"
        "  API Type: HostAgent\n  API Version: 7.0.3.0\n  Locale Build: 000\n  Locale Version: INTL",
        (7, 0, 3),
        "21422485",
        "VMware ESXi",
        "Update 3l",
        "cpe:2.3:o:vmware:esxi:7.0:update_3l:*:*:*:*:*:*",
    ),
    # ESXi 3.5 was "VMware ESX Server 3i"
    (
        "VMware ESXi:\n  Full Name: VMware ESX Server 3i 3.5.0 build-207095\n  Name: VMware ESX Server 3i\n"
        "  Version: 3.5.0\n  Build: 207095\n  OS Type: vmnix-x86\n  Product Line Id: embeddedEsx\n"
        "  Vendor: VMware, Inc.\n  API Type: HostAgent\n  API Version: 2.5u2\n  Locale Build: 000\n  Locale Version: INTL",
        (3, 5, 0),
        "207095",
        "VMware ESXi",
        None,
        "cpe:2.3:o:vmware:esxi:3.5:*:*:*:*:*:*:*",
    ),
    # ESXi 9 full name: version, patch level, build
    (
        "VMware ESXi:\n  Full Name: VMware ESXi 9.1.0.0200.25557999\n  Name: VMware ESXi\n  Version: 9.1.0\n"
        "  Build: 25557999\n  OS Type: vmnix-x86\n  Product Line Id: embeddedEsx\n  Vendor: VMware, Inc.\n"
        "  API Type: HostAgent\n  API Version: 9.1.0.0\n  Locale Build: 000\n  Locale Version: INTL\n"
        "  Alternate Names:\n    ESX 9.1.0.0200\n  Release Date: 2026-07-13T00:00:00",
        (9, 1, 0),
        "25557999",
        "VMware ESXi",
        None,
        "cpe:2.3:o:vmware:esxi:9.1:*:*:*:*:*:*:*",
    ),
    # /sdk summary, compact key: value form (seen on port 4443)
    (
        "Name: VMware ESXi\nFullName: VMware ESXi 6.7.0 build-8169922\nVendor: VMware, Inc.\nVersion: 6.7.0\n"
        "Build: 8169922\nLocaleVersion: INTL\nLocaleBuild: 000\nOsType: vmnix-x86\nProductLineId: embeddedEsx\n"
        "ApiType: HostAgent\nApiVersion: 6.7",
        (6, 7, 0),
        "8169922",
        "VMware ESXi",
        "GA",
        "cpe:2.3:o:vmware:esxi:6.7:-:*:*:*:*:*:*",
    ),
    # Host Client welcome page: product only
    (
        '<noscript><p>VMware ESXi: <a href="/ui/">Open the VMware Host Client</a></p></noscript>',
        None,
        None,
        "VMware ESXi",
        None,
        "cpe:2.3:o:vmware:esxi:*:*:*:*:*:*:*:*",
    ),
]

# Command output on the host. vmware -vl: Dell KB 000206841 (6.7) and TinkerTry (6.5, whose article
# joins the two lines with " | "); uname -a: TinkerTry (6.5, printed without the "VMkernel host"
# prefix); PowerCLI esxcli: William Lam's gist (6.0 U1); esxcli: Fortinet's ESXi guide (7.0.2).
# vmware -vl and esxcli give only the update number; the release level comes from the build
# (data/vmware.toml), and 5.x/6.x patches use the patch bulletin.
CLI_CASES = [
    (
        "VMware ESXi 6.7.0 build-17499825\nVMware ESXi 6.7.0 Update 3",
        (6, 7, 0),
        "17499825",
        "VMware ESXi",
        "Update 3",  # Express Patch 18: no lettered release, but a bulletin
        "cpe:2.3:o:vmware:esxi:6.7:670-202102001:*:*:*:*:*:*",
    ),
    (
        "VMware ESXi 6.5.0 build-7526125 | VMware ESXi 6.5.0 Update 1",
        (6, 5, 0),
        "7526125",
        "VMware ESXi",
        "Update 1e",
        "cpe:2.3:o:vmware:esxi:6.5:650-201801001:*:*:*:*:*:*",
    ),
    (
        "VMware ESXi 8.0.0 build-20513097\nVMware ESXi 8.0 GA",
        (8, 0, 0),
        "20513097",
        "VMware ESXi",
        "GA",
        "cpe:2.3:o:vmware:esxi:8.0:-:*:*:*:*:*:*",
    ),
    # uname -a: "#1" is not the build
    (
        "6.5.0 #1 SMP Release build-7526125 Jan 7 2018 19:27:01 x86_64 x86_64 x86_64 ESXi",
        (6, 5, 0),
        "7526125",
        "VMware ESXi",
        "Update 1e",
        "cpe:2.3:o:vmware:esxi:6.5:650-201801001:*:*:*:*:x64:*",
    ),
    (
        "VMkernel esxi01 8.0.0 #1 SMP Release build-20513097 Sep 23 2022 11:15:23 x86_64 x86_64 x86_64 ESXi",
        (8, 0, 0),
        "20513097",
        "VMware ESXi",
        "GA",
        "cpe:2.3:o:vmware:esxi:8.0:-:*:*:*:*:x64:*",
    ),
    (
        "Build : Releasebuild-3029758\nPatch : 17\nProduct : VMware ESXi\nUpdate : 1\nVersion : 6.0.0",
        (6, 0, 0),
        "3029758",
        "VMware ESXi",
        "Update 1",
        "cpe:2.3:o:vmware:esxi:6.0:1:*:*:*:*:*:*",
    ),
    (
        "   Product: VMware ESXi\n   Version: 7.0.2\n   Build: Releasebuild-18538813\n   Update: 2\n   Patch: 25",
        (7, 0, 2),
        "18538813",
        "VMware ESXi",
        "Update 2d",
        "cpe:2.3:o:vmware:esxi:7.0:update_2d:*:*:*:*:*:*",
    ),
    # SOAP /sdk RetrieveServiceContent <about> (vim25 AboutInfo element names)
    (
        "<about><name>VMware ESXi</name><fullName>VMware ESXi 8.0.2 build-22380479</fullName>"
        "<vendor>VMware, Inc.</vendor><version>8.0.2</version><build>22380479</build>"
        "<osType>vmnix-x86</osType><productLineId>embeddedEsx</productLineId><apiType>HostAgent</apiType>"
        "<apiVersion>8.0.2.0</apiVersion></about>",
        (8, 0, 2),
        "22380479",
        "VMware ESXi",
        "Update 2",
        "cpe:2.3:o:vmware:esxi:8.0:update_2:*:*:*:*:*:*",
    ),
]


def _check(text, version, build, product, release, os_key):
    r = normalize_os(text)
    assert r.family == "esxi"
    assert r.vendor == "VMware"
    assert r.product == product
    assert (r.version_major, r.version_minor, r.version_patch) == (version or (None, None, None))
    assert r.version_build == build
    assert r.release == release
    assert r.channel is None  # the update level is a release, not a channel (#190)
    assert r.os_key == os_key


@pytest.mark.parametrize(("text", "version", "build", "product", "release", "os_key"), LIVE_CASES)
def test_live_banners(text, version, build, product, release, os_key):
    _check(text, version, build, product, release, os_key)


@pytest.mark.parametrize(("text", "version", "build", "product", "release", "os_key"), CLI_CASES)
def test_command_output(text, version, build, product, release, os_key):
    _check(text, version, build, product, release, os_key)


def test_release_level_evidence():
    r = normalize_os(LIVE_CASES[5][0])
    assert r.evidence["release"] == "Update 3e"
    assert r.evidence["bulletin"] == "ESXi600-201803001"
    assert r.evidence["api_version"] == "6.0"
    # a build with no lettered release name gives a release level and bulletin, but no exact release
    r = normalize_os(CLI_CASES[0][0])
    assert "release" not in r.evidence
    assert r.evidence["bulletin"] == "ESXi670-202102001"
    assert r.evidence["release_name"] == "ESXi 6.7 Express Patch 18"


# Build-only banners (issue #56): the build is looked up in data/vmware.toml.
# Columns: text, release, os_key, evidence subset.
BUILD_LOOKUP_CASES = [
    # the issue's examples: SNMP sysDescr, 7.0 and 6.0 (5.x/6.x use the patch bulletin)
    (
        "VMware ESXi 7.0.3 build-20036589 VMware, Inc. x86_64",
        "Update 3f",
        "cpe:2.3:o:vmware:esxi:7.0:update_3f:*:*:*:*:x64:*",
        {"release": "Update 3f", "release_name": "ESXi 7.0 Update 3f"},
    ),
    (
        "VMware ESXi 6.0.0 build-7967664 VMware, Inc. x86_64",
        "Update 3e",
        "cpe:2.3:o:vmware:esxi:6.0:600-201803001:*:*:*:*:x64:*",
        {"release": "Update 3e", "bulletin": "ESXi600-201803001"},
    ),
    # one per remaining release line
    (
        "VMware ESXi 8.0.0 build-21203435",
        "8.0b",
        "cpe:2.3:o:vmware:esxi:8.0:b:*:*:*:*:*:*",
        {"release": "8.0b"},
    ),
    (
        "VMware ESXi 6.7.0 build-8169922",
        "GA",
        "cpe:2.3:o:vmware:esxi:6.7:-:*:*:*:*:*:*",
        {"release": "GA"},
    ),
    (
        "VMware ESXi 5.5.0 build-3029944",
        "Update 3",
        "cpe:2.3:o:vmware:esxi:5.5:3:*:*:*:*:*:*",
        {"release": "Update 3"},
    ),
    (
        "VMware ESXi 5.0.0 build-469512",
        "GA",
        "cpe:2.3:o:vmware:esxi:5.0:-:*:*:*:*:*:*",
        {"release": "GA"},
    ),
    # ESXi 9 has no update levels: the build is named but the update field stays "*"
    (
        "VMware ESXi 9.1.0.0200.25557999",
        None,
        "cpe:2.3:o:vmware:esxi:9.1:*:*:*:*:*:*:*",
        {"release_name": "ESX 9.1.0.0200"},
    ),
    # a build the table doesn't know leaves the update field "*"
    (
        "VMware ESXi 8.0.3 build-99999999",
        None,
        "cpe:2.3:o:vmware:esxi:8.0:*:*:*:*:*:*:*",
        {},
    ),
    # the banner's version names another release line: the build is not trusted
    (
        "VMware ESXi 6.5.0 build-20036589",
        None,
        "cpe:2.3:o:vmware:esxi:6.5:*:*:*:*:*:*:*",
        {},
    ),
    # classic ESX shares build numbers, but NVD has no update levels for vmware:esx
    (
        "VMware ESX 4.1.0 build-260247",
        None,
        "cpe:2.3:o:vmware:esx:4.1:*:*:*:*:*:*:*",
        {},
    ),
]


@pytest.mark.parametrize(("text", "release", "os_key", "evidence"), BUILD_LOOKUP_CASES)
def test_build_lookup(text, release, os_key, evidence):
    r = normalize_os(text)
    assert r.release == release
    assert r.os_key == os_key
    assert evidence.items() <= r.evidence.items()
    if not evidence:
        assert "release_name" not in r.evidence


@pytest.mark.parametrize(
    ("text", "level", "os_key", "exact"),
    [
        # a lettered vmware -vl line is an exact release, even for a build the table doesn't know
        (
            "VMware ESXi 7.0.3 build-99999999\nVMware ESXi 7.0 Update 3d",
            "Update 3d",
            "cpe:2.3:o:vmware:esxi:7.0:update_3d:*:*:*:*:*:*",
            "Update 3d",
        ),
        ("VMware ESXi 6.5.0 build-99999999\nVMware ESXi 6.5.0 Update 2c", "Update 2c", None, "Update 2c"),
        # an unlettered line is not: Update 3 may be any of 3a-3q
        ("VMware ESXi 7.0.3 build-99999999\nVMware ESXi 7.0 Update 3", "Update 3", None, None),
        ("VMware ESXi 8.0.0 build-99999999\nVMware ESXi 8.0 GA", "GA", None, None),
    ],
)
def test_vmware_vl_release_line(text, level, os_key, exact):
    r = normalize_os(text)
    assert r.release == level
    assert r.evidence.get("release") == exact
    if os_key:
        assert r.os_key == os_key
    elif exact is None:
        assert r.os_key.split(":")[6] == "*"


def test_build_table_rows_are_well_formed():
    from os_normalizer import _datastore as datastore  # noqa: PLC0415

    builds = datastore.tables().esxi_builds
    assert len(builds) >= 400
    for build, row in builds.items():
        assert build == row["build"] > 0
        assert row["version"].count(".") == 1
        assert row["name"]


def test_vmnix_os_type_is_not_an_arch():
    assert normalize_os(LIVE_CASES[9][0]).arch is None


@pytest.mark.parametrize(
    ("text", "build", "release", "os_key"),
    [
        # The update level written in words between the version and the build (#194): the build was
        # dropped, and with it the build lookup and the CPE update field.
        (
            "VMware ESXi 8.0 Update 2 build-22380479",
            "22380479",
            "Update 2",
            "cpe:2.3:o:vmware:esxi:8.0:update_2:*:*:*:*:*:*",
        ),
        (
            "VMware ESXi 7.0 Update 3 (build-20036589)",
            "20036589",
            "Update 3f",
            "cpe:2.3:o:vmware:esxi:7.0:update_3f:*:*:*:*:*:*",
        ),
        (
            "VMware ESXi 8.0 GA build-20513097",
            "20513097",
            "GA",
            "cpe:2.3:o:vmware:esxi:8.0:-:*:*:*:*:*:*",
        ),
        # The numeric form gives the same result.
        (
            "VMware ESXi 8.0.2 build-22380479",
            "22380479",
            "Update 2",
            "cpe:2.3:o:vmware:esxi:8.0:update_2:*:*:*:*:*:*",
        ),
    ],
)
def test_update_level_before_build(text, build, release, os_key):
    r = normalize_os(text)
    assert r.version_build == build
    assert r.release == release
    assert r.os_key == os_key
