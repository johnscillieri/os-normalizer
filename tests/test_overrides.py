"""Runtime data overrides (issue #10)."""

import pytest

from os_normalizer import clear_overrides, datastore, load_overrides, normalize_os
from os_normalizer.overrides import ENV_VAR


@pytest.fixture(autouse=True)
def _clean(monkeypatch):
    monkeypatch.delenv(ENV_VAR, raising=False)
    clear_overrides()
    yield
    clear_overrides()
    monkeypatch.delenv(ENV_VAR, raising=False)
    datastore.reset()


NEW_BUILD = {"windows": {"client_builds": [{"start": 26300, "end": 26399, "product": "Windows 11", "channel": "26H2"}]}}


def test_dict_override_adds_windows_build():
    assert "inferred" in normalize_os("Windows NT 10.0 build 26300").evidence
    load_overrides(NEW_BUILD)
    r = normalize_os("Windows NT 10.0 build 26300")
    assert r.kernel_version == "26H2"
    assert "inferred" not in r.evidence
    assert r.os_key.split(":")[4] == "windows_11_26h2"  # new channel flows into CPE


def test_clear_overrides_restores_packaged_data():
    load_overrides(NEW_BUILD)
    clear_overrides()
    assert normalize_os("Windows NT 10.0 build 26300").kernel_version != "26H2"


def test_toml_file_override_updates_existing_row(tmp_path):
    f = tmp_path / "data.toml"
    f.write_text('[[apple.macos]]\ndarwin = 26\nversion = "27"\ncodename = "Example"\n', encoding="utf-8")
    load_overrides(f)
    r = normalize_os("Darwin 26.0.0 arm64")
    assert (r.version_major, r.codename) == (27, "Example")
    assert "inferred" not in r.evidence


def test_override_replaces_matching_row_fields():
    load_overrides({"apple": {"macos": [{"darwin": 25, "codename": "Renamed"}]}})
    r = normalize_os("Darwin 25.1.0")
    assert (r.version_major, r.codename) == (26, "Renamed")


def test_env_var_layer(tmp_path, monkeypatch):
    f = tmp_path / "env.toml"
    f.write_text(
        '[[linux.distros]]\nid = "newdistro"\nname = "New Distro"\naliases = ["new distro"]\nvendor = "NewCo"\n',
        encoding="utf-8",
    )
    monkeypatch.setenv(ENV_VAR, str(f))
    datastore.reset()
    r = normalize_os("New Distro 3.1 Linux")
    assert (r.distro, r.product, r.vendor, r.version_major) == ("newdistro", "New Distro", "NewCo", 3)


def test_later_layers_win():
    load_overrides({"windows": {"client_builds": [{"start": 26300, "product": "Windows 11", "channel": "A"}]}})
    load_overrides({"windows": {"client_builds": [{"start": 26300, "channel": "B"}]}})
    assert normalize_os("Windows NT 10.0 build 26300").kernel_version == "B"


def test_unknown_override_section_rejected():
    with pytest.raises(ValueError, match="unknown data file"):
        load_overrides({"solaris": {}})
