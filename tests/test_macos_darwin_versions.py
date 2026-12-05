"""macOS versions derived from the Darwin major (issue #6)."""

import pytest

from os_normalizer import normalize_os
from os_normalizer.helpers import INFERRED_CONFIDENCE_CAP
from os_normalizer.parsers.macos import version_for_darwin


@pytest.mark.parametrize(
    ("darwin", "version"),
    [(5, "10.1"), (8, "10.4"), (18, "10.14"), (19, "10.15"), (20, "11"), (24, "15"), (25, "26"), (26, "27"), (30, "31")],
)
def test_version_for_darwin(darwin, version):
    assert version_for_darwin(darwin) == version


def test_version_for_darwin_before_10_1():
    assert version_for_darwin(1) is None


def test_mojave_from_darwin_18():
    r = normalize_os("Darwin 18.7.0 x86_64")
    assert (r.product, r.version_major, r.version_minor, r.codename) == ("macOS", 10, 14, "Mojave")
    assert "inferred" not in r.evidence


def test_future_darwin_is_inferred():
    r = normalize_os("Darwin 26.0.0 arm64")
    assert r.version_major == 27
    assert r.codename is None
    assert "Darwin 26" in r.evidence["inferred"]["version"]
    assert r.confidence <= INFERRED_CONFIDENCE_CAP
    assert r.os_key == "cpe:2.3:o:apple:macos:27.0:*:*:*:*:*:arm64:*"


@pytest.mark.parametrize(
    ("text", "codename", "minor"),
    [("Mac OS X Mountain Lion", "Mountain Lion", None), ("macOS High Sierra", "High Sierra", None)],
)
def test_longest_codename_wins(text, codename, minor):
    r = normalize_os(text)
    assert r.codename == codename
    assert r.version_major == 10
