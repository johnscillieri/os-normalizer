"""Newer / unknown Windows builds (issue #4)."""

import pytest

from os_normalizer import _datastore as datastore
from os_normalizer import normalize_os
from os_normalizer._helpers import INFERRED_CONFIDENCE_CAP

# Builds beyond whatever the data knows, so these stay "unknown" as the data is refreshed.
NEWEST_CLIENT = max(end for _s, end, _p, _c in datastore.tables().windows_client_builds)
NEWEST_SERVER = datastore.tables().windows_server_builds[-1][1]


def test_windows_11_25h2_build_26200():
    r = normalize_os("Windows NT 10.0 build 26200 x64")
    assert r.product == "Windows 11"
    assert r.release == "25H2"
    assert r.kernel_version == "10.0.26200"
    assert r.os_key == "cpe:2.3:o:microsoft:windows_11_25h2:10.0.26200:*:*:*:*:*:x64:*"
    assert "inferred" not in r.evidence


@pytest.mark.parametrize("build", ["22100", str(NEWEST_CLIENT + 1000), str(NEWEST_CLIENT + 5000)])
def test_unknown_client_build_is_inferred_windows_11(build):
    r = normalize_os(f"Windows NT 10.0 build {build}")
    assert r.product == "Windows 11"
    assert r.version_build == build
    assert "product" in r.evidence["inferred"]
    assert r.confidence <= INFERRED_CONFIDENCE_CAP
    assert r.os_key.startswith("cpe:2.3:o:microsoft:windows_11:10.0.")


def test_pre_windows_11_unknown_build_is_not_inferred():
    r = normalize_os("Windows NT 10.0 build 19999")
    assert r.product == "Windows 10/11"
    assert "inferred" not in r.evidence


def test_named_product_beats_inference():
    r = normalize_os(f"Windows 10 Pro build {NEWEST_CLIENT + 1000}")
    assert r.product == "Windows 10"
    assert "inferred" not in r.evidence


def test_newer_server_build_is_not_labeled_client():
    r = normalize_os(f"Windows Server build {NEWEST_SERVER + 100} Datacenter")
    assert r.product == datastore.tables().windows_server_builds[-1][2]
    assert r.edition == "Datacenter"
    assert "newer than the newest known server build" in r.evidence["inferred"]["product"]
    assert r.confidence <= INFERRED_CONFIDENCE_CAP


def test_known_server_build_unchanged():
    r = normalize_os("Windows Server build 20348 Standard")
    assert r.product == "Windows Server 2022"
    assert "inferred" not in r.evidence
