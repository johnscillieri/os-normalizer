"""Linux CPE vendor/product tokens (issue #9)."""

import pytest

from os_normalizer import normalize_os
from os_normalizer._cpe import _vendor_product_from_cpe_name


def _vp(text, osrel=None):
    parts = normalize_os(text, {"os_release": osrel} if osrel else None).os_key.split(":")
    return parts[3], parts[4]


@pytest.mark.parametrize(
    ("osrel", "expected"),
    [
        ('NAME="Rocky Linux"\nID=rocky\nVERSION_ID="9.4"', ("resf", "rocky_linux")),
        ('NAME="AlmaLinux"\nID=almalinux\nVERSION_ID="9.4"', ("almalinux", "almalinux")),
        ('NAME="CentOS Linux"\nID=centos\nVERSION_ID="7"', ("centos", "centos")),
        ('NAME="Oracle Linux Server"\nID=ol\nVERSION_ID="9.4"', ("oracle", "linux")),
        ('NAME="Alpine Linux"\nID=alpine\nVERSION_ID=3.20.3', ("alpinelinux", "alpine_linux")),
        ('NAME="Arch Linux"\nID=arch', ("archlinux", "arch_linux")),
        ('NAME="Ubuntu"\nID=ubuntu\nVERSION_ID="24.04"', ("canonical", "ubuntu_linux")),
    ],
)
def test_distro_tokens_from_data(osrel, expected):
    assert _vp("Linux host 6.1.0", osrel) == expected


def test_listed_distro_table_tokens_beat_cpe_name():
    # CPE_NAME is kept as evidence, but a listed distro's NVD-checked table tokens are used.
    osrel = 'NAME="Rocky Linux"\nID=rocky\nVERSION_ID="9.4"\nCPE_NAME="cpe:/o:rocky:rocky:9::baseos"'
    r = normalize_os("Linux host 5.14.0", {"os_release": osrel})
    assert r.evidence["cpe_name"] == "cpe:/o:rocky:rocky:9::baseos"
    assert r.os_key == "cpe:2.3:o:resf:rocky_linux:9.4:*:*:*:*:*:*:*"


def test_unlisted_distro_uses_cpe_name_tokens():
    osrel_new = (
        'NAME="NewDistro"\nID=newdistro\nVERSION_ID="1.2"\nCPE_NAME="cpe:2.3:o:newvendor:newdistro:1.2:*:*:*:*:*:*:*"'
    )
    assert _vp("Linux host 6.1.0", osrel_new) == ("newvendor", "newdistro")


def test_unknown_distro_tokens_have_no_escaped_spaces():
    vendor, product = _vp("Linux host 6.1.0", 'NAME="Some Fancy Linux"\nID=fancy\nVERSION_ID="2"')
    assert " " not in vendor + product
    assert "\\" not in vendor + product
    assert product == "some_fancy_linux"


@pytest.mark.parametrize(
    ("cpe", "expected"),
    [
        ("cpe:/o:almalinux:almalinux:9::baseos", ("almalinux", "almalinux")),
        ("cpe:2.3:o:redhat:enterprise_linux:9:*:*:*:*:*:*:*", ("redhat", "enterprise_linux")),
        ("cpe:/a:vendor:app:1", None),
        ("not a cpe", None),
        (None, None),
    ],
)
def test_parse_cpe_name(cpe, expected):
    assert _vendor_product_from_cpe_name(cpe) == expected
