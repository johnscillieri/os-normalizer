"""Inputs newer than the packaged data still parse sensibly (issue #11).

These lock in the inference rules so a release the data doesn't know yet degrades to a
flagged guess instead of a wrong or empty answer.
"""

import pytest

from os_normalizer import _datastore as datastore
from os_normalizer import normalize_os
from os_normalizer._helpers import INFERRED_CONFIDENCE_CAP

# Build tests derive their inputs from the packaged data's newest rows, so they stay beyond the
# data however current it is.
T = datastore.tables()
NEWEST_CLIENT_BUILD = T.windows_client_builds[-1][1]
NEWEST_SERVER_BUILD = T.windows_server_builds[-1][1]


@pytest.mark.parametrize("offset", [1, 1000, 10000])
def test_windows_client_build_beyond_data(offset):
    build = NEWEST_CLIENT_BUILD + offset
    r = normalize_os(f"Windows NT 10.0 build {build} x64")
    assert r.product == "Windows 11"
    assert r.version_build == str(build)
    assert "product" in r.evidence["inferred"]
    assert r.confidence <= INFERRED_CONFIDENCE_CAP
    assert r.os_key.split(":")[4] == "windows_11"


def test_windows_server_build_beyond_data():
    r = normalize_os(f"Windows Server build {NEWEST_SERVER_BUILD + 500}")
    assert r.product.startswith("Windows Server")
    assert "product" in r.evidence["inferred"]


# The name tests below run against the minimal data in conftest.py, which is guaranteed not to
# list these releases, so a data refresh that adds them can't break the policy being tested.
@pytest.mark.usefixtures("minimal_release_data")
@pytest.mark.parametrize(
    ("text", "product"), [("Windows Server 2040", "Windows Server 2040"), ("Windows 13 Home", "Windows 13")]
)
def test_windows_names_beyond_data(text, product):
    assert product not in datastore.tables().windows_product_defaults
    r = normalize_os(text)
    assert r.product == product
    assert "product" in r.evidence["inferred"]


@pytest.mark.usefixtures("minimal_release_data")
def test_linux_distro_version_beyond_data():
    assert "30.04" not in datastore.tables().distros["ubuntu"]["codenames"]
    r = normalize_os("Ubuntu 30.04 LTS Linux")
    assert (r.distro, r.version_major, r.version_minor) == ("ubuntu", 30, 4)
    assert r.codename is None  # unknown codename is left empty, not guessed


@pytest.mark.usefixtures("minimal_release_data")
def test_linux_distro_version_in_minimal_data_gets_its_codename():
    # Control for the test above: the same input shape does get a codename the data lists.
    assert normalize_os("Ubuntu 24.04 LTS Linux").codename == "Noble"


@pytest.mark.parametrize(("text", "major"), [("iOS 30.1", 30), ("Android 25", 25)])
def test_mobile_versions_beyond_data(text, major):
    assert normalize_os(text).version_major == major
