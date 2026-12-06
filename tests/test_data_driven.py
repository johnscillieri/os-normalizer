"""Tests generated from the packaged data files (issue #11).

Adding a row to os_normalizer/data/*.toml automatically adds a test for it.
"""

import pytest

from os_normalizer import datastore, normalize_os

T = datastore.tables()


def _id(row):
    return f"{row[2]}-{row[0]}".replace(" ", "_")


@pytest.mark.parametrize("row", T.windows_client_builds, ids=_id)
def test_every_client_build_row(row):
    start, end, product, channel = row
    for build in sorted({start, end}):
        r = normalize_os(f"Windows build {build}")
        assert r.family == "windows"
        assert r.product == product
        assert r.version_build == str(build)
        assert "inferred" not in r.evidence
        if product in ("Windows 10", "Windows 11"):
            assert r.kernel_version == channel
            assert r.os_key.split(":")[4] == f"{product.lower().replace(' ', '_')}_{channel.lower()}"


@pytest.mark.parametrize("row", T.windows_server_builds, ids=_id)
def test_every_server_build_row(row):
    start, end, product, _channel = row
    for build in sorted({start, end}):
        r = normalize_os(f"Windows Server build {build}")
        assert r.product == product
        assert "inferred" not in r.evidence


@pytest.mark.parametrize(
    ("product", "aliases"), T.windows_product_patterns, ids=[p for p, _ in T.windows_product_patterns]
)
def test_every_windows_alias(product, aliases):
    for alias in aliases:
        assert normalize_os(alias).product == product, alias


@pytest.mark.parametrize("darwin", sorted(T.macos_darwin), ids=lambda d: f"darwin{d}")
def test_every_darwin_row(darwin):
    _prod, version, codename = T.macos_darwin[darwin]
    r = normalize_os(f"Darwin {darwin}.0.0")
    assert r.product == "macOS"
    assert r.codename == codename
    assert r.version_major == int(version.split(".")[0])
    assert "inferred" not in r.evidence


@pytest.mark.parametrize(("alias", "row"), T.distro_aliases, ids=[a for a, _ in T.distro_aliases])
def test_every_distro_alias(alias, row):
    r = normalize_os(f"{alias} 7.1 Linux")
    assert r.family == "linux"
    assert r.distro == row["id"]
    assert r.product == row.get("name", row["id"])
    assert (r.version_major, r.version_minor) == (7, 1)


@pytest.mark.parametrize("distro_id", sorted(T.distros))
def test_every_distro_has_a_clean_cpe(distro_id):
    row = T.distros[distro_id]
    r = normalize_os(
        "Linux host 6.1.0", {"os_release": f'ID={distro_id}\nNAME="{row.get("name", distro_id)}"\nVERSION_ID="1"'}
    )
    vendor, product = r.os_key.split(":")[3:5]
    assert vendor
    assert product
    assert "\\" not in vendor + product, r.os_key
