"""Windows CPE product tokens come from the data file (issue #9)."""

import pytest

from os_normalizer import _datastore as datastore
from os_normalizer import normalize_os


@pytest.mark.parametrize(
    ("text", "token"),
    [
        ("Windows Server 2025 Datacenter 10.0.26100", "windows_server_2025"),
        ("Windows Server 2003 SP2", "windows_server_2003"),
        ("Windows NT 10.0 build 26200", "windows_11_25h2"),
        ("Windows 10 Pro 10.0.19045", "windows_10_22h2"),
        # Service-pack suffixes (#19) and legacy 9x tokens and versions (#20) are checked with full
        # CPEs in test_windows.py's WINDOWS_OSDATA_CASES.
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
