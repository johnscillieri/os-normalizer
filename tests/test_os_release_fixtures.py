"""Real /etc/os-release files for common distros (issue #49).

The fixtures in tests/fixtures/os_release are verbatim copies; SOURCES.md says where each came from.
"""

from pathlib import Path

import pytest

from os_normalizer import normalize_os

FIXTURES = Path(__file__).parent / "fixtures" / "os_release"

# Columns: fixture file, distro, vendor, product, version parts, codename, os_key
OS_RELEASE_CASES = [
    (
        "almalinux-10.3",
        "almalinux",
        "AlmaLinux",
        "AlmaLinux",
        (10, 3, None),
        "Mauve Lion",
        "cpe:2.3:o:almalinux:almalinux:10.3:*:*:*:*:*:*:*",
    ),
    (
        "almalinux-8.10",
        "almalinux",
        "AlmaLinux",
        "AlmaLinux",
        (8, 10, None),
        "Cerulean Leopard",
        "cpe:2.3:o:almalinux:almalinux:8.10:*:*:*:*:*:*:*",
    ),
    (
        "almalinux-9.5",
        "almalinux",
        "AlmaLinux",
        "AlmaLinux",
        (9, 5, None),
        "Teal Serval",
        "cpe:2.3:o:almalinux:almalinux:9.5:*:*:*:*:*:*:*",
    ),
    (
        "alpine-3.20",
        "alpine",
        "Alpine",
        "Alpine Linux",
        (3, 20, 10),
        None,
        "cpe:2.3:o:alpinelinux:alpine_linux:3.20.10:*:*:*:*:*:*:*",
    ),
    (
        "alpine-3.21",
        "alpine",
        "Alpine",
        "Alpine Linux",
        (3, 21, 10),
        None,
        "cpe:2.3:o:alpinelinux:alpine_linux:3.21.10:*:*:*:*:*:*:*",
    ),
    (
        "amzn-2",
        "amzn",
        "Amazon",
        "Amazon Linux",
        (2, None, None),
        None,
        "cpe:2.3:o:amazon:amazon_linux:2:*:*:*:*:*:*:*",
    ),
    (
        "amzn-2023",
        "amzn",
        "Amazon",
        "Amazon Linux",
        (2023, None, None),
        None,
        "cpe:2.3:o:amazon:amazon_linux:2023:*:*:*:*:*:*:*",
    ),
    (
        "arch",
        "arch",
        "Arch",
        "Arch Linux",
        (20261129, 0, 632636),
        None,
        "cpe:2.3:o:archlinux:arch_linux:*:*:*:*:*:*:*:*",
    ),
    (
        "centos-7",
        "centos",
        "Red Hat",
        "CentOS Linux",
        (7, None, None),
        "Core",
        "cpe:2.3:o:centos:centos:7:*:*:*:*:*:*:*",
    ),
    (
        "centos-stream-10",
        "centos",
        "Red Hat",
        "CentOS Stream",
        (10, None, None),
        "Coughlan",
        "cpe:2.3:o:centos:centos:10:*:*:*:*:*:*:*",
    ),
    (
        "centos-stream-9",
        "centos",
        "Red Hat",
        "CentOS Stream",
        (9, None, None),
        None,
        "cpe:2.3:o:centos:centos:9:*:*:*:*:*:*:*",
    ),
    (
        "clear-linux-os",
        "clear-linux-os",
        "Intel",
        "Clear Linux OS",
        (43630, None, None),
        None,
        "cpe:2.3:o:intel:clear_linux_os:43630:*:*:*:*:*:*:*",
    ),
    (
        "coreos-766.3.0",
        "coreos",
        "CoreOS",
        "CoreOS",
        (766, 3, 0),
        None,
        "cpe:2.3:o:coreos:container_linux:766.3.0:*:*:*:*:*:*:*",
    ),
    (
        "debian-12",
        "debian",
        "Debian",
        "Debian GNU/Linux",
        (12, None, None),
        "Bookworm",
        "cpe:2.3:o:debian:debian_linux:12:*:*:*:*:*:*:*",
    ),
    (
        "devuan-5",
        "devuan",
        "Devuan",
        "Devuan GNU/Linux",
        (5, None, None),
        "Daedalus",
        "cpe:2.3:o:devuan:devuan:5:*:*:*:*:*:*:*",
    ),
    (
        "elementary-7",
        "elementary",
        "elementary",
        "elementary OS",
        (7, None, None),
        "Horus",
        "cpe:2.3:o:elementary:elementary_os:7:*:*:*:*:*:*:*",
    ),
    (
        "endeavouros",
        "endeavouros",
        "EndeavourOS",
        "EndeavourOS",
        (None, None, None),
        None,
        "cpe:2.3:o:endeavouros:endeavouros:*:*:*:*:*:*:*:*",
    ),
    (
        "fedora-41",
        "fedora",
        "Fedora Project",
        "Fedora Linux",
        (41, None, None),
        None,  # VARIANT="Container Image" and VERSION_CODENAME="": a variant, not a codename
        "cpe:2.3:o:fedoraproject:fedora:41:*:*:*:*:*:*:*",
    ),
    (
        "flatcar-4459.0.0",
        "flatcar",
        "Flatcar",
        "Flatcar Container Linux by Kinvolk",
        (4459, 0, 0),
        "Oklo",
        "cpe:2.3:o:flatcar-linux:flatcar_linux:4459.0.0:*:*:*:*:*:*:*",
    ),
    ("gentoo", "gentoo", "Gentoo", "Gentoo", (2, 18, None), None, "cpe:2.3:o:gentoo:linux:*:*:*:*:*:*:*:*"),
    (
        "kali-2026.4",
        "kali",
        "OffSec",
        "Kali GNU/Linux",
        (2026, 4, None),
        "Kali-Rolling",
        "cpe:2.3:o:kali:kali_linux:2026.4:*:*:*:*:*:*:*",
    ),
    (
        "linuxmint-21.3",
        "linuxmint",
        "Linux Mint",
        "Linux Mint",
        (21, 3, None),
        "Virginia",
        "cpe:2.3:o:linuxmint:linux_mint:21.3:*:*:*:*:*:*:*",
    ),
    (
        "linuxmint-22.3",
        "linuxmint",
        "Linux Mint",
        "Linux Mint",
        (22, 3, None),
        "Zena",
        "cpe:2.3:o:linuxmint:linux_mint:22.3:*:*:*:*:*:*:*",
    ),
    (
        "manjaro",
        "manjaro",
        "Manjaro",
        "Manjaro Linux",
        (None, None, None),
        None,
        "cpe:2.3:o:manjaro:manjaro_linux:*:*:*:*:*:*:*:*",
    ),
    ("nixos-18.09", "nixos", "NixOS", "NixOS", (18, 9, 1436), "Jellyfish", "cpe:2.3:o:nixos:nixos:18.09:*:*:*:*:*:*:*"),
    (
        "ol-8.10",
        "ol",
        "Oracle",
        "Oracle Linux Server",
        (8, 10, None),
        None,
        "cpe:2.3:o:oracle:linux:8.10:*:*:*:*:*:*:*",
    ),
    ("ol-9.9", "ol", "Oracle", "Oracle Linux Server", (9, 9, None), None, "cpe:2.3:o:oracle:linux:9.9:*:*:*:*:*:*:*"),
    (
        "opensuse-leap-15.5",
        "opensuse-leap",
        "openSUSE",
        "openSUSE Leap",
        (15, 5, None),
        None,
        "cpe:2.3:o:opensuse:leap:15.5:*:*:*:*:*:*:*",
    ),
    (
        "opensuse-leap-15.6",
        "opensuse-leap",
        "openSUSE",
        "openSUSE Leap",
        (15, 6, None),
        None,
        "cpe:2.3:o:opensuse:leap:15.6:*:*:*:*:*:*:*",
    ),
    (
        "opensuse-leap-16.0",
        "opensuse-leap",
        "openSUSE",
        "openSUSE Leap",
        (16, 0, None),
        None,
        "cpe:2.3:o:opensuse:leap:16.0:*:*:*:*:*:*:*",
    ),
    (
        "opensuse-tumbleweed",
        "opensuse-tumbleweed",
        "openSUSE",
        "openSUSE Tumbleweed",
        (20261204, None, None),
        None,
        "cpe:2.3:o:opensuse:tumbleweed:*:*:*:*:*:*:*:*",
    ),
    (
        "parrot-7.4",
        "parrot",
        "Parrot Security",
        "Parrot Security",
        (7, 4, None),
        "Echo",
        "cpe:2.3:o:parrotsec:parrot_os:7.4:*:*:*:*:*:*:*",
    ),
    (
        "photon-5.0",
        "photon",
        "VMware",
        "VMware Photon OS",
        (5, 0, None),
        None,
        "cpe:2.3:o:vmware:photon_os:5.0:*:*:*:*:*:*:*",
    ),
    (
        "pop-22.04",
        "pop",
        "System76",
        "Pop!_OS",
        (22, 4, None),
        "Jammy",
        "cpe:2.3:o:system76:pop_os:22.04:*:*:*:*:*:*:*",
    ),
    (
        "raspbian-10",
        "raspbian",
        "Raspberry Pi",
        "Raspbian GNU/Linux",
        (10, None, None),
        "Buster",
        "cpe:2.3:o:raspberrypi:raspbian:10:*:*:*:*:*:*:*",
    ),
    (
        "raspbian-11",
        "raspbian",
        "Raspberry Pi",
        "Raspbian GNU/Linux",
        (11, None, None),
        "Bullseye",
        "cpe:2.3:o:raspberrypi:raspbian:11:*:*:*:*:*:*:*",
    ),
    (
        "rhel-9.9",
        "rhel",
        "Red Hat",
        "Red Hat Enterprise Linux",
        (9, 9, None),
        "Plow",
        "cpe:2.3:o:redhat:enterprise_linux:9:*:*:*:*:*:*:*",
    ),
    (
        "rocky-10.2",
        "rocky",
        "Rocky",
        "Rocky Linux",
        (10, 2, None),
        "Red Quartz",
        "cpe:2.3:o:resf:rocky_linux:10.2:*:*:*:*:*:*:*",
    ),
    (
        "rocky-8.10",
        "rocky",
        "Rocky",
        "Rocky Linux",
        (8, 10, None),
        "Green Obsidian",
        "cpe:2.3:o:resf:rocky_linux:8.10:*:*:*:*:*:*:*",
    ),
    (
        "rocky-9.5",
        "rocky",
        "Rocky",
        "Rocky Linux",
        (9, 5, None),
        "Blue Onyx",
        "cpe:2.3:o:resf:rocky_linux:9.5:*:*:*:*:*:*:*",
    ),
    (
        "sles-12.5",
        "sles",
        "SUSE",
        "SLES",
        (12, 5, None),
        None,
        "cpe:2.3:o:suse:linux_enterprise_server:12:sp5:*:*:*:*:*:*",
    ),
    (
        "sles-15.6",
        "sles",
        "SUSE",
        "SLES",
        (15, 6, None),
        None,
        "cpe:2.3:o:suse:linux_enterprise_server:15:sp6:*:*:*:*:*:*",
    ),
    (
        "sles-16.0",
        "sles",
        "SUSE",
        "SLES",
        (16, 0, None),
        None,
        "cpe:2.3:o:suse:linux_enterprise_server:16:*:*:*:*:*:*:*",
    ),
    (
        "sles_sap-12.3",
        "sles",
        "SUSE",
        "SLES",
        (12, 3, None),
        None,
        "cpe:2.3:o:suse:linux_enterprise_server:12:sp3:*:*:*:*:*:*",
    ),
    (
        "suse-microos-5.1",
        "suse-microos",
        "SUSE",
        "SLE Micro",
        (5, 1, None),
        None,
        "cpe:2.3:o:suse:linux_enterprise_micro:5.1:*:*:*:*:*:*:*",
    ),
    (
        "ubuntu-24.04",
        "ubuntu",
        "Canonical",
        "Ubuntu",
        (24, 4, None),
        "Noble",
        "cpe:2.3:o:canonical:ubuntu_linux:24.04:*:*:*:*:*:*:*",
    ),
    ("void", "void", "Void", "Void", (None, None, None), None, "cpe:2.3:o:voidlinux:void_linux:*:*:*:*:*:*:*:*"),
    (
        "wolfi",
        "wolfi",
        "Chainguard",
        "Wolfi",
        (20230201, None, None),
        None,
        "cpe:2.3:o:chainguard:wolfi:*:*:*:*:*:*:*:*",
    ),
    ("zorin-16", "zorin", "Zorin", "Zorin OS", (16, None, None), "Focal", "cpe:2.3:o:zorin:zorin_os:16:*:*:*:*:*:*:*"),
]

# PRETTY_NAME from each fixture, parsed as free text with no os-release: distro, os_key
PRETTY_NAME_CASES = [
    ("AlmaLinux 10.3 (Mauve Lion)", "almalinux", "cpe:2.3:o:almalinux:almalinux:10.3:*:*:*:*:*:*:*"),
    ("AlmaLinux 8.10 (Cerulean Leopard)", "almalinux", "cpe:2.3:o:almalinux:almalinux:8.10:*:*:*:*:*:*:*"),
    ("AlmaLinux 9.5 (Teal Serval)", "almalinux", "cpe:2.3:o:almalinux:almalinux:9.5:*:*:*:*:*:*:*"),
    ("Alpine Linux v3.20", "alpine", "cpe:2.3:o:alpinelinux:alpine_linux:3.20:*:*:*:*:*:*:*"),
    ("Alpine Linux v3.21", "alpine", "cpe:2.3:o:alpinelinux:alpine_linux:3.21:*:*:*:*:*:*:*"),
    ("Amazon Linux 2", "amzn", "cpe:2.3:o:amazon:amazon_linux:2:*:*:*:*:*:*:*"),
    ("Amazon Linux 2023.12.20261127", "amzn", "cpe:2.3:o:amazon:amazon_linux:2023:*:*:*:*:*:*:*"),
    ("Arch Linux", "arch", "cpe:2.3:o:archlinux:arch_linux:*:*:*:*:*:*:*:*"),
    ("CentOS Linux 7 (Core)", "centos", "cpe:2.3:o:centos:centos:7:*:*:*:*:*:*:*"),
    ("CentOS Stream 10 (Coughlan)", "centos", "cpe:2.3:o:centos:centos:10:*:*:*:*:*:*:*"),
    ("CentOS Stream 9", "centos", "cpe:2.3:o:centos:centos:9:*:*:*:*:*:*:*"),
    ("Clear Linux OS", "clear-linux-os", "cpe:2.3:o:intel:clear_linux_os:*:*:*:*:*:*:*:*"),
    ("CoreOS 766.3.0", "coreos", "cpe:2.3:o:coreos:container_linux:766.3.0:*:*:*:*:*:*:*"),
    ("Debian GNU/Linux 12 (bookworm)", "debian", "cpe:2.3:o:debian:debian_linux:12:*:*:*:*:*:*:*"),
    ("Devuan GNU/Linux 5 (daedalus)", "devuan", "cpe:2.3:o:devuan:devuan:5:*:*:*:*:*:*:*"),
    ("elementary OS 7 Horus", "elementary", "cpe:2.3:o:elementary:elementary_os:7:*:*:*:*:*:*:*"),
    ("EndeavourOS", "endeavouros", "cpe:2.3:o:endeavouros:endeavouros:*:*:*:*:*:*:*:*"),
    ("Fedora Linux 41 (Container Image)", "fedora", "cpe:2.3:o:fedoraproject:fedora:41:*:*:*:*:*:*:*"),
    (
        "Flatcar Container Linux by Kinvolk 4459.0.0 (Oklo)",
        "flatcar",
        "cpe:2.3:o:flatcar-linux:flatcar_linux:4459.0.0:*:*:*:*:*:*:*",
    ),
    ("Gentoo Linux", "gentoo", "cpe:2.3:o:gentoo:linux:*:*:*:*:*:*:*:*"),
    ("Kali GNU/Linux Rolling", "kali", "cpe:2.3:o:kali:kali_linux:*:*:*:*:*:*:*:*"),
    ("Linux Mint 21.3", "linuxmint", "cpe:2.3:o:linuxmint:linux_mint:21.3:*:*:*:*:*:*:*"),
    ("Linux Mint 22.3", "linuxmint", "cpe:2.3:o:linuxmint:linux_mint:22.3:*:*:*:*:*:*:*"),
    ("Manjaro Linux", "manjaro", "cpe:2.3:o:manjaro:manjaro_linux:*:*:*:*:*:*:*:*"),
    ("NixOS 18.09.1436.a7fd4310c0c (Jellyfish)", "nixos", "cpe:2.3:o:nixos:nixos:18.09:*:*:*:*:*:*:*"),
    ("openSUSE Leap 15.5", "opensuse-leap", "cpe:2.3:o:opensuse:leap:15.5:*:*:*:*:*:*:*"),
    ("openSUSE Leap 15.6", "opensuse-leap", "cpe:2.3:o:opensuse:leap:15.6:*:*:*:*:*:*:*"),
    ("openSUSE Leap 16.0", "opensuse-leap", "cpe:2.3:o:opensuse:leap:16.0:*:*:*:*:*:*:*"),
    ("openSUSE Tumbleweed", "opensuse-tumbleweed", "cpe:2.3:o:opensuse:tumbleweed:*:*:*:*:*:*:*:*"),
    ("Oracle Linux Server 8.10", "ol", "cpe:2.3:o:oracle:linux:8.10:*:*:*:*:*:*:*"),
    ("Oracle Linux Server 9.9", "ol", "cpe:2.3:o:oracle:linux:9.9:*:*:*:*:*:*:*"),
    ("Parrot Security 7.4 (echo)", "parrot", "cpe:2.3:o:parrotsec:parrot_os:7.4:*:*:*:*:*:*:*"),
    ("Pop!_OS 22.04 LTS", "pop", "cpe:2.3:o:system76:pop_os:22.04:*:*:*:*:*:*:*"),
    ("Raspbian GNU/Linux 10 (buster)", "raspbian", "cpe:2.3:o:raspberrypi:raspbian:10:*:*:*:*:*:*:*"),
    ("Raspbian GNU/Linux 11 (bullseye)", "raspbian", "cpe:2.3:o:raspberrypi:raspbian:11:*:*:*:*:*:*:*"),
    ("Red Hat Enterprise Linux 9.9 (Plow)", "rhel", "cpe:2.3:o:redhat:enterprise_linux:9:*:*:*:*:*:*:*"),
    ("Rocky Linux 10.2 (Red Quartz)", "rocky", "cpe:2.3:o:resf:rocky_linux:10.2:*:*:*:*:*:*:*"),
    ("Rocky Linux 8.10 (Green Obsidian)", "rocky", "cpe:2.3:o:resf:rocky_linux:8.10:*:*:*:*:*:*:*"),
    ("Rocky Linux 9.5 (Blue Onyx)", "rocky", "cpe:2.3:o:resf:rocky_linux:9.5:*:*:*:*:*:*:*"),
    ("SUSE Linux Enterprise Micro 5.1", "sle-micro", "cpe:2.3:o:suse:linux_enterprise_micro:5.1:*:*:*:*:*:*:*"),
    ("SUSE Linux Enterprise Server 12 SP3", "sles", "cpe:2.3:o:suse:linux_enterprise_server:12:sp3:*:*:*:*:*:*"),
    ("SUSE Linux Enterprise Server 12 SP5", "sles", "cpe:2.3:o:suse:linux_enterprise_server:12:sp5:*:*:*:*:*:*"),
    ("SUSE Linux Enterprise Server 15 SP6", "sles", "cpe:2.3:o:suse:linux_enterprise_server:15:sp6:*:*:*:*:*:*"),
    ("SUSE Linux Enterprise Server 16.0", "sles", "cpe:2.3:o:suse:linux_enterprise_server:16:*:*:*:*:*:*:*"),
    ("Ubuntu 24.04.5 LTS", "ubuntu", "cpe:2.3:o:canonical:ubuntu_linux:24.04:*:*:*:*:*:*:*"),
    ("VMware Photon OS/Linux", "photon", "cpe:2.3:o:vmware:photon_os:*:*:*:*:*:*:*:*"),
    ("Void Linux", "void", "cpe:2.3:o:voidlinux:void_linux:*:*:*:*:*:*:*:*"),
    ("Wolfi", "wolfi", "cpe:2.3:o:chainguard:wolfi:*:*:*:*:*:*:*:*"),
    ("Zorin OS 16", "zorin", "cpe:2.3:o:zorin:zorin_os:16:*:*:*:*:*:*:*"),
]


def _fixture_names() -> set[str]:
    return {p.name for p in FIXTURES.iterdir() if p.name not in ("SOURCES.md", "LICENSE.chef-os_release")}


def test_every_fixture_has_a_case_and_a_source():
    names = _fixture_names()
    assert names == {case[0] for case in OS_RELEASE_CASES}
    sources = (FIXTURES / "SOURCES.md").read_text(encoding="utf-8")
    assert all(f"`{name}`" in sources for name in names)


@pytest.mark.parametrize(
    ("fixture", "distro", "vendor", "product", "version", "codename", "os_key"),
    OS_RELEASE_CASES,
    ids=[case[0] for case in OS_RELEASE_CASES],
)
def test_os_release_fixture(fixture, distro, vendor, product, version, codename, os_key):
    text = (FIXTURES / fixture).read_text(encoding="utf-8")
    r = normalize_os("Linux", {"os_release": text})
    assert r.family == "linux"
    assert r.distro == distro
    assert r.vendor == vendor
    assert r.product == product
    assert (r.version_major, r.version_minor, r.version_patch) == version
    assert r.codename == codename
    assert r.os_key == os_key


@pytest.mark.parametrize(("pretty_name", "distro", "os_key"), PRETTY_NAME_CASES, ids=[c[0] for c in PRETTY_NAME_CASES])
def test_pretty_name_free_text(pretty_name, distro, os_key):
    r = normalize_os(pretty_name)
    assert r.family == "linux"
    assert r.distro == distro
    assert r.os_key == os_key
    # A PRETTY_NAME names no kernel; the distro release must not be read as one (#74)
    assert r.kernel_version is None


@pytest.mark.parametrize(
    ("text", "distro", "os_key"),
    [
        # "Linux Mint" isn't `uname -a` with a host called "Mint"; "Linux mint 5.15.0-91-generic" is.
        ("Linux Mint 21.3 Virginia", "linuxmint", "cpe:2.3:o:linuxmint:linux_mint:21.3:*:*:*:*:*:*:*"),
        ("Linux mint 5.15.0-91-generic x86_64", None, "cpe:2.3:o:linux:linux:*:*:*:*:*:*:x64:*"),
        ("SUSE Linux Enterprise Server 15 SP6", "sles", "cpe:2.3:o:suse:linux_enterprise_server:15:sp6:*:*:*:*:*:*"),
        ("SUSE Linux Enterprise Server 15", "sles", "cpe:2.3:o:suse:linux_enterprise_server:15:*:*:*:*:*:*:*"),
        ("Fedora CoreOS 41.20241215.3.0", "fedora", "cpe:2.3:o:fedoraproject:fedora:41:*:*:*:*:*:*:*"),
        ("Ubuntu Core 22", "ubuntu-core", "cpe:2.3:o:canonical:ubuntu_core:22:*:*:*:*:*:*:*"),
        ("Talos Linux 1.8.4", "talos", "cpe:2.3:o:siderolabs:talos_linux:1.8.4:*:*:*:*:*:*:*"),
        ("Bottlerocket OS 1.26.1", "bottlerocket", "cpe:2.3:o:amazon:bottlerocket:1.26.1:*:*:*:*:*:*:*"),
    ],
)
def test_distro_free_text(text, distro, os_key):
    r = normalize_os(text)
    assert r.distro == distro
    assert r.os_key == os_key


def test_os_release_only_is_detected():
    kali = normalize_os("", {"os_release": 'NAME="Kali GNU/Linux"\nID=kali\nVERSION_ID="2024.1"'})
    assert kali.family == "linux"
    assert kali.os_key == "cpe:2.3:o:kali:kali_linux:2024.1:*:*:*:*:*:*:*"
    freebsd = normalize_os("", {"os_release": 'NAME=FreeBSD\nID=freebsd\nVERSION_ID="14.1-RELEASE"'})
    assert freebsd.family == "bsd"


def test_listed_distro_ignores_os_release_cpe_name():
    # SUSE's CPE_NAME tokens (suse:sles) aren't in NVD; the table's (suse:linux_enterprise_server) are.
    text = (FIXTURES / "sles-15.6").read_text(encoding="utf-8")
    r = normalize_os("Linux", {"os_release": text})
    assert r.evidence["cpe_name"] == "cpe:/o:suse:sles:15:sp6"
    assert r.os_key.startswith("cpe:2.3:o:suse:linux_enterprise_server:15:sp6:")


def test_sles_sap_id_is_sles():
    r = normalize_os("Linux", {"os_release": 'NAME="SLES_SAP"\nID="sles_sap"\nVERSION_ID="15.5"'})
    assert r.vendor == "SUSE"
    assert r.os_key == "cpe:2.3:o:suse:linux_enterprise_server:15:sp5:*:*:*:*:*:*"


def test_unlisted_distro_token_has_no_punctuation():
    # An unlisted derivative keeps its own name (not its ID_LIKE parent's CPE), minus punctuation.
    osrel = 'NAME="MX Linux/GNU!"\nID=mx\nID_LIKE=debian\nVERSION_ID="23"'
    r = normalize_os("Linux", {"os_release": osrel})
    assert r.like_distros == ["debian"]
    assert r.os_key == "cpe:2.3:o:linux:mx_linux_gnu:23:*:*:*:*:*:*:*"
