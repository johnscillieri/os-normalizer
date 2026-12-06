"""Mobile browser user agents (issue #7)."""

import pytest

from os_normalizer import normalize_os


@pytest.mark.parametrize(
    ("ua", "version"),
    [
        ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_4_1 like Mac OS X) AppleWebKit/605.1.15", (17, 4, 1)),
        ("Mozilla/5.0 (iPad; CPU OS 16_6 like Mac OS X) AppleWebKit/605.1.15", (16, 6, None)),
        ("iPhone OS 17_4 like Mac OS X", (17, 4, None)),
        ("Mozilla/5.0 (iPod touch; CPU iPhone OS 15_8 like Mac OS X)", (15, 8, None)),
    ],
)
def test_ios_user_agents(ua, version):
    r = normalize_os(ua)
    assert r.family == "ios"
    assert r.product == "iOS/iPadOS"
    assert (r.version_major, r.version_minor, r.version_patch) == version


@pytest.mark.parametrize(
    ("ua", "major"),
    [
        ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 Chrome/120.0 Mobile Safari/537.36", 14),
        ("Mozilla/5.0 (Linux; Android 10; HUAWEI P30) AppleWebKit/537.36", 10),
        ("Dalvik/2.1.0 (Linux; U; Android 13; SM-S911B Build/TP1A.220624.014)", 13),
    ],
)
def test_android_user_agents(ua, major):
    r = normalize_os(ua)
    assert r.family == "android"
    assert r.product == "Android"
    assert r.version_major == major


def test_mozilla_version_not_used_as_os_version():
    r = normalize_os("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X)")
    assert r.version_major == 18


@pytest.mark.parametrize(
    "text",
    [
        "Cisco IOS Software, Version 15.2(4)M",
        "Cisco IOS XE Software, Version 17.9.4a",
        "Darwin 24.0.0; macOS Sequoia arm64",
    ],
)
def test_non_mobile_unaffected(text):
    assert normalize_os(text).family in ("network-os", "macos")
