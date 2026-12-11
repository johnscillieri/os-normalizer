"""Tests for the packaged data files and their loader (issue #3)."""

import pytest

from os_normalizer import _datastore as datastore


@pytest.mark.parametrize("name", datastore.DATA_FILES)
def test_data_file_has_metadata(name):
    meta = datastore.packaged(name)["meta"]
    assert meta["generated_at"]
    assert meta["sources"]


def test_tables_hold_packaged_lookups():
    t = datastore.tables()
    assert t.macos_aliases["tahoe"] == "macOS 26"
    assert t.windows_nt_client[(6, 1)] == "Windows 7"


def test_build_ranges_are_sorted_and_well_formed():
    for builds in (datastore.tables().windows_client_builds, datastore.tables().windows_server_builds):
        starts = [b[0] for b in builds]
        assert starts == sorted(starts)
        assert all(start <= end for start, end, _p, _c in builds)


def test_windows_releases_derived_from_build_data():
    channels = datastore.tables().windows_releases
    assert {"1507", "22h2", "24h2"} <= channels
    assert "rtm" not in channels  # pre-Windows 10 service levels aren't CPE release tokens


def test_windows_releases_include_every_windows_10_and_11_build_row():
    # Datastore invariant: windows_releases is derived from every Windows 10/11 client build row,
    # so a new row's channel needs no code change. The CPE output itself is checked end to end in
    # test_cpe_windows_tokens.py and test_overrides.py.
    t = datastore.tables()
    for _start, _end, product, channel in t.windows_client_builds:
        if product in ("Windows 10", "Windows 11"):
            assert channel.lower() in t.windows_releases, (product, channel)


def test_distro_alternate_ids_share_a_row():
    d = datastore.tables().distros
    assert d["amazon"] is d["amzn"]
    assert d["redhat"]["cpe_product"] == "enterprise_linux"


def test_merge_rows_by_key():
    base = {"client_builds": [{"start": 1, "product": "A", "release": "x"}], "meta": {"a": 1}}
    out = datastore.merge(
        base,
        {"client_builds": [{"start": 1, "release": "y"}, {"start": 2, "product": "B"}], "meta": {"b": 2}},
    )
    assert out["client_builds"] == [{"start": 1, "product": "A", "release": "y"}, {"start": 2, "product": "B"}]
    assert out["meta"] == {"a": 1, "b": 2}
    assert base["client_builds"][0]["release"] == "x"  # base not mutated
