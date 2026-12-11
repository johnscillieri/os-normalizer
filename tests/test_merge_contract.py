"""Contract tests for merge_os and update_os (issue #80).

Compatible identity and version groups, precedence, merges that add nothing, ownership of the
result's containers, and evidence from earlier merges.
"""

import copy
from dataclasses import replace

import pytest

from os_normalizer import OSData, OSFamily, PrecisionLevel, merge_os, normalize_os, update_os

UBUNTU_RELEASE = {"os_release": 'NAME="Ubuntu"\nID=ubuntu\nVERSION_ID="22.04.4"\nVERSION_CODENAME=jammy'}


def _both_orders(a: OSData, b: OSData) -> list[OSData]:
    return [merge_os(a, b), merge_os(b, a)]


# ---------------------------------------------------------------- compatible identity and version


def test_windows_and_ubuntu_do_not_mix() -> None:
    # The reported hybrid: Windows 11 with distro=ubuntu, codename Jammy and CPE 10.0.22631.4.
    win = normalize_os("Windows NT 10.0 build 22631 x64")
    ubuntu = normalize_os("Ubuntu 22.04.4 LTS")
    for r in _both_orders(win, ubuntu):
        assert r.product == "Windows 11"
        assert r.distro is None
        assert r.codename is None
        assert r.like_distros == []
        assert (r.version_major, r.version_minor, r.version_patch, r.version_build) == (10, 0, None, "22631")
        assert r.os_key == win.os_key == "cpe:2.3:o:microsoft:windows_11_23h2:10.0.22631:*:*:*:*:*:x64:*"
        assert r.evidence["hit"] == win.evidence["hit"]
        assert r.precision == win.precision
        assert r.confidence == win.confidence
        # The other observation is recorded, not lost.
        assert r.evidence["conflicts"]["family"] == [OSFamily.WINDOWS, OSFamily.LINUX]
        assert r.evidence["conflicts"]["product"] == ["Windows 11", "Ubuntu"]
        assert r.evidence["conflicts"]["version_major"] == [10, 22]
        assert r.evidence["alt"]["vendor"] == "Canonical"


@pytest.mark.parametrize(
    ("x", "y"),
    [
        ("Ubuntu 22.04.4 LTS", "Debian GNU/Linux 12 (bookworm)"),  # two distributions
        ("FreeBSD 14.1-RELEASE", "OpenBSD 7.5"),  # two BSDs
        ("Cisco IOS Software, Version 15.2(4)M7", "Cisco IOS XE Software, Version 17.9.4a"),
        ("Microsoft Windows 10 Pro", "Microsoft Windows Server 2022 Standard"),
    ],
)
def test_incompatible_products_in_one_family_donate_nothing(x: str, y: str) -> None:
    a, b = normalize_os(x), normalize_os(y)
    assert a.family == b.family
    assert a.product != b.product
    for r in _both_orders(a, b):
        base = a if r.product == a.product else b
        assert r == replace(base, evidence=r.evidence, os_key=r.os_key)
        assert r.os_key == base.os_key
        assert r.evidence["conflicts"]["product"] == [base.product, (b if base is a else a).product]


def test_generic_linux_is_enriched_by_os_release() -> None:
    banner = normalize_os("Linux host 5.15.0-122-generic x86_64")
    release = normalize_os("", UBUNTU_RELEASE)
    for r in _both_orders(banner, release):
        assert (r.product, r.distro, r.vendor) == ("Ubuntu", "ubuntu", "Canonical")
        assert (r.version_major, r.version_minor, r.version_patch) == (22, 4, 4)
        assert r.kernel_version == "5.15.0-122-generic"
        assert r.arch == "x86_64"
        assert r.precision == PrecisionLevel.PATCH
        assert r.os_key == "cpe:2.3:o:canonical:ubuntu_linux:22.04:*:*:*:*:*:x64:*"


def test_bsd_derivative_is_compatible_with_its_base_os() -> None:
    base_os = normalize_os("FreeBSD 14.1")
    derivative = normalize_os("pfSense 2.7.2")
    r = merge_os(derivative, base_os)
    assert (r.product, r.distro) == ("pfSense", "pfsense")
    assert r.evidence["conflicts"]["product"] == ["pfSense", "FreeBSD"]


def test_same_os_different_version_fills_identity_but_not_version_fields() -> None:
    # Same product, so host fields fill; the versions disagree, so codename and kernel don't.
    a = OSData(family=OSFamily.LINUX, product="Ubuntu", distro="ubuntu", version_major=22, version_minor=4)
    b = OSData(
        family=OSFamily.LINUX,
        product="Ubuntu",
        vendor="Canonical",
        arch="x86_64",
        version_major=20,
        version_minor=4,
        codename="Focal",
        kernel_version="5.4.0-42-generic",
    )
    r = merge_os(a, b)
    assert (r.vendor, r.arch) == ("Canonical", "x86_64")
    assert (r.version_major, r.codename, r.kernel_version) == (22, None, None)
    assert r.evidence["conflicts"]["version_major"] == [22, 20]


def test_missing_version_parts_agree_with_anything() -> None:
    a = OSData(family=OSFamily.MACOS, product="macOS", version_major=14, precision=PrecisionLevel.MAJOR)
    b = OSData(family=OSFamily.MACOS, product="macOS", version_major=14, version_minor=7, codename="Sonoma")
    r = merge_os(a, b)
    assert (r.version_major, r.version_minor, r.codename) == (14, 7, "Sonoma")
    assert r.precision == PrecisionLevel.MINOR


def test_build_strings_agree_when_one_contains_the_other() -> None:
    # The same build written in full by one source and in part by another ("7.2.7+build.1600" and "+build.1600").
    fortios = OSData(family=OSFamily.NETWORK, vendor="Fortinet", product="FortiOS")
    banner = replace(fortios, version_major=7, version_minor=2, version_patch=7, version_build="7.2.7+build.1600")
    image = replace(fortios, version_build="+build.1600", build_id="FGT_100F-v7.2.7.M-build1600-FORTINET.out")
    r = merge_os(banner, image)
    assert r.build_id == "FGT_100F-v7.2.7.M-build1600-FORTINET.out"


def test_longer_kernel_needs_the_same_version() -> None:
    a = OSData(family=OSFamily.LINUX, product="Ubuntu", version_major=22, kernel_version="5.15")
    same = OSData(family=OSFamily.LINUX, product="Ubuntu", version_major=22, kernel_version="5.15.0-122-generic")
    other = OSData(family=OSFamily.LINUX, product="Ubuntu", version_major=20, kernel_version="5.4.0-42-generic")
    assert merge_os(a, same).kernel_version == "5.15.0-122-generic"
    r = merge_os(a, other)
    assert r.kernel_version == "5.15"
    assert r.evidence["conflicts"]["kernel_version"] == ["5.15", "5.4.0-42-generic"]


# ---------------------------------------------------------------- precedence


def _fact(product: str, precision: PrecisionLevel, confidence: float) -> OSData:
    return OSData(
        family=OSFamily.LINUX, product=product, distro=product.lower(), precision=precision, confidence=confidence
    )


@pytest.mark.parametrize(
    ("a", "b", "winner"),
    [
        (_fact("Ubuntu", PrecisionLevel.MAJOR, 0.1), _fact("Debian", PrecisionLevel.MINOR, 0.05), "Debian"),
        (_fact("Ubuntu", PrecisionLevel.PATCH, 0.1), _fact("Debian", PrecisionLevel.MINOR, 0.9), "Ubuntu"),
        (_fact("Ubuntu", PrecisionLevel.MINOR, 0.7), _fact("Debian", PrecisionLevel.MINOR, 0.8), "Debian"),
        (_fact("Ubuntu", PrecisionLevel.MINOR, 0.8), _fact("Debian", PrecisionLevel.MINOR, 0.7), "Ubuntu"),
        (_fact("Ubuntu", PrecisionLevel.MINOR, 0.75), _fact("Debian", PrecisionLevel.MINOR, 0.75), "Ubuntu"),
        (_fact("Debian", PrecisionLevel.MINOR, 0.75), _fact("Ubuntu", PrecisionLevel.MINOR, 0.75), "Debian"),
    ],
)
def test_precedence_precision_then_confidence_then_first(a: OSData, b: OSData, winner: str) -> None:
    r = merge_os(a, b)
    assert r.product == winner
    assert r.distro == winner.lower()


# ---------------------------------------------------------------- merges that add nothing


def test_update_unknown_with_nothing_keeps_it_unknown() -> None:
    unknown = normalize_os("aaaa")
    for r in (update_os(unknown), merge_os(unknown, OSData()), merge_os(OSData(), unknown)):
        assert r == unknown
        assert r.confidence == 0.0
        assert r.precision == PrecisionLevel.UNKNOWN
        assert (r.family, r.product, r.version_major, r.os_key) == (None, None, None, None)


@pytest.mark.parametrize(
    "text",
    [
        "Linux host 5.15.0-122-generic x86_64",
        "Windows NT 10.0 build 22631 x64",
        "FortiOS 7.2.4",
        "Darwin 23.0.0",
        "Cisco IOS XE Software, Version 17.9.4a",
    ],
)
def test_merging_nothing_or_the_same_result_changes_nothing(text: str) -> None:
    p = normalize_os(text)
    assert update_os(p) == p
    assert update_os(p, text) == p
    assert merge_os(p, OSData()) == p
    assert merge_os(OSData(), p) == p
    assert merge_os(p, normalize_os("aaaa")) == p


def test_incompatible_input_cannot_raise_confidence() -> None:
    # Ubuntu wins on precision and must keep its own confidence, not take the other OS's higher one.
    ubuntu = OSData(
        family=OSFamily.LINUX, product="Ubuntu", precision=PrecisionLevel.MAJOR, version_major=22, confidence=0.7
    )
    windows = OSData(family=OSFamily.WINDOWS, product="Windows 11", precision=PrecisionLevel.PRODUCT, confidence=0.95)
    r = merge_os(windows, ubuntu)
    assert r.product == "Ubuntu"
    assert r.confidence == 0.7


# ---------------------------------------------------------------- ownership and inplace


def test_result_shares_no_containers_with_inputs() -> None:
    a = normalize_os("", UBUNTU_RELEASE)
    a.like_distros = ["debian"]
    a.evidence["conflicts"] = {"codename": ["Jammy", "Focal"]}
    b = normalize_os("Linux host 5.15.0-122-generic x86_64")
    a_before, b_before = copy.deepcopy(a), copy.deepcopy(b)
    r = merge_os(a, b)
    assert (a, b) == (a_before, b_before)

    r.like_distros.append("mutated")
    r.evidence["conflicts"]["codename"].append("mutated")
    r.evidence["conflicts"]["new"] = [1, 2]
    for value in r.evidence.values():
        if isinstance(value, dict):
            value["mutated"] = True
    assert (a, b) == (a_before, b_before)


def test_update_os_returns_new_object_unless_inplace() -> None:
    existing = normalize_os("Linux host 5.15.0-122-generic x86_64")
    before = copy.deepcopy(existing)

    new = update_os(existing, data=UBUNTU_RELEASE)
    assert new is not existing
    assert existing == before
    assert new.product == "Ubuntu"

    same = update_os(existing, data=UBUNTU_RELEASE, inplace=True)
    assert same is existing
    assert existing == new
    # The updated object owns its containers: changing it leaves the other result alone.
    existing.evidence["conflicts"]["product"].append("mutated")
    existing.like_distros.append("mutated")
    assert new.evidence["conflicts"]["product"] == ["Ubuntu", "Linux"]
    assert "mutated" not in new.like_distros


# ---------------------------------------------------------------- evidence across repeated merges


def test_earlier_conflicts_are_kept_and_replaced_by_newer_ones() -> None:
    a = OSData(
        family=OSFamily.LINUX,
        product="Ubuntu",
        codename="Jammy",
        version_major=22,
        evidence={
            "conflicts": {"codename": ["Jammy", "Focal"], "arch": ["x86_64", "arm64"]},
            "alt": {"codename": "Focal"},
        },
    )
    b = OSData(
        family=OSFamily.LINUX,
        product="Ubuntu",
        codename="Noble",
        version_major=22,
        evidence={"conflicts": {"edition": ["Server", "Desktop"]}},
    )
    r = merge_os(a, b)
    conflicts = r.evidence["conflicts"]
    assert conflicts["codename"] == ["Jammy", "Noble"]  # this merge's conflict replaces the earlier one
    assert conflicts["arch"] == ["x86_64", "arm64"]  # kept from the base
    assert conflicts["edition"] == ["Server", "Desktop"]  # kept from the other input
    assert r.evidence["alt"]["codename"] == "Noble"


def test_base_wins_diagnostic_evidence_clashes() -> None:
    a = OSData(
        family=OSFamily.LINUX,
        product="Ubuntu",
        version_major=22,
        precision=PrecisionLevel.MAJOR,
        evidence={"hit": "a", "only_a": 1},
    )
    b = OSData(family=OSFamily.LINUX, product="Ubuntu", evidence={"hit": "b", "only_b": 2})
    for r in _both_orders(a, b):
        assert r.evidence["hit"] == "a"
        assert (r.evidence["only_a"], r.evidence["only_b"]) == (1, 2)


def test_incompatible_input_adds_no_diagnostics() -> None:
    win = normalize_os("Windows NT 10.0 build 22631 x64")
    ubuntu = replace(normalize_os("Ubuntu 22.04.4 LTS"), evidence={"only_ubuntu": 1, "conflicts": {"arch": ["a", "b"]}})
    r = merge_os(win, ubuntu)
    assert "only_ubuntu" not in r.evidence
    assert "arch" not in r.evidence["conflicts"]


def test_repeated_merges_are_stable() -> None:
    banner = normalize_os("Linux host 5.15.0-122-generic x86_64")
    release = normalize_os("", UBUNTU_RELEASE)
    once = merge_os(banner, release)
    assert merge_os(once, release) == once
    assert merge_os(once, banner) == once
    assert merge_os(merge_os(once, normalize_os("Windows 10")), release).product == "Ubuntu"
