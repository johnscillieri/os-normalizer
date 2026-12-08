"""Versions written next to any recognized macOS spelling are read in full (issue #75)."""

import pytest

from os_normalizer import normalize_os


@pytest.mark.parametrize(
    ("text", "version", "precision", "os_key"),
    [
        ("macOS 14.7.2", (14, 7, 2), "patch", "cpe:2.3:o:apple:macos:14.7.2:*:*:*:*:*:*:*"),
        ("Mac OS X 10.6.8", (10, 6, 8), "patch", "cpe:2.3:o:apple:macos:10.6.8:*:*:*:*:*:*:*"),
        ("MacOSX 10.15", (10, 15, None), "minor", "cpe:2.3:o:apple:macos:10.15:*:*:*:*:*:*:*"),
        ("macOS-14.1-arm64-arm-64bit", (14, 1, None), "minor", "cpe:2.3:o:apple:macos:14.1:*:*:*:*:*:arm64:*"),
        ("OS X 10.9.5", (10, 9, 5), "patch", "cpe:2.3:o:apple:macos:10.9.5:*:*:*:*:*:*:*"),
        ("macOS 14", (14, None, None), "major", "cpe:2.3:o:apple:macos:14.0:*:*:*:*:*:*:*"),
    ],
)
def test_explicit_macos_version(text: str, version: tuple, precision: str, os_key: str) -> None:
    """Major, minor and patch are kept as written; missing parts stay unknown."""
    result = normalize_os(text)
    assert result.family == "macos"
    assert (result.version_major, result.version_minor, result.version_patch) == version
    assert result.precision == precision
    assert result.os_key == os_key


def test_explicit_version_refines_matching_darwin() -> None:
    """When the written version agrees with Darwin's, its patch is added to Darwin's major/minor."""
    result = normalize_os("Mac OS X 10.15.7 Darwin 19.6.0")
    assert (result.version_major, result.version_minor, result.version_patch) == (10, 15, 7)
    assert result.codename == "Catalina"
    assert result.precision == "patch"
    assert result.os_key == "cpe:2.3:o:apple:macos:10.15.7:*:*:*:*:*:*:*"


def test_explicit_version_refines_matching_codename() -> None:
    """A codename gives the major; a written version with the same major adds minor and patch."""
    result = normalize_os("macOS 14.7.2 Sonoma")
    assert (result.version_major, result.version_minor, result.version_patch) == (14, 7, 2)
    assert result.codename == "Sonoma"
    assert result.os_key == "cpe:2.3:o:apple:macos:14.7.2:*:*:*:*:*:*:*"


@pytest.mark.parametrize(
    ("text", "version", "codename"),
    [
        # Darwin 19 is 10.15; the written 10.14.6 disagrees, so Darwin's version stands.
        ("Mac OS X 10.14.6 Darwin 19.6.0", (10, 15, None), "Catalina"),
        # Sonoma is 14; the written 15.1 disagrees, so the codename's major stands.
        ("macOS 15.1 Sonoma", (14, None, None), "Sonoma"),
    ],
)
def test_conflicting_explicit_version_keeps_hint(text: str, version: tuple, codename: str) -> None:
    """On a conflict the Darwin/codename hint wins and none of the written version is mixed in."""
    result = normalize_os(text)
    assert (result.version_major, result.version_minor, result.version_patch) == version
    assert result.codename == codename


@pytest.mark.parametrize(
    "text",
    [
        # Browsers freeze this token at 10_15_7 regardless of the real macOS version.
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15",
        # "x86" is an architecture, not "macOS X 86".
        "macos x86_64",
    ],
)
def test_non_version_numbers_are_not_read(text: str) -> None:
    """Numbers that only look like a version after a macOS word leave the version unknown."""
    result = normalize_os(text)
    assert result.family == "macos"
    assert (result.version_major, result.version_minor, result.version_patch) == (None, None, None)
