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
        ("android-12.1", 12),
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


CPE_PREFIX = {
    "ios": "cpe:2.3:o:apple:iphone_os:",
    "android": "cpe:2.3:o:google:android:",
    "harmonyos": "cpe:2.3:o:huawei:harmonyos:",
}


@pytest.mark.parametrize(
    ("ua", "family"),
    [
        # Platform version absent: "Mozilla/5.0", browser and device numbers must not fill it (issue #76).
        ("Mozilla/5.0 (iPhone; like Mac OS X)", "ios"),
        ("Mozilla/5.0 (iPhone; CPU iPhone OS like Mac OS X) AppleWebKit/605.1.15 Version/17.4 Mobile/15E148", "ios"),
        ("Mozilla/5.0 (iPad; CPU OS like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Safari/604.1", "ios"),
        (
            "Mozilla/5.0 (Linux; Android; Pixel 8) AppleWebKit/537.36 Chrome/120.0.6099.43 Mobile Safari/537.36",
            "android",
        ),
        ("Dalvik/2.1.0 (Linux; U; Android; SM-S911B Build/TP1A.220624.014)", "android"),
        ("Mozilla/5.0 (Linux; HarmonyOS; NOH-AN00) AppleWebKit/537.36 Chrome/99.0.4844.88", "harmonyos"),
        # Platform version present but malformed.
        ("Mozilla/5.0 (iPhone; CPU iPhone OS x_y like Mac OS X) Version/17.4", "ios"),
        ("Mozilla/5.0 (iPad; CPU OS _4 like Mac OS X) Version/16.6", "ios"),
        ("Mozilla/5.0 (Linux; Android abc; Pixel 7) Chrome/119.0", "android"),
        ("Mozilla/5.0 (Linux; Android .1; SM-A515F) Chrome/118.0.5993.80", "android"),
    ],
)
def test_missing_platform_version_stays_unknown(ua, family):
    r = normalize_os(ua)
    assert r.family == family
    assert (r.version_major, r.version_minor, r.version_patch, r.version_build) == (None, None, None, None)
    assert r.precision == "product"
    assert r.os_key == CPE_PREFIX[family] + "*:*:*:*:*:*:*:*"


@pytest.mark.parametrize(
    ("text", "family"),
    [
        ("Cisco IOS Software, Version 15.2(4)M", "network-os"),
        ("Cisco IOS XE Software, Version 17.9.4a", "network-os"),
        ("Darwin 24.0.0; macOS Sequoia arm64", "macos"),
    ],
)
def test_non_mobile_unaffected(text, family):
    assert normalize_os(text).family == family
