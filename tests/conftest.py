"""Shared fixtures."""

import pytest

from os_normalizer import _datastore as datastore
from os_normalizer._overrides import ENV_VAR

# A small, fixed slice of release data for tests of the unknown-release policy (issue #90).
# Those tests need names that are guaranteed to be missing from the data. Against the packaged
# files, a routine data refresh (say, adding Windows Server 2040) would break them without any
# parser regression. Each entry replaces one top-level key of a packaged data file.
MINIMAL_RELEASE_DATA = {
    "windows": {
        "products": [
            {"name": "Windows 11", "aliases": ["windows 11"], "nt": "10.0", "cpe": "windows_11"},
            {"name": "Windows 10", "aliases": ["windows 10"], "nt": "10.0", "cpe": "windows_10"},
            {
                "name": "Windows Server 2025",
                "aliases": ["windows server 2025"],
                "nt": "10.0",
                "cpe": "windows_server_2025",
            },
        ],
    },
    "linux": {
        "distros": [
            {
                "id": "ubuntu",
                "name": "Ubuntu",
                "aliases": ["ubuntu"],
                "codenames": {"24.04": "noble"},
                "vendor": "Canonical",
                "cpe_vendor": "canonical",
                "cpe_product": "ubuntu_linux",
                "cpe_strategy": "ubuntu",
            },
        ],
    },
}


@pytest.fixture
def minimal_release_data(monkeypatch):
    """Serve MINIMAL_RELEASE_DATA in place of the matching packaged data, then restore it.

    The derived tables are rebuilt through the real loader, and the caches are reset on both
    sides so no other test sees the minimal data, whatever order the tests run in.
    """
    real_packaged = datastore.packaged

    def packaged(name):
        return {**real_packaged(name), **MINIMAL_RELEASE_DATA.get(name, {})}

    monkeypatch.delenv(ENV_VAR, raising=False)
    monkeypatch.setattr(datastore, "packaged", packaged)
    datastore.reset()
    yield datastore.tables()
    monkeypatch.undo()
    datastore.reset()
