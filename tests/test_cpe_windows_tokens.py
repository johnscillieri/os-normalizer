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
        # names not in the data file get a slug of the name
        ("Windows Server 2031 Standard", "windows_server_2031"),
        ("Windows 12 Pro", "windows_12"),
    ],
)
def test_windows_cpe_product_token(text, token):
    assert normalize_os(text).os_key.split(":")[4] == token


def test_every_new_channel_is_a_cpe_token():
    # Adding a client build row with a new channel must flow into CPE tokens without code changes.
    t = datastore.tables()
    for _start, _end, product, channel in t.windows_client_builds:
        if product in ("Windows 10", "Windows 11"):
            assert channel.lower() in t.windows_channels


@pytest.mark.parametrize("text", ["Windows 32-bit", "Windows Vista"])
def test_unrecognized_names_fall_back_to_windows(text):
    assert normalize_os(text).os_key.split(":")[4] == "windows"
