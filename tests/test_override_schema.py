"""Override layers and data files are checked against the data schema (issue #107)."""

import copy
import re

import pytest

from os_normalizer import _datastore as datastore
from os_normalizer import clear_overrides, load_overrides, normalize_os
from os_normalizer._overrides import ENV_VAR
from os_normalizer._schema import SCHEMA, validate_data, validate_layer


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.delenv(ENV_VAR, raising=False)
    clear_overrides()
    yield
    clear_overrides()
    monkeypatch.delenv(ENV_VAR, raising=False)
    datastore.reset()


# A build beyond the packaged data, so a row with it is new.
B = max(end for _s, end, _p, _c in datastore.tables().windows_client_builds) + 500
WINDOWS = f"Windows NT 10.0 build {B}"
UBUNTU = "Ubuntu 22.04.4 LTS"
LAYER_A = {"windows": {"client_builds": [{"start": B, "product": "Windows 11", "channel": "99H9"}]}}


def _results():
    return normalize_os(WINDOWS), normalize_os(UBUNTU), normalize_os("Windows 11 Pro")


def _raises(layer, *fragments: str) -> str:
    with pytest.raises(ValueError, match=re.escape(fragments[0])) as info:
        load_overrides(layer)
    for fragment in fragments[1:]:
        assert fragment in str(info.value)
    return str(info.value)


@pytest.mark.parametrize("name", datastore.DATA_FILES)
def test_packaged_data_matches_schema(name):
    validate_data(name, datastore.packaged(name))


def test_schema_covers_every_data_file():
    assert set(SCHEMA) == set(datastore.DATA_FILES)


# Invalid layers: each raises a ValueError naming the file, table, row and field.


def test_misspelled_table():
    msg = _raises({"windows": {"client_buildz": [{"start": 1}]}}, "windows.client_buildz")
    assert "client_builds" in msg  # lists the valid tables


def test_unknown_data_file():
    _raises({"window": {}}, "unknown data file(s) ['window']")


def test_misspelled_field():
    _raises(
        {"windows": {"client_builds": [{"start": B, "prodcut": "Windows 11"}]}},
        f"windows.client_builds[0] (start={B}): unknown field(s) ['prodcut']",
    )


def test_missing_row_key():
    _raises(
        {"apple": {"macos": [{"version": "27", "codename": "Example"}]}},
        "apple.macos[0]: missing the row key 'darwin'",
    )


@pytest.mark.parametrize(
    ("layer", "fragment"),
    [
        ({"windows": {"client_builds": [{"start": "26300", "product": "X"}]}}, "start: expected an integer, got str"),
        ({"windows": {"client_builds": [{"start": True, "product": "X"}]}}, "start: expected an integer, got bool"),
        ({"windows": {"windows11_min_build": 22000.0}}, "windows.windows11_min_build: expected an integer"),
        ({"apple": {"macos": [{"darwin": 30, "version": 27}]}}, "version: expected a string, got int"),
        ({"linux": {"distros": [{"id": "x", "aliases": "x"}]}}, "aliases: expected a list of strings"),
        ({"linux": {"distros": [{"id": "x", "codenames": {"1": 1}}]}}, "codenames: expected a table of strings"),
        ({"windows": {"nt_client": {"ten": "Windows 10"}}}, "windows.nt_client: expected a table of"),
        ({"windows": {"client_builds": {"start": 1}}}, "windows.client_builds: expected an array of tables"),
        ({"windows": {"client_builds": ["x"]}}, "windows.client_builds[0]: expected a table"),
        ({"huawei": {"firmware": "s5700_firmware"}}, "huawei.firmware: expected a list of strings"),
        ({"bsd": {"derivatives": [{"id": "pfsense", "cpe_legacy": {"below": 2}}]}}, "cpe_legacy: expected a table"),
        ({"windows": []}, "windows: expected a table, got list"),
    ],
)
def test_wrong_type(layer, fragment):
    _raises(layer, fragment)


def test_duplicate_row_key_in_one_layer():
    row = {"start": B, "product": "Windows 11"}
    _raises({"windows": {"client_builds": [row, row]}}, f"duplicate start {B}")


def test_incomplete_new_row_is_rejected():
    # The reproduction from #107: this row was accepted, then any parse raised KeyError("product").
    _raises(
        {"windows": {"client_builds": [{"start": 99999}]}},
        "windows.client_builds",
        "start=99999",
        "missing required field(s) ['product'] (a new row must be complete)",
    )
    assert normalize_os(UBUNTU).distro == "ubuntu"
    assert normalize_os("Windows 11 Pro").product == "Windows 11"


def test_list_without_row_key_needs_complete_rows():
    _raises({"windows": {"ltsc": [{"product": "Windows 10"}]}}, "windows.ltsc[0]: missing required field(s)")


def test_field_that_needs_another():
    _raises(
        {"linux": {"distros": [{"id": "acme", "name": "Acme", "cpe_product": "acme_linux"}]}},
        "linux.distros",
        "'cpe_product' needs 'cpe_vendor'",
    )


def test_invalid_bsd_regex():
    _raises(
        {"bsd": {"derivatives": [{"id": "pfsense", "match": ["(unclosed"]}]}},
        "bsd.derivatives (id='pfsense').match: invalid regular expression",
    )


def test_toml_error_names_the_file(tmp_path):
    path = tmp_path / "bad.toml"
    path.write_text("[[windows.client_buildz]]\nstart = 1\n", encoding="utf-8")
    _raises(path, f"override {path}", "windows.client_buildz")


# Valid layers still apply.


def test_partial_update_of_existing_row():
    # Only the key and the changed field: the rest comes from the packaged row.
    load_overrides({"apple": {"macos": [{"darwin": 23, "codename": "Renamed"}]}})
    assert datastore.tables().macos_darwin[23] == ("macOS", "14", "Renamed")


def test_complete_new_row_and_later_layer_wins():
    load_overrides(LAYER_A)
    assert normalize_os(WINDOWS).kernel_version == "99H9"
    load_overrides({"windows": {"client_builds": [{"start": B, "channel": "99H8"}]}})
    assert normalize_os(WINDOWS).kernel_version == "99H8"


def test_validate_layer_accepts_partial_rows():
    validate_layer({"windows": {"client_builds": [{"start": 22631, "channel": "23H2"}]}})


# A rejected layer changes nothing.


def test_rejected_layer_leaves_previous_layers_in_place():
    load_overrides(LAYER_A)
    expected = _results()
    _raises({"windows": {"client_builds": [{"start": B + 1}]}}, "missing required field(s) ['product']")
    _raises({"windows": {"client_buildz": []}}, "windows.client_buildz")
    assert _results() == expected
    assert expected[0].kernel_version == "99H9"


def test_rejected_layer_with_no_previous_layers():
    expected = _results()
    _raises({"windows": {"client_builds": [{"start": 99999}]}}, "missing required field(s)")
    assert _results() == expected


# The caller's dict can't change installed data afterwards.


def test_caller_mutation_after_load_has_no_effect():
    layer = copy.deepcopy(LAYER_A)
    load_overrides(layer)
    layer["windows"]["client_builds"][0]["channel"] = "00H0"
    layer["windows"]["client_builds"][0].pop("product")
    layer["windows"]["client_buildz"] = []
    datastore.reset()  # even a rebuild of the tables reads the copy taken at load time
    assert normalize_os(WINDOWS).kernel_version == "99H9"


# OS_NORMALIZER_DATA files use the same schema.


def test_invalid_environment_file_raises_on_use(tmp_path, monkeypatch):
    path = tmp_path / "env.toml"
    path.write_text("[[windows.client_builds]]\nstart = 99999\n", encoding="utf-8")
    monkeypatch.setenv(ENV_VAR, str(path))
    datastore.reset()
    # Every parse raises, naming the problem, until the file is fixed or the variable unset.
    for _ in range(2):
        with pytest.raises(ValueError, match=r"missing required field\(s\) \['product'\]"):
            normalize_os(UBUNTU)
    # load_overrides checks the data it would produce, so it reports the environment file too.
    with pytest.raises(ValueError, match=r"missing required field\(s\) \['product'\]"):
        load_overrides({"apple": {"macos": [{"darwin": 23, "codename": "X"}]}})
    monkeypatch.delenv(ENV_VAR)
    assert normalize_os(UBUNTU).distro == "ubuntu"


def test_misspelled_environment_file_names_the_file(tmp_path, monkeypatch):
    path = tmp_path / "env.toml"
    path.write_text("[apple]\nmacoss = []\n", encoding="utf-8")
    monkeypatch.setenv(ENV_VAR, str(path))
    datastore.reset()
    with pytest.raises(ValueError, match=re.escape(f"override {path}: apple: unknown table(s) apple.macoss")):
        normalize_os("macOS 14")


def test_valid_environment_file_applies(tmp_path, monkeypatch):
    path = tmp_path / "env.toml"
    path.write_text(f'[[windows.client_builds]]\nstart = {B}\nproduct = "Windows 11"\nchannel = "99H7"\n', "utf-8")
    monkeypatch.setenv(ENV_VAR, str(path))
    datastore.reset()
    assert normalize_os(WINDOWS).kernel_version == "99H7"
