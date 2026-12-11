"""Tests for merging and updating OSData objects."""

import copy

import pytest

from os_normalizer import OSData, OSFamily, PrecisionLevel, merge_os, normalize_os, update_os
from os_normalizer import _datastore as datastore
from os_normalizer._helpers import INFERRED_CONFIDENCE_CAP


def test_merge_linux_uname_then_os_release() -> None:
    uname = "Linux host 5.15.0-122-generic x86_64"
    osrel = {
        "os_release": 'NAME="Ubuntu"\nID=ubuntu\nVERSION_ID="22.04.4"\nVERSION_CODENAME=jammy\nPRETTY_NAME="Ubuntu 22.04.4 LTS"'
    }
    p_uname = normalize_os(uname)
    p_osrel = normalize_os(uname, osrel)

    merged = merge_os(p_uname, p_osrel)

    # Key expectations after merge
    assert merged.family == "linux"
    assert merged.vendor == "Canonical"
    assert merged.product == "Ubuntu"
    assert (merged.version_major, merged.version_minor, merged.version_patch) == (22, 4, 4)
    assert merged.channel == "LTS"
    assert merged.kernel_name == "linux"
    assert merged.kernel_version == "5.15.0-122-generic"
    assert merged.arch == "x86_64"
    assert merged.distro == "ubuntu"
    assert merged.codename == "Jammy"
    assert merged.pretty_name == "Ubuntu 22.04.4 LTS"
    assert merged.os_key == "cpe:2.3:o:canonical:ubuntu_linux:22.04:*:*:*:*:*:x64:*"


def test_update_os_inplace_linux() -> None:
    uname = "Linux node 6.5.7-arch1-1 x86_64"
    p = normalize_os(uname)
    assert p.product == "Linux"
    # Apply an os-release update for Fedora
    p2 = update_os(
        p,
        text=uname,
        data={"os_release": {"NAME": "Fedora Linux", "ID": "fedora", "VERSION_ID": "39"}},
        inplace=True,
    )
    assert p2 is p
    assert p.vendor == "Fedora Project"
    assert p.product == "Fedora Linux"
    assert p.version_major == 39
    assert p.distro == "fedora"
    assert p.os_key == "cpe:2.3:o:fedoraproject:fedora:39:*:*:*:*:*:x64:*"


def test_merge_windows_build_then_title() -> None:
    p1 = normalize_os("Windows NT 10.0 build 22631 Enterprise x64")
    p2 = normalize_os("Microsoft Windows 11 23h2 10.0.22631.2715 on x64")
    merged = merge_os(p1, p2)
    assert merged.product == "Windows 11"
    assert merged.channel is None
    assert merged.release == "23H2"
    assert merged.kernel_version == "10.0.22631.2715"
    assert merged.os_key == "cpe:2.3:o:microsoft:windows_11_23h2:10.0.22631.2715:*:*:*:*:*:x64:*"


def test_merge_macos_darwin_then_alias() -> None:
    # Darwin provides kernel + arch; alias text provides codename
    p1 = normalize_os("Darwin 24.0.0 arm64")
    p2 = normalize_os("macOS Sequoia")
    merged = merge_os(p1, p2)
    assert merged.vendor == "Apple"
    assert merged.product == "macOS"
    assert merged.version_major == 15
    assert merged.codename == "Sequoia"
    assert merged.kernel_name == "darwin"
    assert merged.kernel_version == "24.0.0"
    assert merged.arch == "arm64"
    assert merged.os_key == "cpe:2.3:o:apple:macos:15.0:*:*:*:*:*:arm64:*"


def test_merge_cisco_show_then_image() -> None:
    # Show output with version and model, separate image file reference
    show = "Cisco IOS XE Software, Version 17.9.1a (Amsterdam) C9300-24T, universalk9"
    image = "Cisco IOS XE image: c9300-universalk9.17.9.1a.SPA.bin"
    p1 = normalize_os(show)
    p2 = normalize_os(image)
    merged = merge_os(p1, p2)
    assert merged.vendor == "Cisco"
    assert merged.product == "IOS XE"
    assert merged.version_major == 17
    assert merged.version_minor == 9
    assert merged.version_build == "17.9.1a"
    assert merged.edition == "universalk9"
    assert merged.codename == "Amsterdam"
    assert "C9300" in (merged.hw_model or "").upper()
    assert merged.build_id == "c9300-universalk9.17.9.1a.SPA.bin"
    assert merged.os_key == "cpe:2.3:o:cisco:ios_xe:17.9.1a:*:universalk9:*:*:*:*:*"


def test_merge_juniper_version_then_pkg() -> None:
    vtext = "Junos: 20.4R3-S3"
    pkg = "Junos install pkg jinstall-ex-4300-20.4R3-S3.tgz EX4300-48T"
    p1 = normalize_os(vtext)
    p2 = normalize_os(pkg)
    merged = merge_os(p1, p2)
    assert merged.vendor == "Juniper"
    assert merged.product == "Junos"
    assert merged.version_major == 20
    assert merged.version_minor == 4
    assert merged.version_build.lower() == "20.4r3-s3"
    assert merged.hw_model == "EX4300-48T"
    assert merged.build_id == "jinstall-ex-4300-20.4R3-S3.tgz"
    assert merged.os_key == "cpe:2.3:o:juniper:junos:20.4:r3-s3:*:*:*:*:*:*"


def test_merge_fortinet_two_sources() -> None:
    show = "FortiGate-100F v7.2.7 build1600 (GA)"
    img = "FortiGate image FGT_100F-v7.2.7.M-build1600-FORTINET.out"
    p1 = normalize_os(show)
    p2 = normalize_os(img)
    merged = merge_os(p1, p2)
    assert merged.vendor == "Fortinet"
    assert merged.product == "FortiOS"
    assert (merged.version_major, merged.version_minor, merged.version_patch) == (7, 2, 7)
    assert merged.channel == "GA"
    assert merged.hw_model == "FG-100F"
    assert merged.build_id == "FGT_100F-v7.2.7.M-build1600-FORTINET.out"
    assert merged.os_key == "cpe:2.3:o:fortinet:fortios:7.2.7:*:*:*:*:*:*:*"


def test_merge_netgear_firmware_model() -> None:
    fw = "NETGEAR Firmware V1.0.9.88_10.2.88"
    mdl = "Netgear R7000"
    p1 = normalize_os(fw)
    p2 = normalize_os(mdl)
    merged = merge_os(p1, p2)
    assert merged.vendor == "Netgear"
    assert merged.product == "Firmware"
    assert merged.hw_model == "R7000"
    assert merged.version_build == "1.0.9.88_10.2.88"
    assert merged.os_key == "cpe:2.3:o:netgear:r7000_firmware:1.0.9.88_10.2.88:*:*:*:*:*:*:*"


def test_merge_debian_from_uname_and_os_release() -> None:
    uname = "Linux debian 6.1.0-18-amd64 x86_64"
    osrel = {
        "os_release": 'NAME="Debian GNU/Linux"\nID=debian\nVERSION_ID="12"\nPRETTY_NAME="Debian GNU/Linux 12 (bookworm)"'
    }
    p1 = normalize_os(uname)
    p2 = normalize_os(uname, osrel)
    merged = merge_os(p1, p2)
    assert merged.vendor == "Debian"
    assert merged.product == "Debian GNU/Linux"
    assert merged.version_major == 12
    assert merged.distro == "debian"
    assert merged.kernel_version.startswith("6.1.0")
    assert merged.os_key == "cpe:2.3:o:debian:debian_linux:12:*:*:*:*:*:x64:*"


def test_merge_freebsd_arch_and_channel() -> None:
    v = "FreeBSD 13.2-RELEASE"
    arch = "FreeBSD 13.2 amd64"
    p1 = normalize_os(v)
    p2 = normalize_os(arch)
    merged = merge_os(p1, p2)
    assert merged.vendor == "FreeBSD"
    assert merged.product == "FreeBSD"
    assert merged.version_major == 13
    assert merged.version_minor == 2
    assert merged.channel == "RELEASE"
    assert merged.arch == "x86_64"


def test_merge_os_rejects_removed_policy_argument() -> None:
    a = normalize_os("Linux host 5.15.0 x86_64")
    b = normalize_os("Ubuntu 22.04.4 LTS")
    with pytest.raises(TypeError):
        merge_os(a, b, policy="auto")  # ty: ignore[unknown-argument] - checking the removed parameter
    with pytest.raises(TypeError):
        merge_os(a, b, "auto")  # ty: ignore[too-many-positional-arguments] - checking the removed parameter


def test_update_os_rejects_policy_and_positional_inplace() -> None:
    existing = normalize_os("Linux host 5.15.0 x86_64")
    product_before = existing.product
    with pytest.raises(TypeError):
        update_os(existing, "Ubuntu 22.04.4 LTS", None, policy="auto")  # ty: ignore[unknown-argument] - removed parameter
    # The old 4th positional slot (policy) must not become `inplace`.
    with pytest.raises(TypeError):
        update_os(existing, "Ubuntu 22.04.4 LTS", None, "auto")  # ty: ignore[too-many-positional-arguments] - inplace is keyword-only
    with pytest.raises(TypeError):
        update_os(existing, "Ubuntu 22.04.4 LTS", None, "auto", True)  # noqa: FBT003  # ty: ignore[too-many-positional-arguments] - the old positional call must fail
    assert existing.product == product_before


# Issue #73: inference evidence and its confidence cap survive merge_os/update_os. The build is
# derived from the packaged data's newest row so it stays beyond the data however current it is.
_INFERRED_BUILD = datastore.tables().windows_client_builds[-1][1] + 1000


def _inferred_windows() -> OSData:
    p = normalize_os(f"Windows NT 10.0 build {_INFERRED_BUILD} x64")
    assert "product" in p.evidence["inferred"]
    assert p.confidence == INFERRED_CONFIDENCE_CAP
    return p


@pytest.mark.parametrize("reverse", [False, True])
def test_merge_with_empty_keeps_inference_cap(reverse) -> None:
    p = _inferred_windows()
    before = copy.deepcopy(p)
    merged = merge_os(OSData(), p) if reverse else merge_os(p, OSData())
    assert merged.confidence == INFERRED_CONFIDENCE_CAP
    assert merged.evidence["inferred"] == p.evidence["inferred"]
    assert merged.product == "Windows 11"
    assert p == before  # the inputs are not mutated


@pytest.mark.parametrize("inplace", [False, True])
def test_update_without_new_information_keeps_inference_cap(inplace) -> None:
    p = _inferred_windows()
    before = copy.deepcopy(p)
    updated = update_os(p, inplace=inplace)
    assert updated.confidence == INFERRED_CONFIDENCE_CAP
    assert updated.evidence["inferred"] == before.evidence["inferred"]
    if inplace:
        assert updated is p
    else:
        assert updated is not p
        assert p == before


@pytest.mark.parametrize("reverse", [False, True])
def test_merge_with_explicit_matching_value_confirms_inference(reverse) -> None:
    # A known product name that agrees with the inferred one resolves the inference.
    p = _inferred_windows()
    named = normalize_os("Microsoft Windows 11 Pro")
    assert named.product == "Windows 11"
    assert "inferred" not in named.evidence
    merged = merge_os(named, p) if reverse else merge_os(p, named)
    assert "inferred" not in merged.evidence
    assert merged.precision == "build"
    assert merged.confidence == 0.85


@pytest.mark.parametrize("reverse", [False, True])
def test_merge_with_conflicting_value_keeps_inference(reverse) -> None:
    # The inferred result wins on precision; a disagreeing name doesn't confirm it.
    p = _inferred_windows()
    other = normalize_os("Microsoft Windows 10 Pro")
    merged = merge_os(other, p) if reverse else merge_os(p, other)
    assert merged.product == "Windows 11"
    assert "product" in merged.evidence["inferred"]
    assert merged.confidence == INFERRED_CONFIDENCE_CAP
    assert merged.evidence["conflicts"]["product"] == ["Windows 11", "Windows 10"]


def test_merge_keeps_inferences_from_both_inputs() -> None:
    a = OSData(
        family=OSFamily.LINUX,
        product="Foo",
        precision=PrecisionLevel.PRODUCT,
        confidence=0.6,
        evidence={"inferred": {"product": "a"}},
    )
    b = OSData(
        family=OSFamily.LINUX,
        distro="foo",
        precision=PrecisionLevel.FAMILY,
        confidence=0.6,
        evidence={"inferred": {"distro": "b"}},
    )
    merged = merge_os(a, b)
    assert merged.evidence["inferred"] == {"product": "a", "distro": "b"}


def test_merge_drops_inference_for_a_value_that_lost() -> None:
    # The kept product came from the non-inferring input, so the other input's inference doesn't apply.
    known = OSData(
        family=OSFamily.WINDOWS,
        product="Windows 10",
        version_major=10,
        version_build="19045",
        precision=PrecisionLevel.BUILD,
        confidence=0.85,
    )
    guess = OSData(
        family=OSFamily.WINDOWS,
        product="Windows 11",
        precision=PrecisionLevel.PRODUCT,
        confidence=0.6,
        evidence={"inferred": {"product": "guess"}},
    )
    merged = merge_os(guess, known)
    assert merged.product == "Windows 10"
    assert "inferred" not in merged.evidence
    assert merged.confidence == 0.85


def test_merge_known_results_keep_confidence() -> None:
    p1 = normalize_os("Windows NT 10.0 build 22631 Enterprise x64")
    assert "inferred" not in p1.evidence
    merged = merge_os(p1, OSData())
    assert merged.confidence == p1.confidence == 0.85
    assert "inferred" not in merged.evidence


# Issue #167: merge paths the suite didn't reach.


def _inferred_macos() -> OSData:
    darwin = max(datastore.tables().macos_darwin) + 5  # beyond the data, however current it is
    p = normalize_os(f"Darwin {darwin}.0.0 arm64")
    assert "version" in p.evidence["inferred"]
    assert (p.version_major, p.version_minor, p.version_patch) == (darwin + 1, None, None)
    return p


@pytest.mark.parametrize("reverse", [False, True])
def test_merge_keeps_inferred_version(reverse) -> None:
    p = _inferred_macos()
    merged = merge_os(OSData(), p) if reverse else merge_os(p, OSData())
    assert merged.evidence["inferred"] == p.evidence["inferred"]
    assert merged.version_major == p.version_major
    assert merged.confidence == INFERRED_CONFIDENCE_CAP


@pytest.mark.parametrize("reverse", [False, True])
def test_merge_with_matching_known_version_confirms_inferred_version(reverse) -> None:
    p = _inferred_macos()
    known = OSData(
        family=OSFamily.MACOS,
        vendor="Apple",
        product="macOS",
        version_major=p.version_major,
        precision=PrecisionLevel.MAJOR,
        confidence=0.7,
    )
    merged = merge_os(known, p) if reverse else merge_os(p, known)
    assert merged.version_major == p.version_major
    assert "inferred" not in merged.evidence


def test_merge_with_more_precise_version_drops_inferred_version() -> None:
    # The merged version (N.0) is the explicit one, not the inferred N, so it isn't inferred.
    p = _inferred_macos()
    explicit = normalize_os(f"macOS {p.version_major}.0")
    merged = merge_os(p, explicit)
    assert (merged.version_major, merged.version_minor) == (p.version_major, 0)
    assert "inferred" not in merged.evidence
    assert merged.confidence == explicit.confidence


@pytest.mark.parametrize("reverse", [False, True])
def test_merge_unions_like_distros_in_order(reverse) -> None:
    a = OSData(family=OSFamily.LINUX, precision=PrecisionLevel.MAJOR, confidence=0.7, like_distros=["ubuntu", "debian"])
    b = OSData(family=OSFamily.LINUX, precision=PrecisionLevel.FAMILY, confidence=0.6, like_distros=["debian", "rhel"])
    merged = merge_os(b, a) if reverse else merge_os(a, b)
    # The base (higher precision) input's order comes first; duplicates are dropped.
    assert merged.like_distros == ["ubuntu", "debian", "rhel"]
    assert a.like_distros == ["ubuntu", "debian"]  # the inputs are not mutated
    assert b.like_distros == ["debian", "rhel"]


def test_merge_keeps_like_distros_when_other_has_none() -> None:
    a = OSData(family=OSFamily.LINUX, precision=PrecisionLevel.MAJOR, confidence=0.7, like_distros=["debian"])
    merged = merge_os(a, OSData(family=OSFamily.LINUX))
    assert merged.like_distros == ["debian"]


def _raise(_p: OSData) -> str:
    msg = "boom"
    raise RuntimeError(msg)


def test_normalize_os_survives_cpe_failure(monkeypatch) -> None:
    monkeypatch.setattr("os_normalizer._os_normalizer.build_cpe23", _raise)
    p = normalize_os("Windows NT 10.0 build 22631 Enterprise x64")
    assert p.os_key is None
    assert p.product == "Windows 11"


def test_merge_os_survives_cpe_failure(monkeypatch) -> None:
    a = normalize_os("Linux host 5.15.0-122-generic x86_64")
    b = normalize_os("Ubuntu 22.04")
    assert a.os_key is not None
    monkeypatch.setattr("os_normalizer._os_normalizer.build_cpe23", _raise)
    merged = merge_os(a, b)
    assert merged.os_key is None
    assert merged.product == "Ubuntu"


def test_update_os_survives_cpe_failure(monkeypatch) -> None:
    existing = normalize_os("Linux host 5.15.0-122-generic x86_64")
    monkeypatch.setattr("os_normalizer._os_normalizer.build_cpe23", _raise)
    updated = update_os(existing, text="Ubuntu 22.04")
    assert updated.os_key is None
    assert updated.product == "Ubuntu"
