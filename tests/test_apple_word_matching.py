"""iOS and macOS are detected from whole words, not substrings (issue #66)."""

import pytest

from os_normalizer import normalize_os

UNKNOWN_KEY = "cpe:2.3:o:unknown:unknown:*:*:*:*:*:*:*:*"


@pytest.mark.parametrize(
    "text",
    [
        "Nagios Core 4.4.6",
        "linksys-vpn Mod_Security|NOYB Nagios Access nagios admin",
        "test scenarios 2.0",
        "radios 5.0",
        "bios 2.1",
        "studios 3.4",
    ],
)
def test_words_containing_ios_are_not_ios(text: str) -> None:
    """A word that merely contains "ios" is not Apple iOS."""
    result = normalize_os(text)
    assert result.family is None
    assert result.os_key == UNKNOWN_KEY


@pytest.mark.parametrize(
    "text",
    [
        "HTTP/1.1 200 OK\r\nX-Powered-By: Darwin\r\nX-Redirect-By: WordPress\r\n",
        "Charles Darwin 1859",
        "darwinism 2.0",
    ],
)
def test_darwin_without_kernel_version_is_not_macos(text: str) -> None:
    """A Darwin mention with no kernel version or "Kernel" after it is not macOS."""
    result = normalize_os(text)
    assert result.family is None
    assert result.os_key == UNKNOWN_KEY


@pytest.mark.parametrize("text", ["FortiOS 7.2.4", "FortiOS v7.0.12 build0523", "fortigate fortios 6.4"])
def test_fortios_is_network_not_ios(text: str) -> None:
    """The "ios " inside "fortios " no longer turns a FortiGate banner into iOS."""
    assert normalize_os(text).family == "network-os"


@pytest.mark.parametrize(
    "text",
    [
        "Darwin 24.0.0",
        "Darwin 24",
        "Darwin Kernel Version 23.1.0: Mon Oct  9 21:27:24 PDT 2023",
        "CFNetwork/1490.0.4 Darwin/23.2.0",
        "Darwin-19.6.0-x86_64-i386-64bit",
        "x86_64-apple-darwin19.6.0",
        "macOS-14.1-arm64-arm-64bit",
        "MacOSX 10.15",
        "Mac OS X 10.6.8",
        "darwin 23.0.0; macos x86_64",
    ],
)
def test_macos_forms_still_detected(text: str) -> None:
    """Real Darwin/macOS forms are still macOS."""
    assert normalize_os(text).family == "macos"


@pytest.mark.parametrize(("text", "major"), [("iOS 17.5.1", 17), ("iPadOS 17.4", 17), ("ios-17.2", 17)])
def test_ios_forms_still_detected(text: str, major: int) -> None:
    """Whole-word iOS/iPadOS is still iOS, with its version."""
    result = normalize_os(text)
    assert result.family == "ios"
    assert result.product == "iOS/iPadOS"
    assert result.version_major == major
