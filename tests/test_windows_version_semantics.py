"""Windows version fields hold the NT version, not the marketing version (issues #104, #190).

The README's "Windows version fields" section documents this; these tests pin it so the
meaning of ``version_*``, ``kernel_version`` and ``release`` for Windows can't change silently.
"""

import pytest

from os_normalizer import normalize_os


@pytest.mark.parametrize(
    ("text", "product", "major", "minor", "build", "patch", "kernel_version", "release"),
    [
        # Marketing version 11, NT version 10.0; kernel_version is the NT version, release the feature update.
        ("Windows NT 10.0 build 22631 Enterprise x64", "Windows 11", 10, 0, "22631", None, "10.0.22631", "23H2"),
        ("Windows NT 10.0 build 26100", "Windows 11", 10, 0, "26100", None, "10.0.26100", "24H2"),
        ("Windows 10 22H2 build 19045", "Windows 10", 10, 0, "19045", None, "10.0.19045", "22H2"),
        ("Windows Server 2019 build 17763", "Windows Server 2019", 10, 0, "17763", None, "10.0.17763", "1809"),
        # The fourth component of a `ver` string is the update build revision, in version_patch.
        ("Microsoft Windows [Version 10.0.26100.2605]", "Windows 11", 10, 0, "26100", 2605, "10.0.26100.2605", "24H2"),
        # A product name alone gets the product's NT version.
        ("Windows 11 Pro", "Windows 11", 10, 0, None, None, "10.0", None),
        ("Windows Server 2022 Datacenter", "Windows Server 2022", 10, 0, None, None, "10.0", None),
        # Before NT 10.0 there are no feature updates.
        ("Windows NT 6.1 build 7601", "Windows 7", 6, 1, "7601", None, "6.1.7601", None),
        (
            "Software: Windows Version 6.3 (Build 9600 Multiprocessor Free)",
            "Windows 8.1",
            6,
            3,
            "9600",
            None,
            "6.3.9600",
            None,
        ),
    ],
)
def test_windows_version_fields_are_nt_numbering(text, product, major, minor, build, patch, kernel_version, release):
    r = normalize_os(text)
    assert r.product == product
    assert r.kernel_name == "nt"
    assert (r.version_major, r.version_minor) == (major, minor)
    assert r.version_build == build
    assert r.version_patch == patch
    assert r.kernel_version == kernel_version
    assert r.release == release


def test_windows_11_version_major_is_10_not_11():
    """The README example that prompted #104."""
    r = normalize_os("Windows NT 10.0 build 22631 Enterprise x64")
    assert r.product == "Windows 11"
    assert r.version_major == 10
    assert r.version_major != 11


def test_os_key_version_is_the_nt_version():
    """NVD writes the NT version and build in Windows CPEs, so os_key does too."""
    r = normalize_os("Windows NT 10.0 build 22631 Enterprise x64")
    assert r.os_key == "cpe:2.3:o:microsoft:windows_11_23h2:10.0.22631:*:*:*:*:*:x64:*"
