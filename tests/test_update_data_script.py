"""scripts/update_data.py against offline fixtures (issue #12)."""

import importlib.util
import shutil
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "update_data"

spec = importlib.util.spec_from_file_location("update_data", ROOT / "scripts" / "update_data.py")
update_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update_data)


@pytest.fixture
def data_dir(tmp_path):
    for f in (ROOT / "os_normalizer" / "data").glob("*.toml"):
        shutil.copy(f, tmp_path / f.name)
    return tmp_path


def run(data_dir):
    files, summary = update_data.update(data_dir, FIXTURES, "2099-01-02")
    return {k: tomllib.loads(v) for k, v in files.items()}, files, summary


def test_adds_only_newer_windows_builds(data_dir):
    before = tomllib.loads((data_dir / "windows.toml").read_text())
    parsed, _files, _ = run(data_dir)
    new = [r for r in parsed["windows.toml"]["client_builds"] if r not in before["client_builds"]]
    assert new == [{"start": 39500, "product": "Windows 11", "channel": "39H2"}]  # E/W variants deduped


def test_adds_long_term_server_and_product_skips_annual_channel(data_dir):
    parsed, _, _ = run(data_dir)
    win = parsed["windows.toml"]
    assert win["server_builds"][-1] == {"start": 49000, "product": "Windows Server 2028", "channel": "RTM"}
    product = next(p for p in win["products"] if p["name"] == "Windows Server 2028")
    assert product["cpe"] == "windows_server_2028"
    assert "win2k28" in product["aliases"]
    assert not any("39H2" in r["product"] for r in win["server_builds"])


def test_new_product_is_matched_before_build_only_products(data_dir):
    _, files, _ = run(data_dir)
    text = files["windows.toml"]
    assert text.index('name = "Windows Server 2028"') < text.index("# Products recognised by build/NT mapping only")


def test_adds_newer_macos_only(data_dir):
    parsed, _, _ = run(data_dir)
    rows = parsed["apple.toml"]["macos"]
    assert rows[-1] == {"darwin": 39, "version": "40", "codename": "Future Peak"}
    assert sum(r["codename"] == "Mojave" for r in rows) <= 1  # history isn't backfilled by the script
    assert sum(r["codename"] == "Tahoe" for r in rows) == 1


def test_adds_newer_codenames_only(data_dir):
    parsed, _, _ = run(data_dir)
    distros = {d["id"]: d for d in parsed["linux.toml"]["distros"]}
    assert distros["ubuntu"]["codenames"]["40.04"] == "futurefox"
    assert "4.10" not in distros["ubuntu"]["codenames"]
    assert distros["debian"]["codenames"]["40"] == "futuredeb"
    assert "" not in distros["debian"]["codenames"]


def test_keeps_existing_rows_comments_and_bumps_date(data_dir):
    originals = {f.name: f.read_text() for f in data_dir.glob("*.toml")}
    parsed, files, _ = run(data_dir)
    for name, text in files.items():
        old = tomllib.loads(originals[name])
        assert parsed[name]["meta"]["generated_at"] == "2099-01-02"
        for line in originals[name].splitlines():
            if line.startswith("#"):
                assert line in text  # comments preserved
        for key in ("client_builds", "server_builds", "products", "macos"):
            for row in old.get(key, []):
                assert row in parsed[name][key]


def test_adds_new_huawei_network_firmware_only(data_dir):
    before = tomllib.loads((data_dir / "huawei.toml").read_text())["firmware"]
    parsed, files, summary = run(data_dir)
    firmware = parsed["huawei.toml"]["firmware"]
    assert set(firmware) - set(before) == {"s9999_firmware", "cloudengine_16800_firmware"}
    assert set(before) <= set(firmware)  # nothing removed
    assert firmware == sorted(firmware)
    assert "series = [" in files["huawei.toml"]
    assert "- Huawei CPE product: s9999_firmware" in summary


def test_warns_when_nvd_response_is_truncated(data_dir, tmp_path):
    cache = tmp_path / "cache"
    shutil.copytree(FIXTURES, cache)
    path = cache / "huawei-cpes.json"
    path.write_text(path.read_text().replace('"totalResults": 6', '"totalResults": 20000'))
    _, summary = update_data.update(data_dir, cache, "2099-01-02")
    assert any("WARNING" in line and "20000" in line for line in summary)


def test_summary_lists_changes(data_dir):
    _, _, summary = run(data_dir)
    text = "\n".join(summary)
    assert "39500" in text
    assert "Windows Server 2028" in text
    assert "Future Peak" in text


def test_second_run_is_a_no_op(data_dir):
    _, files, _ = run(data_dir)
    for name, text in files.items():
        (data_dir / name).write_text(text)
    _, files2, summary2 = run(data_dir)
    assert summary2 == []
    assert files2 == files


@pytest.mark.parametrize(
    ("version", "darwin"), [("27", 26), ("26", 25), ("15", 24), ("11", 20), ("10.15", 19), ("10.4", 8)]
)
def test_darwin_for_macos(version, darwin):
    assert update_data.darwin_for_macos(version) == darwin
