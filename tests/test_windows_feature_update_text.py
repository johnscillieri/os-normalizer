"""A Windows feature update or LTSC release named in the text, without a build (issue #155)."""

import pytest

from os_normalizer import normalize_os


@pytest.mark.parametrize(
    ("text", "product", "kernel_version", "cpe_product"),
    [
        ("Windows 11 24H2", "Windows 11", "24H2", "windows_11_24h2"),
        ("Windows 11 version 24H2", "Windows 11", "24H2", "windows_11_24h2"),
        ("Windows 11 Pro 23h2 x64", "Windows 11", "23H2", "windows_11_23h2"),
        ("Windows 10 1809", "Windows 10", "1809", "windows_10_1809"),
        ("Windows 10 Version 2004", "Windows 10", "2004", "windows_10_2004"),
        ("Windows NT 10.0 Windows 11 23H2", "Windows 11", "23H2", "windows_11_23h2"),
        # Server releases have their own channels; NVD has no per-channel server product.
        ("Windows Server 2022 21H2", "Windows Server 2022", "21H2", "windows_server_2022"),
    ],
)
def test_feature_update_in_text(text, product, kernel_version, cpe_product):
    r = normalize_os(text)
    assert (r.product, r.kernel_version) == (product, kernel_version)
    assert r.os_key == f"cpe:2.3:o:microsoft:{cpe_product}:10.0:*:*:*:*:*:{'x64' if 'x64' in text else '*'}:*"


@pytest.mark.parametrize(
    "text",
    [
        "Windows 11 99H2",  # not a known channel
        "Windows 11 1809",  # a Windows 10 channel, not a Windows 11 one
        "Windows Server 2016",  # the year in the name is not a feature update
        "Windows 10 2019",
    ],
)
def test_unknown_or_foreign_feature_update_is_ignored(text):
    r = normalize_os(text)
    assert r.kernel_version is None
    assert r.os_key is not None
    assert r.os_key.split(":")[4] in {"windows_10", "windows_11", "windows_server_2016"}


def test_build_channel_beats_feature_update_in_text():
    r = normalize_os("Windows 11 24H2 build 22631")
    assert r.kernel_version == "23H2"
    assert r.os_key == "cpe:2.3:o:microsoft:windows_11_23h2:10.0.22631:*:*:*:*:*:*:*"


def test_feature_update_text_does_not_touch_pre_nt10_products():
    r = normalize_os("Windows 7 1809")
    assert r.kernel_version == "6.1"


@pytest.mark.parametrize(
    ("text", "product", "edition", "channel", "kernel_version", "cpe_product"),
    [
        ("Windows 10 Enterprise LTSC 2021", "Windows 10", "Enterprise", "LTSC 2021", "21H2", "windows_10_21h2"),
        ("Windows 10 Enterprise 2019 LTSC", "Windows 10", "Enterprise", "LTSC 2019", "1809", "windows_10_1809"),
        ("Windows 10 Enterprise LTSB 2016", "Windows 10", "Enterprise", "LTSB 2016", "1607", "windows_10_1607"),
        ("Windows 10 Enterprise 2015 LTSB", "Windows 10", "Enterprise", "LTSB 2015", "1507", "windows_10_1507"),
        ("Windows 11 IoT Enterprise LTSC 2024", "Windows 11", "Enterprise", "LTSC 2024", "24H2", "windows_11_24h2"),
        # No year, or a release that doesn't exist: the channel is kept, no feature update is guessed.
        ("Windows 10 Enterprise LTSC", "Windows 10", "Enterprise", "LTSC", None, "windows_10"),
        ("Windows 11 LTSC 2021", "Windows 11", None, "LTSC 2021", None, "windows_11"),
    ],
)
def test_ltsc_release(text, product, edition, channel, kernel_version, cpe_product):
    r = normalize_os(text)
    assert (r.product, r.edition, r.channel, r.kernel_version) == (product, edition, channel, kernel_version)
    assert r.os_key == f"cpe:2.3:o:microsoft:{cpe_product}:10.0:*:*:*:*:*:*:*"


def test_ltsc_with_build_keeps_build_channel():
    r = normalize_os("Windows NT 10.0 Build 25395 Windows 11 IoT Enterprise LTSC x86_64")
    assert (r.channel, r.kernel_version) == ("LTSC", "23H2")
