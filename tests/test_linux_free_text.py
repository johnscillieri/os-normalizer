"""Linux distro detection from free text without os-release (issue #8)."""

import pytest

from os_normalizer import normalize_os


@pytest.mark.parametrize(
    ("text", "distro", "product", "version", "codename", "channel", "kernel_version", "os_key"),
    [
        (
            "Linux 6.8.0-45-generic Ubuntu 24.04",
            "ubuntu",
            "Ubuntu",
            (24, 4, None),
            "Noble",
            None,
            "6.8.0-45-generic",
            "cpe:2.3:o:canonical:ubuntu_linux:24.04:*:*:*:*:*:*:*",
        ),
        # "LTS" in the text becomes the channel.
        (
            "Ubuntu 22.04.4 LTS Linux",
            "ubuntu",
            "Ubuntu",
            (22, 4, 4),
            "Jammy",
            "LTS",
            None,
            "cpe:2.3:o:canonical:ubuntu_linux:22.04:*:*:*:*:*:*:*",
        ),
        (
            "Red Hat Enterprise Linux release 9.4 (Plow) Linux",
            "rhel",
            "Red Hat Enterprise Linux",
            (9, 4, None),
            None,
            None,
            None,
            "cpe:2.3:o:redhat:enterprise_linux:9:*:*:*:*:*:*:*",
        ),
        (
            "CentOS Linux release 7.9.2009 (Core) Linux 3.10.0",
            "centos",
            "CentOS Linux",
            (7, 9, 2009),
            None,
            None,
            "3.10.0",
            "cpe:2.3:o:centos:centos:7.9.2009:*:*:*:*:*:*:*",
        ),
        (
            "Debian GNU/Linux 12 (bookworm) Linux",
            "debian",
            "Debian GNU/Linux",
            (12, None, None),
            "Bookworm",
            None,
            None,
            "cpe:2.3:o:debian:debian_linux:12:*:*:*:*:*:*:*",
        ),
        (
            "Rocky Linux 9.3 Linux 5.14.0",
            "rocky",
            "Rocky Linux",
            (9, 3, None),
            None,
            None,
            "5.14.0",
            "cpe:2.3:o:resf:rocky_linux:9.3:*:*:*:*:*:*:*",
        ),
        (
            "Oracle Linux Server release 8.9 Linux",
            "ol",
            "Oracle Linux Server",
            (8, 9, None),
            None,
            None,
            None,
            "cpe:2.3:o:oracle:linux:8.9:*:*:*:*:*:*:*",
        ),
    ],
)
def test_distro_from_text(text, distro, product, version, codename, channel, kernel_version, os_key):
    r = normalize_os(text)
    assert r.kernel_version == kernel_version
    assert r.family == "linux"
    assert r.distro == distro
    assert r.product == product
    assert (r.version_major, r.version_minor, r.version_patch) == version
    assert r.codename == codename
    assert r.channel == channel
    assert r.os_key == os_key
    assert r.evidence["distro_source"] == "text"
    assert "inferred" not in r.evidence


def test_uname_hostname_is_not_a_distro():
    r = normalize_os("Linux debian 6.1.0-18-amd64 x86_64")
    assert r.product == "Linux"
    assert r.distro is None
    assert r.version_major is None


def test_os_release_wins_over_text():
    r = normalize_os(
        "Ubuntu 20.04 Linux",
        {"os_release": 'NAME="Debian GNU/Linux"\nID=debian\nVERSION_ID="12"'},
    )
    assert r.distro == "debian"
    assert r.version_major == 12
    assert "distro_source" not in r.evidence


def test_plain_kernel_banner_unchanged():
    r = normalize_os("Linux host 5.15.0-122-generic x86_64")
    assert r.product == "Linux"
    assert r.distro is None


@pytest.mark.parametrize(
    ("text", "distro", "version", "kernel_version"),
    [
        # The distro's release is not the kernel (#74)
        ("Rocky Linux 9.3 Linux 5.14.0", "rocky", (9, 3), "5.14.0"),
        ("Linux Mint 21.3", "linuxmint", (21, 3), None),
        ("Red Hat Enterprise Linux release 9.4", "rhel", (9, 4), None),
        ("CentOS Linux 7.9.2009", "centos", (7, 9), None),
        ("Kali Linux 2024.1", "kali", (2024, 1), None),
        ("Amazon Linux 2023.4.20240401", "amzn", (2023, 4), None),
        # A real kernel before or after the distro keeps its full release
        ("Debian GNU/Linux 12 (bookworm) Linux 6.1.0-18-amd64", "debian", (12, None), "6.1.0-18-amd64"),
        ("Linux 6.8.0-45-generic Ubuntu 24.04", "ubuntu", (24, 4), "6.8.0-45-generic"),
        ("Ubuntu 24.04 Linux 6.8.0-45-generic", "ubuntu", (24, 4), "6.8.0-45-generic"),
        # No distro: the kernel comes from the text, or from uname with a host named after a distro
        ("Linux 6.1", None, (None, None), "6.1"),
        ("Linux mint 6.5.0-14-generic #14 SMP x86_64", None, (None, None), "6.5.0-14-generic"),
        ("Linux debian 6.1.0-18-amd64 x86_64", None, (None, None), "6.1.0-18-amd64"),
        # A kernel tag still names the distro
        ("Linux 5.14.0-362.el9.x86_64", "rhel", (9, None), "5.14.0-362.el9.x86_64"),
    ],
)
def test_kernel_version_is_not_the_distro_release(text, distro, version, kernel_version):
    r = normalize_os(text)
    assert r.distro == distro
    assert (r.version_major, r.version_minor) == version
    assert r.kernel_version == kernel_version


def test_kernel_version_ignores_text_distro_with_os_release():
    r = normalize_os("Rocky Linux 9.3", {"os_release": 'NAME="Rocky Linux"\nID=rocky\nVERSION_ID="9.3"'})
    assert (r.distro, r.version_major, r.version_minor) == ("rocky", 9, 3)
    assert r.kernel_version is None
