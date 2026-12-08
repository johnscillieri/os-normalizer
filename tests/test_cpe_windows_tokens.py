"""Windows CPE product tokens come from the data file (issue #9)."""

import pytest

from os_normalizer import datastore, normalize_os


@pytest.mark.parametrize(
    ("text", "token"),
    [
        ("Windows Server 2025 Datacenter 10.0.26100", "windows_server_2025"),
        ("Windows Server 2003 SP2", "windows_server_2003"),
        ("Windows NT 10.0 build 26200", "windows_11_25h2"),
        ("Windows 10 Pro 10.0.19045", "windows_10_22h2"),
        # a service-pack suffix on the product name doesn't hide the product (#19)
        ("Win7 SP1 x86", "windows_7"),
        ("Windows 7 SP1 Professional x86", "windows_7"),
        ("Windows NT 6.1 Build 7601 SP1 x86", "windows_7"),
        # legacy 9x products have explicit tokens (#20)
        ("Windows ME Build 3000 Home x86", "windows_me"),
        ("Windows 98 Build 1998 Pro x86", "windows_98"),
    ],
)
def test_windows_cpe_product_token(text, token):
    assert normalize_os(text).os_key.split(":")[4] == token


# Names not in the data file get a slug of the name. Run against the minimal data in conftest.py
# so these names stay unknown when the packaged data grows (issue #90).
@pytest.mark.usefixtures("minimal_release_data")
@pytest.mark.parametrize(
    ("text", "token"),
    [("Windows Server 2031 Standard", "windows_server_2031"), ("Windows 12 Pro", "windows_12")],
)
def test_unknown_windows_name_cpe_token_is_a_slug(text, token):
    assert token not in datastore.tables().windows_cpe_products.values()
    assert normalize_os(text).os_key.split(":")[4] == token


@pytest.mark.parametrize("text", ["Windows 32-bit", "Windows Vista"])
def test_unrecognized_names_fall_back_to_windows(text):
    assert normalize_os(text).os_key.split(":")[4] == "windows"


@pytest.mark.parametrize(
    ("text", "version"),
    [("Windows ME Build 3000 Home x86", "4.90.3000"), ("Windows 98 Build 1998 Pro x86", "4.10.1998")],
)
def test_legacy_9x_cpe_uses_full_version(text, version):
    # The full version goes in the CPE, not just the build number (#20).
    assert normalize_os(text).os_key.split(":")[5] == version
