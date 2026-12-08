"""Windows product name detection incl. Server 2025 and unknown future names (issue #5)."""

import pytest

from os_normalizer import datastore, normalize_os


@pytest.mark.parametrize(
    ("text", "edition"),
    [
        ("Windows Server 2025 Datacenter", "Datacenter"),
        ("Microsoft Windows 2025 Standard", "Standard"),
        ("win2k25 x64", None),
        ("WIN2025", None),
    ],
)
def test_server_2025_detected_by_name(text, edition):
    r = normalize_os(text)
    assert r.product == "Windows Server 2025"
    assert (r.version_major, r.version_minor) == (10, 0)
    assert r.edition == edition
    assert "inferred" not in r.evidence


# Unknown-name tests use the minimal data in conftest.py, so adding these releases to the packaged
# data later can't break them (issue #90).
@pytest.mark.usefixtures("minimal_release_data")
@pytest.mark.parametrize(
    ("text", "product"),
    [
        ("Windows Server 2031 Standard 10.0.30100", "Windows Server 2031"),
        ("windows server 2033 r2", "Windows Server 2033 R2"),
        ("Windows 12 Pro", "Windows 12"),
    ],
)
def test_unknown_product_names_are_taken_from_text_and_marked_inferred(text, product):
    assert product not in datastore.tables().windows_product_defaults
    r = normalize_os(text)
    assert r.product == product
    assert "not in the Windows data file" in r.evidence["inferred"]["product"]


@pytest.mark.usefixtures("minimal_release_data")
def test_unknown_server_name_beats_build_guess():
    # Build 30100 alone would be inferred as the newest known server; the explicit name wins.
    assert normalize_os("Windows Server 2031 Standard 10.0.30100").product == "Windows Server 2031"


@pytest.mark.parametrize(
    ("text", "product"),
    [
        ("Windows 32-bit", "Windows"),
        ("Windows 10.0.19045", "Windows 10"),
        ("Windows 11 Pro", "Windows 11"),
    ],
)
def test_generic_fallback_does_not_misfire(text, product):
    r = normalize_os(text)
    assert "inferred" not in r.evidence
    assert r.product == product
