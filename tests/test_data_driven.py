"""Tests generated from the packaged data files (issues #11 and #90).

Rows of these tables each get a generated test, so a new row in one of them is tested
automatically:

- windows.toml: client_builds, server_builds and the aliases of products
- apple.toml: macos (each Darwin major)
- linux.toml: distros (each alias, and each id's CPE tokens)

Other tables (ESXi builds, Huawei series, BSD derivatives, kernel tags, codename maps) are not
enumerated here.

The expected values of generated tests are read from the same tables the parser uses, so they
check that the parser applies the data, not that the data is right: a wrong value in a table
passes. Release facts are checked independently by literal expectations, such as
test_known_darwin_releases below and the snapshot and per-platform tests (test_windows.py,
test_macos.py, test_linux.py, test_cpe_linux_tokens.py and others).
"""

import re

import pytest

from os_normalizer import _datastore as datastore
from os_normalizer import normalize_os

T = datastore.tables()


def _id(row):
    start, end, product, channel = row
    return f"{product}-{channel or 'nochannel'}-{start}-{end}".replace(" ", "_")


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


def _version_parts(version):
    """'10.4' -> (10, 4); '11' -> (11, None): a version without a minor leaves it unknown."""
    major, _, minor = version.partition(".")
    return int(major), int(minor) if minor else None


@pytest.mark.parametrize("darwin", sorted(T.macos_darwin), ids=lambda d: f"darwin{d}-macOS_{T.macos_darwin[d][1]}")
def test_every_darwin_row(darwin):
    _prod, version, codename = T.macos_darwin[darwin]
    r = normalize_os(f"Darwin {darwin}.0.0")
    assert r.product == "macOS"
    assert r.codename == codename
    # Every component, so a right major with a wrong (or invented) minor fails.
    assert (r.version_major, r.version_minor, r.version_patch) == (*_version_parts(version), None)
    assert "inferred" not in r.evidence


# Independent of apple.toml: changing a version or codename in the data fails here even though
# the generated test above follows the data.
@pytest.mark.parametrize(
    ("darwin", "major", "minor", "codename"),
    [
        (5, 10, 1, "Puma"),
        (8, 10, 4, "Tiger"),
        (14, 10, 10, "Yosemite"),
        (19, 10, 15, "Catalina"),
        (20, 11, None, "Big Sur"),
        (24, 15, None, "Sequoia"),
        (25, 26, None, "Tahoe"),
    ],
)
def test_known_darwin_releases(darwin, major, minor, codename):
    r = normalize_os(f"Darwin {darwin}.0.0")
    assert (r.product, r.version_major, r.version_minor, r.codename) == ("macOS", major, minor, codename)
    assert "inferred" not in r.evidence


@pytest.mark.parametrize(("alias", "row"), T.distro_aliases, ids=[a for a, _ in T.distro_aliases])
def test_every_distro_alias(alias, row):
    r = normalize_os(f"{alias} 7.1 Linux")
    assert r.family == "linux"
    assert r.distro == row["id"]
    assert r.product == row.get("name", row["id"])
    assert (r.version_major, r.version_minor) == (7, 1)


# A CPE 2.3 vendor/product token that needs no quoting: lowercase letters, digits and the
# unquoted punctuation "-" "." "_" (NISTIR 7695 section 6.2).
_PLAIN_TOKEN = re.compile(r"[a-z0-9][a-z0-9._-]*")


@pytest.mark.parametrize("distro_id", sorted(T.distros))
def test_every_distro_has_a_clean_cpe(distro_id):
    """Smoke test: each distro id yields a well-formed CPE with plain vendor/product tokens.

    It doesn't check which tokens; the literal tokens are in test_cpe_linux_tokens.py and the
    os-release snapshots.
    """
    row = T.distros[distro_id]
    r = normalize_os(
        "Linux host 6.1.0", {"os_release": f'ID={distro_id}\nNAME="{row.get("name", distro_id)}"\nVERSION_ID="1"'}
    )
    parts = r.os_key.split(":")
    assert parts[:3] == ["cpe", "2.3", "o"], r.os_key
    assert len(parts) == 13, r.os_key
    vendor, product = parts[3:5]
    assert _PLAIN_TOKEN.fullmatch(vendor), r.os_key
    assert _PLAIN_TOKEN.fullmatch(product), r.os_key
    if row.get("cpe_vendor"):
        assert (vendor, product) == (row["cpe_vendor"], row["cpe_product"])
