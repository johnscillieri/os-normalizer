"""macOS versions derived from the Darwin major (issue #6)."""

import pytest

from os_normalizer import _datastore as datastore
from os_normalizer import normalize_os
from os_normalizer._helpers import INFERRED_CONFIDENCE_CAP
from os_normalizer._parsers.macos import version_for_darwin


@pytest.mark.parametrize(
    ("darwin", "version"),
    [
        (5, "10.1"),
        (8, "10.4"),
        (18, "10.14"),
        (19, "10.15"),
        (20, "11"),
        (24, "15"),
        (25, "26"),
        (26, "27"),
        (30, "31"),
    ],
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
    darwin = max(datastore.tables().macos_darwin) + 5  # beyond the data, however current it is
    r = normalize_os(f"Darwin {darwin}.0.0 arm64")
    assert r.version_major == darwin + 1
    assert r.codename is None
    assert f"Darwin {darwin}" in r.evidence["inferred"]["version"]
    assert r.confidence <= INFERRED_CONFIDENCE_CAP
    assert r.os_key == f"cpe:2.3:o:apple:macos:{darwin + 1}.0:*:*:*:*:*:arm64:*"


def test_darwin_26_is_macos_27_from_data():
    r = normalize_os("Darwin 26.0.0 arm64")
    assert (r.version_major, r.codename) == (27, "Golden Gate")
    assert "inferred" not in r.evidence


@pytest.mark.parametrize(
    ("text", "codename"),
    [("Mac OS X Mountain Lion", "Mountain Lion"), ("macOS High Sierra", "High Sierra")],
)
def test_longest_codename_wins(text, codename):
    r = normalize_os(text)
    assert r.codename == codename
    assert r.version_major == 10
