"""Linux distro detection from free text without os-release (issue #8)."""

import pytest

from os_normalizer import normalize_os


@pytest.mark.parametrize(
    ("text", "distro", "product", "version", "codename"),
    [
        ("Linux 6.8.0-45-generic Ubuntu 24.04", "ubuntu", "Ubuntu", (24, 4, None), "Noble"),
        ("Ubuntu 22.04.4 LTS Linux", "ubuntu", "Ubuntu", (22, 4, 4), "Jammy"),
        ("Red Hat Enterprise Linux release 9.4 (Plow) Linux", "rhel", "Red Hat Enterprise Linux", (9, 4, None), None),
        ("CentOS Linux release 7.9.2009 (Core) Linux 3.10.0", "centos", "CentOS Linux", (7, 9, 2009), None),
        ("Debian GNU/Linux 12 (bookworm) Linux", "debian", "Debian GNU/Linux", (12, None, None), "Bookworm"),
        ("Rocky Linux 9.3 Linux 5.14.0", "rocky", "Rocky Linux", (9, 3, None), None),
        ("Oracle Linux Server release 8.9 Linux", "ol", "Oracle Linux Server", (8, 9, None), None),
    ],
)
def test_distro_from_text(text, distro, product, version, codename):
    r = normalize_os(text)
    assert r.family == "linux"
    assert r.distro == distro
    assert r.product == product
    assert (r.version_major, r.version_minor, r.version_patch) == version
    assert r.codename == codename
    assert r.evidence["distro_source"] == "text"
    assert "inferred" not in r.evidence


def test_lts_channel_from_text():
    assert normalize_os("Ubuntu 22.04.4 LTS Linux").channel == "LTS"


def test_ubuntu_cpe_from_text():
    assert normalize_os("Linux 6.8.0-45-generic Ubuntu 24.04").os_key.startswith(
        "cpe:2.3:o:canonical:ubuntu_linux:24.04:"
    )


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
