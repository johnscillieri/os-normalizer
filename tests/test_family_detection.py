"""Family-detection fallbacks in ``detect_family`` that no other test reaches (issue #167)."""

import pytest

from os_normalizer import normalize_os
from os_normalizer.constants import OSFamily
from os_normalizer.os_normalizer import detect_family


@pytest.mark.parametrize(
    "text",
    [
        "Huawei phone iOS 17.2",  # "huawei" is a network keyword, but the bare word "iOS" wins
        "Juniper Junos iOS 12 app",
    ],
)
def test_network_keyword_with_bare_ios_is_ios(text) -> None:
    family, confidence, evidence = detect_family(text, {})
    assert family == OSFamily.IOS
    assert confidence == 0.6
    assert evidence == {"hit": "ios"}
    assert normalize_os(text).family == OSFamily.IOS


@pytest.mark.parametrize(
    "text",
    [
        "Cisco IOS 15.2(4)M",  # "cisco" keeps it network
        "IOS XR 7.3.2",  # IOS XR without the vendor name is still Cisco
    ],
)
def test_cisco_ios_stays_network(text) -> None:
    assert detect_family(text, {})[0] == OSFamily.NETWORK


@pytest.mark.parametrize("text", ["AndroidTV 11", "androidos 9"])
def test_android_substring_fallback(text) -> None:
    # Not the whole word "android", so ANDROID_RE misses it; the substring fallback still catches it.
    family, confidence, evidence = detect_family(text.lower(), {})
    assert family == OSFamily.ANDROID
    assert confidence == 0.6
    assert evidence == {"hit": "android"}
    p = normalize_os(text)
    assert p.family == OSFamily.ANDROID
    assert p.product == "Android"
