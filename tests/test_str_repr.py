"""Tests for the OSData __str__ (and __repr__) formatting.

These tests instantiate OSData directly to validate formatting behavior,
independent of parsing logic.
"""

import itertools
from dataclasses import replace

import pytest

from os_normalizer import OSData, OSFamily, PrecisionLevel, normalize_os


def test_str_windows_11_build():
    p = OSData(
        family=OSFamily.WINDOWS,
        vendor="Microsoft",
        product="Windows 11",
        edition="Enterprise",
        release="23H2",
        version_major=10,
        version_minor=0,
        version_build="22631",
        kernel_name="nt",
        kernel_version="10.0.22631",
        arch="x86_64",
        precision=PrecisionLevel.BUILD,
        confidence=0.85,
    )
    assert str(p) == "Microsoft Windows 11 Enterprise (23H2) 10.0.22631 x86_64"


def test_str_windows_7_build():
    p = OSData(
        family=OSFamily.WINDOWS,
        vendor="Microsoft",
        product="Windows 7",
        edition="Professional",
        version_major=6,
        version_minor=1,
        version_build="7600",
        kernel_name="nt",
        kernel_version="6.1.7600",
        arch="x86_64",
        precision=PrecisionLevel.BUILD,
        confidence=0.85,
        evidence={"hit": "windows", "nt_version": "6.1"},
        os_key="cpe:2.3:o:microsoft:windows_7:6.1.7600:*:*:*:*:*:x64:*",
    )
    assert str(p) == "Microsoft Windows 7 Professional 6.1.7600 x86_64"


def test_str_linux_ubuntu_patch():
    p = OSData(
        family=OSFamily.LINUX,
        vendor="Canonical",
        product="Ubuntu",
        version_major=22,
        version_minor=4,
        version_patch=4,
        channel="LTS",
        kernel_name="linux",
        kernel_version="5.15.0-122-generic",
        arch="x86_64",
        precision=PrecisionLevel.PATCH,
        confidence=0.8,
    )
    assert str(p) == "Canonical Ubuntu 22.4.4 (LTS) x86_64 [kernel: linux 5.15.0-122-generic] {patch:0.80}"


def test_str_macos_major_arm64():
    p = OSData(
        family=OSFamily.MACOS,
        vendor="Apple",
        product="macOS",
        codename="Sequoia",
        version_major=15,
        kernel_name="darwin",
        kernel_version="24.0.0",
        arch="arm64",
        precision=PrecisionLevel.MAJOR,
        confidence=0.7,
    )
    assert str(p) == "Apple macOS 15 (Sequoia) arm64 [kernel: darwin 24.0.0] {major:0.70}"


def test_str_network_ios_xe_build():
    p = OSData(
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
    )
    assert str(p) == (
        "Cisco IOS XE 17.9.1 build 17.9.1a universalk9 (Amsterdam) "
        "[kernel: ios-xe] [hw: C9300-24T] "
        "[build: c9300-universalk9.17.9.1a.SPA.bin] {build:0.85}"
    )


def test_repr_delegates_to_str():
    p = OSData(vendor="Acme", product="WidgetOS", precision=PrecisionLevel.PRODUCT, confidence=0.6)
    # __repr__ is prefixed with OSData(...)
    assert repr(p).startswith("OSData(")
    assert "Acme WidgetOS" in repr(p)


# --- Windows results with missing version fields (#105) ---


def _windows(
    product: str,
    *,
    major: int | None = None,
    minor: int | None = None,
    build: str | None = None,
    release: str | None = None,
) -> OSData:
    return OSData(
        family=OSFamily.WINDOWS,
        vendor="Microsoft",
        product=product,
        version_major=major,
        version_minor=minor,
        version_build=build,
        release=release,
    )


def test_str_windows_family_only():
    assert str(_windows("Windows")) == "Microsoft Windows"


def test_str_windows_product_only():
    assert str(_windows("Windows Server 2019")) == "Microsoft Windows Server 2019"


def test_str_windows_nt_version_without_build():
    p = _windows("Windows 10", major=10, minor=0)
    assert str(p) == "Microsoft Windows 10 10.0"


def test_str_windows_kernel_version_is_not_printed():
    # kernel_version repeats the NT version (#190), which str() already prints.
    p = replace(_windows("Windows 10/11", major=10, minor=0), kernel_version="10.0")
    assert str(p) == "Microsoft Windows 10/11 10.0"


def test_str_windows_major_only():
    assert str(_windows("Windows 10", major=10)) == "Microsoft Windows 10 10"


def test_str_windows_major_and_build_without_minor():
    p = _windows("Windows 10", major=10, build="19045")
    assert str(p) == "Microsoft Windows 10 10 build 19045"


def test_str_windows_build_only():
    assert str(_windows("Windows 10", build="19045")) == "Microsoft Windows 10 build 19045"


def test_str_windows_release_without_nt_version():
    p = _windows("Windows 10", release="22H2")
    assert str(p) == "Microsoft Windows 10 (22H2)"


def test_str_windows_full_build_from_parser_unchanged():
    assert str(normalize_os("Microsoft Windows [Version 10.0.19045.3803]")) == (
        "Microsoft Windows 10 (22H2) 10.0.19045"
    )


@pytest.mark.parametrize(
    ("major", "minor", "build", "release"),
    list(itertools.product((None, 10), (None, 0), (None, "19045"), (None, "22H2"))),
)
def test_str_windows_never_prints_none(major, minor, build, release):
    p = _windows(
        product="Windows 10",
        major=major,
        minor=minor,
        build=build,
        release=release,
    )
    text = str(p)
    assert "None" not in text
    assert text.startswith("Microsoft Windows 10")
    for known in (major, build):
        if known is not None:
            assert str(known) in text
    if release == "22H2":
        assert "(22H2)" in text


@pytest.mark.parametrize(
    "text",
    ["Windows", "Windows 10", "Windows Server 2019", "Windows NT 10.0", "Windows NT 6.1", "Microsoft Windows"],
)
def test_str_windows_parser_results_never_print_none(text):
    assert "None" not in str(normalize_os(text))


# --- Generic formatting fallbacks and full() ---


def test_str_falls_back_to_pretty_name_then_family_then_unknown():
    assert str(OSData(pretty_name="Some OS")) == "Some OS"
    assert str(OSData(family=OSFamily.LINUX)) == "linux"
    assert str(OSData()) == "Unknown OS"


def test_str_confidence_without_precision():
    assert str(OSData(vendor="Acme", confidence=0.5)) == "Acme {0.50}"


def test_full_lists_every_field_aligned():
    p = OSData(
        family=OSFamily.LINUX,
        vendor="Canonical",
        like_distros=["debian"],
        precision=PrecisionLevel.MAJOR,
        confidence=0.7,
        evidence={"b": 1, "a": "x"},
    )
    lines = p.full(none_str="-").splitlines()
    assert len({line.index(" : ") for line in lines}) == 1  # values are aligned
    rows = {name.rstrip(): value for name, value in (line.split(" : ", 1) for line in lines)}
    assert next(iter(rows)) == "family"
    assert rows["family"] == "linux"
    assert rows["vendor"] == "Canonical"
    assert rows["product"] == "-"
    assert rows["like_distros"] == "debian"
    assert rows["precision"] == "major"
    assert rows["confidence"] == "0.70"
    assert rows["evidence"] == "{a='x', b=1}"
    assert "<None>" in OSData().full()
