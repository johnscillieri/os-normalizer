"""BSD normalization tests."""

import pytest

from os_normalizer import OSData, normalize_os
from os_normalizer.constants import OSFamily, PrecisionLevel
from os_normalizer.helpers import INFERRED_CONFIDENCE_CAP
from tests.case_utils import assert_osdata, build_params, safe_id

BSD_OSDATA_CASES = [
    (
        "FreeBSD 12.4-RELEASE",
        None,
        OSData(
            family=OSFamily.BSD,
            vendor="FreeBSD",
            product="FreeBSD",
            channel="RELEASE",
            version_major=12,
            version_minor=4,
            kernel_name="freebsd",
            precision=PrecisionLevel.MINOR,
            confidence=0.75,
            evidence={"hit": "bsd"},
            os_key="cpe:2.3:o:freebsd:freebsd:12.4:*:*:*:*:*:*:*",
        ),
    ),
    (
        "OpenBSD 7.5",
        None,
        OSData(
            family=OSFamily.BSD,
            vendor="OpenBSD",
            product="OpenBSD",
            version_major=7,
            version_minor=5,
            kernel_name="openbsd",
            precision=PrecisionLevel.MINOR,
            confidence=0.75,
            evidence={"hit": "bsd"},
            os_key="cpe:2.3:o:openbsd:openbsd:7.5:*:*:*:*:*:*:*",
        ),
    ),
    (
        "NetBSD 9.3",
        None,
        OSData(
            family=OSFamily.BSD,
            vendor="NetBSD",
            product="NetBSD",
            version_major=9,
            version_minor=3,
            kernel_name="netbsd",
            precision=PrecisionLevel.MINOR,
            confidence=0.75,
            evidence={"hit": "bsd"},
            os_key="cpe:2.3:o:netbsd:netbsd:9.3:*:*:*:*:*:*:*",
        ),
    ),
    (
        "FreeBSD 13.2-RC1",
        None,
        OSData(
            family=OSFamily.BSD,
            vendor="FreeBSD",
            product="FreeBSD",
            channel="RC1",
            version_major=13,
            version_minor=2,
            kernel_name="freebsd",
            precision=PrecisionLevel.MINOR,
            confidence=0.75,
            evidence={"hit": "bsd"},
            os_key="cpe:2.3:o:freebsd:freebsd:13.2:rc1:*:*:*:*:*:*",
        ),
    ),
    (
        "FreeBSD 13.3-STABLE",
        None,
        OSData(
            family=OSFamily.BSD,
            vendor="FreeBSD",
            product="FreeBSD",
            channel="STABLE",
            version_major=13,
            version_minor=3,
            kernel_name="freebsd",
            precision=PrecisionLevel.MINOR,
            confidence=0.75,
            evidence={"hit": "bsd"},
            os_key="cpe:2.3:o:freebsd:freebsd:13.3:*:*:*:*:*:*:*",
        ),
    ),
    (
        "OpenBSD 7.6 current",
        None,
        OSData(
            family=OSFamily.BSD,
            vendor="OpenBSD",
            product="OpenBSD",
            channel="CURRENT",
            version_major=7,
            version_minor=6,
            kernel_name="openbsd",
            precision=PrecisionLevel.MINOR,
            confidence=0.75,
            evidence={"hit": "bsd"},
            os_key="cpe:2.3:o:openbsd:openbsd:7.6:*:*:*:*:*:*:*",
        ),
    ),
    (
        "NetBSD 10.0_BETA",
        None,
        OSData(
            family=OSFamily.BSD,
            vendor="NetBSD",
            product="NetBSD",
            channel="BETA",
            version_major=10,
            version_minor=0,
            kernel_name="netbsd",
            precision=PrecisionLevel.MINOR,
            confidence=0.75,
            evidence={"hit": "bsd"},
            os_key="cpe:2.3:o:netbsd:netbsd:10.0:*:*:*:*:*:*:*",
        ),
    ),
    (
        "FreeBSD host with os-release",
        {
            "os_release": 'NAME="FreeBSD"\nVERSION="13.2-RELEASE"\nID=freebsd\nVERSION_ID="13.2"\nID_LIKE="freebsd"\nPRETTY_NAME="FreeBSD 13.2-RELEASE"'
        },
        OSData(
            family=OSFamily.BSD,
            vendor="FreeBSD",
            product="FreeBSD",
            channel="RELEASE",
            version_major=13,
            version_minor=2,
            kernel_name="freebsd",
            like_distros=["freebsd"],
            distro="freebsd",
            pretty_name="FreeBSD 13.2-RELEASE",
            precision=PrecisionLevel.MINOR,
            confidence=0.75,
            evidence={"hit": "bsd"},
            os_key="cpe:2.3:o:freebsd:freebsd:13.2:*:*:*:*:*:*:*",
        ),
    ),
    (
        "OpenBSD os-release with codename",
        {
            "os_release": 'NAME="OpenBSD"\nVERSION="7.5"\nID=openbsd\nVERSION_ID="7.5"\nVERSION_CODENAME=song\nPRETTY_NAME="OpenBSD 7.5 (Song)"'
        },
        OSData(
            family=OSFamily.BSD,
            vendor="OpenBSD",
            product="OpenBSD",
            codename="Song",
            version_major=7,
            version_minor=5,
            kernel_name="openbsd",
            distro="openbsd",
            pretty_name="OpenBSD 7.5 (Song)",
            precision=PrecisionLevel.MINOR,
            confidence=0.75,
            evidence={"hit": "bsd"},
            os_key="cpe:2.3:o:openbsd:openbsd:7.5:*:*:*:*:*:*:*",
        ),
    ),
    (
        "NetBSD os-release stable train",
        {
            "os_release": 'NAME="NetBSD"\nVERSION="10.0_STABLE"\nID=netbsd\nVERSION_ID="10.0"\nPRETTY_NAME="NetBSD 10.0_STABLE"'
        },
        OSData(
            family=OSFamily.BSD,
            vendor="NetBSD",
            product="NetBSD",
            channel="STABLE",
            version_major=10,
            version_minor=0,
            kernel_name="netbsd",
            distro="netbsd",
            pretty_name="NetBSD 10.0_STABLE",
            precision=PrecisionLevel.MINOR,
            confidence=0.75,
            evidence={"hit": "bsd"},
            os_key="cpe:2.3:o:netbsd:netbsd:10.0:*:*:*:*:*:*:*",
        ),
    ),
]


@pytest.mark.parametrize(("text", "data", "expected"), build_params("bsd", BSD_OSDATA_CASES))
def test_bsd_normalize_os(text: str, data: dict | None, expected: OSData) -> None:
    """Ensure bsd inputs normalize into the expected OSData payloads."""
    result = normalize_os(text, data)
    assert_osdata(result, expected)


# Real-world formats across FreeBSD 9.x-15.x, OpenBSD 5.x-7.x and NetBSD 6.x-10.x (#47).
# Each row: (input, data, (product, major, minor, patch, build, channel, precision), os_key).
# Hostnames are placeholders; the shapes follow uname -a, SNMP sysDescr, SSH banners and os-release.
FREEBSD_UNAME_10_4 = (
    "FreeBSD host 10.4-RELEASE FreeBSD 10.4-RELEASE #0 r324094: Fri Sep 29 01:45:44 UTC 2017"
    "     root@releng3.nyi.freebsd.org:/usr/obj/usr/src/sys/GENERIC  amd64"
)
FREEBSD_UNAME_13_2_GIT = (
    "FreeBSD host 13.2-RELEASE-p4 FreeBSD 13.2-RELEASE-p4 releng/13.2-n254638-a5b7a4a6f2f5 GENERIC amd64"
)
FREEBSD_UNAME_CURRENT = (
    "FreeBSD fw-01 15.0-CURRENT FreeBSD 15.0-CURRENT #0 main-n265170-5ac5b4f2c08e: Thu Sep 14 10:12:01 UTC 2023"
    "     root@fw-01:/usr/obj/usr/src/amd64.amd64/sys/MYKERNEL amd64"
)
FREEBSD_OS_RELEASE_14_1 = (
    'NAME=FreeBSD\nVERSION="14.1-RELEASE-p5"\nVERSION_ID="14.1"\nID=freebsd\nANSI_COLOR="0;31"\n'
    'PRETTY_NAME="FreeBSD 14.1-RELEASE-p5"\nCPE_NAME="cpe:/o:freebsd:freebsd:14.1"\n'
    'HOME_URL="https://FreeBSD.org/"\nBUG_REPORT_URL="https://bugs.FreeBSD.org/"'
)
OPENBSD_UNAME = "OpenBSD fw-01.example.org 7.5 GENERIC.MP#82 amd64"
NETBSD_UNAME_9_3 = (
    "NetBSD host 9.3 NetBSD 9.3 (GENERIC) #0: Thu Aug  4 15:30:37 UTC 2022"
    "  mkrepro@mkrepro.NetBSD.org:/usr/src/sys/arch/amd64/compile/GENERIC amd64"
)
NETBSD_UNAME_STABLE = (
    "NetBSD host 10.0_STABLE NetBSD 10.0_STABLE (GENERIC) #0: Sun Jun  2 12:00:00 UTC 2024"
    "  builds@b1.netbsd.org:/home/builds/ab/netbsd-10/amd64/202406021200Z-obj/home/source/ab/netbsd-10/src/sys/arch/amd64/compile/GENERIC amd64"
)

BSD_FORMAT_CASES: list[tuple[str, dict | None, tuple, str]] = [
    # FreeBSD: release, patch level, pre-releases, branches
    (
        "FreeBSD 14.1-RELEASE-p5",
        None,
        ("FreeBSD", 14, 1, None, "p5", "RELEASE", "build"),
        "cpe:2.3:o:freebsd:freebsd:14.1:p5:*:*:*:*:*:*",
    ),
    (
        "FreeBSD 9.3-RELEASE-p53",
        None,
        ("FreeBSD", 9, 3, None, "p53", "RELEASE", "build"),
        "cpe:2.3:o:freebsd:freebsd:9.3:p53:*:*:*:*:*:*",
    ),
    (
        "FreeBSD 11.4-STABLE",
        None,
        ("FreeBSD", 11, 4, None, None, "STABLE", "minor"),
        "cpe:2.3:o:freebsd:freebsd:11.4:*:*:*:*:*:*:*",
    ),
    (
        "FreeBSD 14.0-BETA3",
        None,
        ("FreeBSD", 14, 0, None, None, "BETA3", "minor"),
        "cpe:2.3:o:freebsd:freebsd:14.0:beta3:*:*:*:*:*:*",
    ),
    # FreeBSD 13.2-RC1 is in BSD_OSDATA_CASES, with its CPE.
    (
        "FreeBSD 14.0-RC4-p1",
        None,
        ("FreeBSD", 14, 0, None, "p1", "RC4", "build"),
        "cpe:2.3:o:freebsd:freebsd:14.0:rc4-p1:*:*:*:*:*:*",
    ),
    (
        "FreeBSD 15.0-ALPHA2",
        None,
        ("FreeBSD", 15, 0, None, None, "ALPHA2", "minor"),
        "cpe:2.3:o:freebsd:freebsd:15.0:alpha2:*:*:*:*:*:*",
    ),
    (
        "FreeBSD 15.0-RELEASE",
        None,
        ("FreeBSD", 15, 0, None, None, "RELEASE", "minor"),
        "cpe:2.3:o:freebsd:freebsd:15.0:*:*:*:*:*:*:*",
    ),
    # FreeBSD uname -a: svn revision, git revision, -CURRENT with a custom kernel ("nt " once read as Windows)
    (
        FREEBSD_UNAME_10_4,
        None,
        ("FreeBSD", 10, 4, None, None, "RELEASE", "minor"),
        "cpe:2.3:o:freebsd:freebsd:10.4:*:*:*:*:*:x64:*",
    ),
    (
        FREEBSD_UNAME_13_2_GIT,
        None,
        ("FreeBSD", 13, 2, None, "p4", "RELEASE", "build"),
        "cpe:2.3:o:freebsd:freebsd:13.2:p4:*:*:*:*:x64:*",
    ),
    (
        FREEBSD_UNAME_CURRENT,
        None,
        ("FreeBSD", 15, 0, None, None, "CURRENT", "minor"),
        "cpe:2.3:o:freebsd:freebsd:15.0:*:*:*:*:*:x64:*",
    ),
    # SNMP sysDescr
    (
        "FreeBSD host 13.2-RELEASE-p4 FreeBSD 13.2-RELEASE-p4 GENERIC amd64",
        None,
        ("FreeBSD", 13, 2, None, "p4", "RELEASE", "build"),
        "cpe:2.3:o:freebsd:freebsd:13.2:p4:*:*:*:*:x64:*",
    ),
    # freebsd-version -ku: kernel and userland differ; the higher patch level is the system's
    (
        "freebsd-version -ku\n14.1-RELEASE-p3\n14.1-RELEASE-p5",
        None,
        ("FreeBSD", 14, 1, None, "p5", "RELEASE", "build"),
        "cpe:2.3:o:freebsd:freebsd:14.1:p5:*:*:*:*:*:*",
    ),
    # os-release on FreeBSD 13+ keeps the patch level from VERSION
    (
        "FreeBSD",
        {"os_release": FREEBSD_OS_RELEASE_14_1},
        ("FreeBSD", 14, 1, None, "p5", "RELEASE", "build"),
        "cpe:2.3:o:freebsd:freebsd:14.1:p5:*:*:*:*:*:*",
    ),
    # SSH banners: the date is the OpenSSH import date and the numbers are OpenSSH's, not the OS release
    (
        "OpenSSH_9.6 FreeBSD-20240104",
        None,
        ("FreeBSD", None, None, None, None, None, "product"),
        "cpe:2.3:o:freebsd:freebsd:*:*:*:*:*:*:*:*",
    ),
    (
        "SSH-2.0-OpenSSH_8.8 FreeBSD-20211221",
        None,
        ("FreeBSD", None, None, None, None, None, "product"),
        "cpe:2.3:o:freebsd:freebsd:*:*:*:*:*:*:*:*",
    ),
    (
        "SSH-2.0-OpenSSH_7.2 FreeBSD-20160310",
        None,
        ("FreeBSD", None, None, None, None, None, "product"),
        "cpe:2.3:o:freebsd:freebsd:*:*:*:*:*:*:*:*",
    ),
    (
        "SSH-2.0-OpenSSH_9.7 NetBSD_Secure_Shell-20240314",
        None,
        ("NetBSD", None, None, None, None, None, "product"),
        "cpe:2.3:o:netbsd:netbsd:*:*:*:*:*:*:*:*",
    ),
    # OpenBSD 5.x-7.x
    ("OpenBSD 5.9", None, ("OpenBSD", 5, 9, None, None, None, "minor"), "cpe:2.3:o:openbsd:openbsd:5.9:*:*:*:*:*:*:*"),
    ("OpenBSD 6.9", None, ("OpenBSD", 6, 9, None, None, None, "minor"), "cpe:2.3:o:openbsd:openbsd:6.9:*:*:*:*:*:*:*"),
    (
        "OpenBSD 7.6-current (GENERIC.MP) #120: Mon Oct 14 2024",
        None,
        ("OpenBSD", 7, 6, None, None, "CURRENT", "minor"),
        "cpe:2.3:o:openbsd:openbsd:7.6:*:*:*:*:*:*:*",
    ),
    (
        "OpenBSD 7.5-beta (GENERIC.MP) #1",
        None,
        ("OpenBSD", 7, 5, None, None, "BETA", "minor"),
        "cpe:2.3:o:openbsd:openbsd:7.5:*:*:*:*:*:*:*",
    ),
    # uname -a: the release follows the hostname, which must not supply the version
    (
        OPENBSD_UNAME,
        None,
        ("OpenBSD", 7, 5, None, None, None, "minor"),
        "cpe:2.3:o:openbsd:openbsd:7.5:*:*:*:*:*:x64:*",
    ),
    (
        "OpenBSD host 5.9 GENERIC.MP#1888 amd64",
        None,
        ("OpenBSD", 5, 9, None, None, None, "minor"),
        "cpe:2.3:o:openbsd:openbsd:5.9:*:*:*:*:*:x64:*",
    ),
    # NetBSD 6.x-10.x
    (
        "NetBSD 6.1.5 (GENERIC)",
        None,
        ("NetBSD", 6, 1, 5, None, None, "patch"),
        "cpe:2.3:o:netbsd:netbsd:6.1.5:*:*:*:*:*:*:*",
    ),
    ("NetBSD 7.2", None, ("NetBSD", 7, 2, None, None, None, "minor"), "cpe:2.3:o:netbsd:netbsd:7.2:*:*:*:*:*:*:*"),
    (
        "NetBSD 8.2_STABLE",
        None,
        ("NetBSD", 8, 2, None, None, "STABLE", "minor"),
        "cpe:2.3:o:netbsd:netbsd:8.2:*:*:*:*:*:*:*",
    ),
    ("NetBSD 9.0_RC1", None, ("NetBSD", 9, 0, None, None, "RC1", "minor"), "cpe:2.3:o:netbsd:netbsd:9.0:*:*:*:*:*:*:*"),
    (
        NETBSD_UNAME_9_3,
        None,
        ("NetBSD", 9, 3, None, None, None, "minor"),
        "cpe:2.3:o:netbsd:netbsd:9.3:*:*:*:*:*:x64:*",
    ),
    (
        NETBSD_UNAME_STABLE,
        None,
        ("NetBSD", 10, 0, None, None, "STABLE", "minor"),
        "cpe:2.3:o:netbsd:netbsd:10.0:*:*:*:*:*:x64:*",
    ),
    (
        "NetBSD host 10.99.10 NetBSD 10.99.10 (GENERIC) #0: Sat Nov 30 12:00:00 UTC 2024 amd64",
        None,
        ("NetBSD", 10, 99, 10, None, None, "patch"),
        "cpe:2.3:o:netbsd:netbsd:10.99.10:*:*:*:*:*:x64:*",
    ),
    # Live Shodan banners, 2026-12-06 (text only; hostnames replaced with "host").
    # SNMP sysDescr from appliances built on FreeBSD (pfSense, TrueNAS CORE) are in BSD_DERIVATIVE_CASES (#48).
    (
        "host 3202302263 FreeBSD 14.3-RELEASE-p12",
        None,
        ("FreeBSD", 14, 3, None, "p12", "RELEASE", "build"),
        "cpe:2.3:o:freebsd:freebsd:14.3:p12:*:*:*:*:*:*",
    ),
    (
        "FreeBSD host 8.2-RELEASE FreeBSD 8.2-RELEASE #0: Thu Feb 17 02:41:51 UTC 2011",
        None,
        ("FreeBSD", 8, 2, None, None, "RELEASE", "minor"),
        "cpe:2.3:o:freebsd:freebsd:8.2:*:*:*:*:*:*:*",
    ),
    (
        "OpenBSD host 6.8 GENERIC.MP#2 amd64",
        None,
        ("OpenBSD", 6, 8, None, None, None, "minor"),
        "cpe:2.3:o:openbsd:openbsd:6.8:*:*:*:*:*:x64:*",
    ),
    # SSH banners: OpenSSH from FreeBSD ports, NetBSD's hpn build, and SSH protocol 1.99/1.5
    (
        "SSH-2.0-OpenSSH_10.6 FreeBSD-openssh-portable-10.6.p2,1",
        None,
        ("FreeBSD", None, None, None, None, None, "product"),
        "cpe:2.3:o:freebsd:freebsd:*:*:*:*:*:*:*:*",
    ),
    (
        "SSH-2.0-OpenSSH_8.8 FreeBSD-openssh-portable-8.8.p1+NBS",
        None,
        ("FreeBSD", None, None, None, None, None, "product"),
        "cpe:2.3:o:freebsd:freebsd:*:*:*:*:*:*:*:*",
    ),
    (
        "SSH-2.0-OpenSSH_4.5p1 FreeBSD-20",
        None,
        ("FreeBSD", None, None, None, None, None, "product"),
        "cpe:2.3:o:freebsd:freebsd:*:*:*:*:*:*:*:*",
    ),
    (
        "SSH-2.0-OpenSSH_9.6 NetBSD_Secure_Shell-20240701-hpn13v14-lpk",
        None,
        ("NetBSD", None, None, None, None, None, "product"),
        "cpe:2.3:o:netbsd:netbsd:*:*:*:*:*:*:*:*",
    ),
    (
        "SSH-1.99-OpenSSH_3.6.1 NetBSD_Secure_Shell-20030917",
        None,
        ("NetBSD", None, None, None, None, None, "product"),
        "cpe:2.3:o:netbsd:netbsd:*:*:*:*:*:*:*:*",
    ),
    (
        "SSH-1.99-OpenSSH_5.0 NetBSD_Secure_Shell-20080403+-hpn13v1",
        None,
        ("NetBSD", None, None, None, None, None, "product"),
        "cpe:2.3:o:netbsd:netbsd:*:*:*:*:*:*:*:*",
    ),
]


@pytest.mark.parametrize(
    ("text", "data", "fields", "os_key"),
    [pytest.param(*case, id=f"bsd_format_{i:03d}_{safe_id(case[0])}") for i, case in enumerate(BSD_FORMAT_CASES)],
)
def test_bsd_formats(text: str, data: dict | None, fields: tuple, os_key: str) -> None:
    """Real-world BSD formats keep the release, patch level and channel, and build the NVD-style CPE."""
    result = normalize_os(text, data)
    product, major, minor, patch, build, channel, precision = fields
    assert result.family == "bsd"
    assert (result.product, result.vendor) == (product, product)
    assert (result.version_major, result.version_minor, result.version_patch) == (major, minor, patch)
    assert result.version_build == build
    assert result.channel == channel
    assert result.precision == precision
    assert result.os_key == os_key


@pytest.mark.parametrize(
    "text",
    [
        # uname-like text whose only numbers are IP addresses: no release to read.
        "FreeBSD gw 192.168.1.1 10.0.0.5",
    ],
)
def test_bsd_ignores_ip_addresses(text: str) -> None:
    """An IP address is not a release number."""
    result = normalize_os(text)
    assert result.product == "FreeBSD"
    assert result.version_major is None
    assert result.os_key == "cpe:2.3:o:freebsd:freebsd:*:*:*:*:*:*:*:*"


def test_openssh_banner_without_os_tag_is_not_bsd() -> None:
    """OpenBSD's own sshd sends no OS tag, so a bare OpenSSH banner says nothing about the OS."""
    result = normalize_os("SSH-2.0-OpenSSH_9.6")
    assert result.family is None
    assert result.version_major is None


# Derivatives and appliances on a BSD (#48). family stays "bsd"; product/vendor/version name the derivative,
# kernel_name/kernel_version the BSD underneath. Live Shodan banners from 2026-12-06 (text only; hostnames
# replaced with "host"), otherwise the documented formats of each product's version command, uname and sshd.
# Each row: (input, data, (product, vendor, major, minor, patch, build, channel, kernel_name, kernel_version,
# precision), os_key).
GHOSTBSD_OS_RELEASE = 'NAME=GhostBSD\nVERSION="24.04.1"\nVERSION_ID="24.04.1"\nID=ghostbsd\nID_LIKE=freebsd\nPRETTY_NAME="GhostBSD 24.04.1"'
BSD_DERIVATIVE_CASES: list[tuple[str, dict | None, tuple, str]] = [
    # pfSense CE: NVD lists it as an application (a:netgate:pfsense), with the patch level in the update field
    (
        "pfSense 2.7.2-RELEASE",
        None,
        ("pfSense", "Netgate", 2, 7, 2, None, "RELEASE", "freebsd", None, "patch"),
        "cpe:2.3:a:netgate:pfsense:2.7.2:*:*:*:*:*:*:*",
    ),
    (
        "pfSense host 2.7.2-RELEASE FreeBSD 14.0-CURRENT amd64",
        None,
        ("pfSense", "Netgate", 2, 7, 2, None, "RELEASE", "freebsd", "14.0-CURRENT", "patch"),
        "cpe:2.3:a:netgate:pfsense:2.7.2:*:*:*:*:*:x64:*",
    ),
    (
        "pfSense host 2.8.1-RELEASE FreeBSD 15.0-CURRENT amd64",
        None,
        ("pfSense", "Netgate", 2, 8, 1, None, "RELEASE", "freebsd", "15.0-CURRENT", "patch"),
        "cpe:2.3:a:netgate:pfsense:2.8.1:*:*:*:*:*:x64:*",
    ),
    (
        "pfSense host 2.4.5-RELEASE-p1 pfSense FreeBSD 11.3-STABLE amd64",
        None,
        ("pfSense", "Netgate", 2, 4, 5, "p1", "RELEASE", "freebsd", "11.3-STABLE", "build"),
        "cpe:2.3:a:netgate:pfsense:2.4.5:p1:*:*:*:*:x64:*",
    ),
    (
        "pfSense host 2.4.4-RELEASE pfSense FreeBSD 11.2-RELEASE-p10 amd64",
        None,
        ("pfSense", "Netgate", 2, 4, 4, None, "RELEASE", "freebsd", "11.2-RELEASE-p10", "patch"),
        "cpe:2.3:a:netgate:pfsense:2.4.4:*:*:*:*:*:x64:*",
    ),
    # an empty hostname leaves two spaces
    (
        "pfSense  2.4.4-RELEASE pfSense FreeBSD 11.2-RELEASE-p3 amd64",
        None,
        ("pfSense", "Netgate", 2, 4, 4, None, "RELEASE", "freebsd", "11.2-RELEASE-p3", "patch"),
        "cpe:2.3:a:netgate:pfsense:2.4.4:*:*:*:*:*:x64:*",
    ),
    # a hostname that starts with digits
    (
        "pfSense 09-host.example 2.7.0-RELEASE FreeBSD 14.0-CURRENT amd64",
        None,
        ("pfSense", "Netgate", 2, 7, 0, None, "RELEASE", "freebsd", "14.0-CURRENT", "patch"),
        "cpe:2.3:a:netgate:pfsense:2.7.0:*:*:*:*:*:x64:*",
    ),
    # no pfSense release: FreeBSD's is not borrowed for it
    (
        "pfSense FreeBSD 14.0-RELEASE",
        None,
        ("pfSense", "Netgate", None, None, None, None, None, "freebsd", "14.0-RELEASE", "product"),
        "cpe:2.3:a:netgate:pfsense:*:*:*:*:*:*:*:*",
    ),
    # pfSense Plus: year.month releases; NVD keeps the zero (pfsense_plus:23.09)
    (
        "Netgate pfSense Plus host 23.09-RELEASE FreeBSD 14.0-CURRENT arm64",
        None,
        ("pfSense Plus", "Netgate", 23, 9, None, None, "RELEASE", "freebsd", "14.0-CURRENT", "minor"),
        "cpe:2.3:a:netgate:pfsense_plus:23.09:*:*:*:*:*:arm64:*",
    ),
    (
        "Netgate pfSense Plus host 26.03.1-RELEASE FreeBSD 16.0-CURRENT amd64",
        None,
        ("pfSense Plus", "Netgate", 26, 3, 1, None, "RELEASE", "freebsd", "16.0-CURRENT", "patch"),
        "cpe:2.3:a:netgate:pfsense_plus:26.03.1:*:*:*:*:*:x64:*",
    ),
    (
        "Netgate pfSense Plus pfSense.home.arpa 24.11-RELEASE FreeBSD 15.0-CURRENT amd64",
        None,
        ("pfSense Plus", "Netgate", 24, 11, None, None, "RELEASE", "freebsd", "15.0-CURRENT", "minor"),
        "cpe:2.3:a:netgate:pfsense_plus:24.11:*:*:*:*:*:x64:*",
    ),
    # OPNsense: opnsense-version output, old and new
    (
        "OPNsense 24.1",
        None,
        ("OPNsense", "Deciso", 24, 1, None, None, None, "freebsd", None, "minor"),
        "cpe:2.3:a:opnsense:opnsense:24.1:*:*:*:*:*:*:*",
    ),
    (
        "OPNsense 24.10_7 (amd64/OpenSSL)",
        None,
        ("OPNsense", "Deciso", 24, 10, None, None, None, "freebsd", None, "minor"),
        "cpe:2.3:a:opnsense:opnsense:24.10:*:*:*:*:*:x64:*",
    ),
    (
        "OPNsense 24.7.5",
        None,
        ("OPNsense", "Deciso", 24, 7, 5, None, None, "freebsd", None, "patch"),
        "cpe:2.3:a:opnsense:opnsense:24.7.5:*:*:*:*:*:*:*",
    ),
    # OPNsense SNMP sysDescr is FreeBSD uname output; its source branch (stable/25.1) gives the series
    (
        "FreeBSD host 14.2-RELEASE-p3 FreeBSD 14.2-RELEASE-p3 stable/25.1-n269769-0381600e81a4 SMP amd64",
        None,
        ("OPNsense", "Deciso", 25, 1, None, None, None, "freebsd", "14.2-RELEASE-p3", "minor"),
        "cpe:2.3:a:opnsense:opnsense:25.1:*:*:*:*:*:x64:*",
    ),
    (
        "FreeBSD OPNsense.home.arpa 15.1-RELEASE-p3 FreeBSD 15.1-RELEASE-p3 stable/26.7-n283797-10516aac4165 SMP amd64",
        None,
        ("OPNsense", "Deciso", 26, 7, None, None, None, "freebsd", "15.1-RELEASE-p3", "minor"),
        "cpe:2.3:a:opnsense:opnsense:26.7:*:*:*:*:*:x64:*",
    ),
    # TrueNAS CORE 12.x/13.x (FreeBSD); NVD: truenas_firmware:13.0:u6.1
    (
        "TrueNAS-13.0-U6.1",
        None,
        ("TrueNAS", "iXsystems", 13, 0, None, "U6.1", None, "freebsd", None, "build"),
        "cpe:2.3:o:ixsystems:truenas_firmware:13.0:u6.1:*:*:*:*:*:*",
    ),
    (
        "TrueNAS-12.0-U5.1 (6c639bd48a). Hardware: amd64 Intel(R) Xeon(R) CPU D-1541 @ 2.10GHz running at 2100 MHz."
        " Software: FreeBSD 12.2-RELEASE-p9 (revision 199506)",
        None,
        ("TrueNAS", "iXsystems", 12, 0, None, "U5.1", None, "freebsd", "12.2-RELEASE-p9", "build"),
        "cpe:2.3:o:ixsystems:truenas_firmware:12.0:u5.1:*:*:*:*:x64:*",
    ),
    (
        "TrueNAS-13.0-U6.4 (5021f909d2). Hardware: amd64 QEMU Virtual CPU version 2.5+ running at 2100 MHz."
        " Software: FreeBSD 13.1-RELEASE-p9 (revision 199506)",
        None,
        ("TrueNAS", "iXsystems", 13, 0, None, "U6.4", None, "freebsd", "13.1-RELEASE-p9", "build"),
        "cpe:2.3:o:ixsystems:truenas_firmware:13.0:u6.4:*:*:*:*:x64:*",
    ),
    # FreeNAS: ixsystems:freenas_firmware from 11.x, the older freenas:freenas application before that
    (
        "FreeNAS-11.3-U5",
        None,
        ("FreeNAS", "iXsystems", 11, 3, None, "U5", None, "freebsd", None, "build"),
        "cpe:2.3:o:ixsystems:freenas_firmware:11.3:u5:*:*:*:*:*:*",
    ),
    (
        "FreeNAS-9.10.2-U6",
        None,
        ("FreeNAS", "iXsystems", 9, 10, 2, "U6", None, "freebsd", None, "build"),
        "cpe:2.3:a:freenas:freenas:9.10.2:u6:*:*:*:*:*:*",
    ),
    # DragonFly BSD: its own kernel
    (
        "DragonFly 6.4-RELEASE",
        None,
        ("DragonFly BSD", "DragonFly BSD", 6, 4, None, None, "RELEASE", "dragonfly", None, "minor"),
        "cpe:2.3:o:dragonflybsd:dragonflybsd:6.4:*:*:*:*:*:*:*",
    ),
    (
        "DragonFly host 6.4-RELEASE DragonFly v6.4.0-RELEASE #0: Fri Dec 30 12:00:00 UTC 2022 root@host:/usr/obj/usr/src/sys/X86_64_GENERIC x86_64",
        None,
        ("DragonFly BSD", "DragonFly BSD", 6, 4, None, None, "RELEASE", "dragonfly", None, "minor"),
        "cpe:2.3:o:dragonflybsd:dragonflybsd:6.4:*:*:*:*:*:x64:*",
    ),
    (
        "DragonFly v6.5.0.123.gabcdef-DEVELOPMENT",
        None,
        ("DragonFly BSD", "DragonFly BSD", 6, 5, 0, None, None, "dragonfly", None, "patch"),
        "cpe:2.3:o:dragonflybsd:dragonflybsd:6.5.0:*:*:*:*:*:*:*",
    ),
    (
        "SSH-2.0-OpenSSH_6.1_hpn13v11 DragonFly-20070328",
        None,
        ("DragonFly BSD", "DragonFly BSD", None, None, None, None, None, "dragonfly", None, "product"),
        "cpe:2.3:o:dragonflybsd:dragonflybsd:*:*:*:*:*:*:*:*",
    ),
    # GhostBSD: free text, the new "<release>-R<FreeBSD base>" form, and os-release
    (
        "GhostBSD 24.04",
        None,
        ("GhostBSD", "GhostBSD", 24, 4, None, None, None, "freebsd", None, "minor"),
        "cpe:2.3:o:ghostbsd:ghostbsd:24.4:*:*:*:*:*:*:*",
    ),
    (
        "GhostBSD 26.1-R15.0p2",
        None,
        ("GhostBSD", "GhostBSD", 26, 1, None, None, None, "freebsd", "15.0-RELEASE-p2", "minor"),
        "cpe:2.3:o:ghostbsd:ghostbsd:26.1:*:*:*:*:*:*:*",
    ),
    (
        "GhostBSD",
        {"os_release": GHOSTBSD_OS_RELEASE},
        ("GhostBSD", "GhostBSD", 24, 4, 1, None, None, "freebsd", None, "patch"),
        "cpe:2.3:o:ghostbsd:ghostbsd:24.4.1:*:*:*:*:*:*:*",
    ),
    # MidnightBSD: its own kernel; sshd's date stamp and Apache's version are not the release
    (
        "MidnightBSD 3.1",
        None,
        ("MidnightBSD", "MidnightBSD", 3, 1, None, None, None, "midnightbsd", None, "minor"),
        "cpe:2.3:a:midnightbsd:midnightbsd:3.1:*:*:*:*:*:*:*",
    ),
    (
        "system: MidnightBSD/4.1",
        None,
        ("MidnightBSD", "MidnightBSD", 4, 1, None, None, None, "midnightbsd", None, "minor"),
        "cpe:2.3:a:midnightbsd:midnightbsd:4.1:*:*:*:*:*:*:*",
    ),
    (
        "SSH-2.0-OpenSSH_10.6 MidnightBSD-20261105",
        None,
        ("MidnightBSD", "MidnightBSD", None, None, None, None, None, "midnightbsd", None, "product"),
        "cpe:2.3:a:midnightbsd:midnightbsd:*:*:*:*:*:*:*:*",
    ),
    (
        "Server: Apache/2.4.71 (MidnightBSD) OpenSSL/3.5.9",
        None,
        ("MidnightBSD", "MidnightBSD", None, None, None, None, None, "midnightbsd", None, "product"),
        "cpe:2.3:a:midnightbsd:midnightbsd:*:*:*:*:*:*:*:*",
    ),
    # HardenedBSD: named, or inferred from its source branch in otherwise FreeBSD uname output
    (
        "HardenedBSD 14.0",
        None,
        ("HardenedBSD", "HardenedBSD", 14, 0, None, None, None, "freebsd", None, "minor"),
        "cpe:2.3:o:hardenedbsd:hardenedbsd:14.0:*:*:*:*:*:*:*",
    ),
    (
        "FreeBSD host 15.0-STABLE FreeBSD 15.0-STABLE #0 hardened/15-stable/main-n300000-0123456789ab GENERIC amd64",
        None,
        ("HardenedBSD", "HardenedBSD", 15, 0, None, None, "STABLE", "freebsd", "15.0-STABLE", "minor"),
        "cpe:2.3:o:hardenedbsd:hardenedbsd:15.0:*:*:*:*:*:x64:*",
    ),
]


# Rows whose derivative comes only from a source branch name, with the branch the evidence must cite.
# Every other derivative row is named in the text and must not be marked inferred.
BSD_DERIVATIVE_INFERRED_BRANCH = {
    "FreeBSD host 14.2-RELEASE-p3 FreeBSD 14.2-RELEASE-p3 stable/25.1-n269769-0381600e81a4 SMP amd64": "stable/25.1",
    "FreeBSD OPNsense.home.arpa 15.1-RELEASE-p3 FreeBSD 15.1-RELEASE-p3 stable/26.7-n283797-10516aac4165 SMP amd64": (
        "stable/26.7"
    ),
    "FreeBSD host 15.0-STABLE FreeBSD 15.0-STABLE #0 hardened/15-stable/main-n300000-0123456789ab GENERIC amd64": (
        "hardened/"
    ),
}


@pytest.mark.parametrize(
    ("text", "data", "fields", "os_key"),
    [
        pytest.param(*case, id=f"bsd_derivative_{i:03d}_{safe_id(case[0])}")
        for i, case in enumerate(BSD_DERIVATIVE_CASES)
    ],
)
def test_bsd_derivatives(text: str, data: dict | None, fields: tuple, os_key: str) -> None:
    """A BSD derivative is named in product/vendor; the BSD underneath goes to kernel_name/kernel_version."""
    result = normalize_os(text, data)
    product, vendor, major, minor, patch, build, channel, kernel_name, kernel_version, precision = fields
    assert result.family == "bsd"
    assert (result.product, result.vendor) == (product, vendor)
    assert (result.version_major, result.version_minor, result.version_patch) == (major, minor, patch)
    assert result.version_build == build
    assert result.channel == channel
    assert (result.kernel_name, result.kernel_version) == (kernel_name, kernel_version)
    assert result.precision == precision
    assert result.os_key == os_key
    # A derivative read only from a source branch name is marked inferred, with capped confidence.
    branch = BSD_DERIVATIVE_INFERRED_BRANCH.get(text)
    if branch is None:
        assert "inferred" not in result.evidence
    else:
        assert branch in result.evidence["inferred"]["product"]
        assert result.confidence <= INFERRED_CONFIDENCE_CAP


def test_bsd_derivative_inferred_branch_rows_exist() -> None:
    """Every row named in BSD_DERIVATIVE_INFERRED_BRANCH is a derivative case, so none is silently skipped."""
    assert set(BSD_DERIVATIVE_INFERRED_BRANCH) <= {case[0] for case in BSD_DERIVATIVE_CASES}


def test_bsd_derivative_named_in_text_sets_distro() -> None:
    result = normalize_os("pfSense host 2.7.2-RELEASE FreeBSD 14.0-CURRENT amd64")
    assert result.distro == "pfsense"


@pytest.mark.parametrize(
    ("text", "family", "product"),
    [
        # A uname hostname named after an appliance is just a hostname
        ("FreeBSD pfsense 14.0-RELEASE FreeBSD 14.0-RELEASE GENERIC amd64", "bsd", "FreeBSD"),
        ("FreeBSD opnsense.home.arpa 14.1-RELEASE FreeBSD 14.1-RELEASE GENERIC amd64", "bsd", "FreeBSD"),
        # FreeBSD's own source branches have no dot
        ("FreeBSD host 14.1-STABLE FreeBSD 14.1-STABLE stable/14-n268000-0123456789ab GENERIC amd64", "bsd", "FreeBSD"),
        # TrueNAS SCALE and 25.04+ run on Linux (live SNMP sysDescr; data/linux.toml, #60)
        (
            "TrueNAS-25.10.8. Hardware: x86_64 Intel(R) Xeon(R) Silver 4210 CPU @ 2.20GHz."
            " Software: Linux 6.12.113-production+truenas (revision #1 SMP PREEMPT_DYNAMIC Tue Nov  3 20:40:38 UTC 2026)",
            "linux",
            "TrueNAS",
        ),
        ("TrueNAS-SCALE-24.10.2", "linux", "TrueNAS SCALE"),
        # "dragonfly" alone names other products
        ("HP Elite Dragonfly G3", None, None),
        ("Dragonfly 1.2.0", None, None),
    ],
)
def test_not_a_bsd_derivative(text: str, family: str | None, product: str | None) -> None:
    """Hostnames, FreeBSD branches, Linux-based TrueNAS and unrelated "dragonfly" names are not derivatives."""
    result = normalize_os(text)
    assert result.family == family
    assert result.product == product
