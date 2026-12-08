"""scripts/update_data.py against offline fixtures (issues #12 and #86).

The algorithm tests run against small fixed baseline tables (tests/fixtures/update_data_baseline),
not the shipped os_normalizer/data tables, so a routine data refresh can't change which upstream
releases count as new. That directory's README lists what each baseline knows. A separate smoke test
runs the updater over the shipped tables and checks only compatibility, not which releases are new.
"""

import importlib.util
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "update_data"
BASELINE = ROOT / "tests" / "fixtures" / "update_data_baseline"
PACKAGED = ROOT / "os_normalizer" / "data"
DATA_FILES = {"windows.toml", "apple.toml", "linux.toml", "huawei.toml", "vmware.toml"}

spec = importlib.util.spec_from_file_location("update_data", ROOT / "scripts" / "update_data.py")
assert spec is not None
assert spec.loader is not None
update_data = importlib.util.module_from_spec(spec)
spec.loader.exec_module(update_data)


def _copy_tables(src: Path, dest: Path) -> Path:
    dest.mkdir()
    for name in DATA_FILES:
        shutil.copy(src / name, dest / name)
    return dest


@pytest.fixture
def data_dir(tmp_path):
    """Copy the fixed baseline tables: the known-versus-new premise of every algorithm test."""
    return _copy_tables(BASELINE, tmp_path / "data")


@pytest.fixture
def packaged_dir(tmp_path):
    """Copy the shipped tables, for the compatibility smoke test only."""
    return _copy_tables(PACKAGED, tmp_path / "packaged")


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
    before = tomllib.loads((data_dir / "apple.toml").read_text())["macos"]
    parsed, _, _ = run(data_dir)
    rows = parsed["apple.toml"]["macos"]
    # Tahoe is already known and Mojave is older than the newest row: neither is added again.
    assert rows == [*before, {"darwin": 39, "version": "40", "codename": "Future Peak"}]


def test_adds_newer_codenames_only(data_dir):
    parsed, _, _ = run(data_dir)
    distros = {d["id"]: d for d in parsed["linux.toml"]["distros"]}
    # 4.10 (older) and Sid (no version) are skipped; known versions keep their order and come first.
    assert distros["ubuntu"]["codenames"] == {"22.04": "jammy", "24.04": "noble", "40.04": "futurefox"}
    assert list(distros["ubuntu"]["codenames"]) == ["22.04", "24.04", "40.04"]
    assert distros["debian"]["codenames"] == {"11": "bullseye", "12": "bookworm", "40": "futuredeb"}
    assert "codenames" not in distros["fedora"]


def test_keeps_existing_rows_comments_and_bumps_date(data_dir):
    originals = {f.name: f.read_text() for f in data_dir.glob("*.toml")}
    parsed, files, _ = run(data_dir)
    for name, text in files.items():
        old = tomllib.loads(originals[name])
        assert parsed[name]["meta"]["generated_at"] == "2099-01-02"
        for line in originals[name].splitlines():
            if line.startswith("#"):
                assert line in text  # comments preserved
        for key in ("client_builds", "server_builds", "products", "macos", "esxi_builds"):
            for row in old.get(key, []):
                assert row in parsed[name][key]


def test_adds_new_huawei_network_firmware_only(data_dir):
    before = tomllib.loads((data_dir / "huawei.toml").read_text())["firmware"]
    parsed, files, summary = run(data_dir)
    firmware = parsed["huawei.toml"]["firmware"]
    # s5700 is known; ar9999 is deprecated; rh9999_v9 has no series prefix; emui isn't firmware.
    assert set(before) == {"ar2200_firmware", "cloudengine_6800_firmware", "s5700_firmware"}
    assert firmware == sorted([*before, "s9999_firmware", "cloudengine_16800_firmware"])
    assert "series = [" in files["huawei.toml"]
    assert [line for line in summary if "Huawei" in line] == [
        "- Huawei CPE product: cloudengine_16800_firmware",
        "- Huawei CPE product: s9999_firmware",
    ]


def test_warns_when_nvd_response_is_truncated(data_dir, tmp_path):
    cache = tmp_path / "cache"
    shutil.copytree(FIXTURES, cache)
    path = cache / "huawei-cpes.json"
    path.write_text(path.read_text().replace('"totalResults": 6', '"totalResults": 20000'))
    _, summary = update_data.update(data_dir, cache, "2099-01-02")
    assert any("WARNING" in line and "20000" in line for line in summary)


def test_adds_unknown_esxi_builds_only(data_dir):
    before = tomllib.loads((data_dir / "vmware.toml").read_text())["esxi_builds"]
    parsed, files, summary = run(data_dir)
    rows = parsed["vmware.toml"]["esxi_builds"]
    assert [r["build"] for r in before] == [3620759, 20036589]
    assert rows[: len(before)] == before  # existing rows unchanged, even when upstream renamed one
    assert rows[1]["name"] == "ESXi 7.0 Update 3f"
    new = rows[len(before) :]
    # lowest build first, including one far below the newest known build (an older line's patch)
    assert [r["build"] for r in new] == [1500, 99999001, 99999002, 99999003]
    assert new[0] == {
        "build": 1500,
        "version": "6.0",
        "name": "ESXi 6.0 Express Patch 99",
        "level": "Update 9",
        "bulletin": "ESXi600-209901001",
        "date": "2099-01-01",
    }
    assert new[1] == {"build": 99999001, "version": "8.0", "name": "ESXi Arm Edition v9.0", "date": "2099-01-01"}
    assert new[2]["release"] == "Update 9z"
    assert "bulletin" not in new[2]
    assert new[3] == {"build": 99999003, "version": "9.9", "name": "ESXi 9.9.0.0100", "date": "2099-01-01"}
    assert "- ESXi build 99999002: ESXi 8.0 Update 9z (Security Only)" in summary
    assert "esxi_builds = [" in files["vmware.toml"]


def test_warns_when_esxi_list_is_truncated(data_dir, tmp_path):
    cache = tmp_path / "cache"
    shutil.copytree(FIXTURES, cache)
    path = cache / "esxiReleases.json"
    path.write_text(path.read_text().replace('"totalCount": 6', '"totalCount": 900'))
    _, summary = update_data.update(data_dir, cache, "2099-01-02")
    assert any("WARNING" in line and "900" in line for line in summary)


@pytest.mark.parametrize(
    ("name", "level", "release"),
    [
        ("ESXi 7.0 Update 3f", "VMware ESXi 7.0.0 Update 3", "Update 3f"),
        ("ESXi 6.0 U3e", "VMware ESXi 6.0.0 Update 3", "Update 3e"),
        ("ESXi 6.5 U1 (Recalled)", "VMware ESXi 6.5.0 Update 1", "Update 1"),
        ("ESXi 7.0 Update 1d (Patch 2) (Security Only)", "VMware ESXi 7.0.0 Update 1", "Update 1d"),
        ("ESXi 6.5 GA", "VMware ESXi 6.5.0 GA", "GA"),
        ("ESXi 8.0 IA", "VMware ESXi 8.0.0", "GA"),
        ("ESXi 5.0.0", "VMware ESXi 5.0.0 GA", "GA"),
        ("ESXi 8.0b", "VMware ESXi 8.0.0", "8.0b"),
        ("ESXi 6.0.0b", "VMware ESXi 6.0.0 GA", "6.0.0b"),
        ("ESXi 6.5 Patch 2", "VMware ESXi 6.5.0 Update 1", None),
        ("ESXi 5.5 October 2016 Patch", "VMware ESXi 5.5.0 Update 3", None),
        ("ESXi 7.0 for ARM Fling v1.14", "ESXi for ARM 7.0", None),
    ],
)
def test_esxi_release_from_name(name, level, release):
    minor = "7.0ARM" if "ARM" in name else ".".join(name.split()[1].split(".")[:2]).rstrip("b")
    row = update_data.esxi_build_row({"build": 1, "minorRelease": minor, "friendlyName": name, "releaseLevel": level})
    assert row.get("release") == release


def test_summary_lists_changes(data_dir):
    _, _, summary = run(data_dir)
    assert summary == EXPECTED_SUMMARY


def test_second_run_is_a_no_op(data_dir):
    _, files, _ = run(data_dir)
    for name, text in files.items():
        (data_dir / name).write_text(text)
    _, files2, summary2 = run(data_dir)
    assert summary2 == []
    assert files2 == files


def test_known_huawei_firmware_is_not_added_again(data_dir):
    """Issue #86's scenario: once a table lists cloudengine_16800_firmware, only s9999 is new."""
    path = data_dir / "huawei.toml"
    path.write_text(
        path.read_text().replace('  "s5700_firmware",\n', '  "cloudengine_16800_firmware",\n  "s5700_firmware",\n')
    )
    before = tomllib.loads(path.read_text())["firmware"]
    assert "cloudengine_16800_firmware" in before
    parsed, _, summary = run(data_dir)
    assert parsed["huawei.toml"]["firmware"] == sorted([*before, "s9999_firmware"])
    assert [line for line in summary if "Huawei" in line] == ["- Huawei CPE product: s9999_firmware"]


def test_updates_packaged_tables_compatibly(packaged_dir):
    """Run the updater over the shipped tables and check it stays compatible with them.

    Whatever is new upstream, the shipped rows, comments and
    layout survive, every file still parses, and a second run changes nothing. Which releases are
    new depends on the shipped data, so it isn't asserted here.
    """
    originals = {name: (packaged_dir / name).read_text() for name in DATA_FILES}
    files, _summary = update_data.update(packaged_dir, FIXTURES, "2099-01-02")
    assert set(files) == DATA_FILES
    for name, text in files.items():
        old, new = tomllib.loads(originals[name]), tomllib.loads(text)
        assert new["meta"]["generated_at"] == "2099-01-02"
        assert set(old) == set(new)  # no table added or dropped
        for line in originals[name].splitlines():
            if line.startswith("#"):
                assert line in text
        for key in ("client_builds", "server_builds", "products", "macos", "esxi_builds"):
            kept = old.get(key, [])
            assert [row for row in new.get(key, []) if row in kept] == kept  # all kept, same order
        assert set(old.get("firmware", [])) <= set(new.get("firmware", []))
        for old_distro, new_distro in zip(old.get("distros", []), new.get("distros", []), strict=True):
            for version, codename in old_distro.get("codenames", {}).items():
                assert new_distro["codenames"][version] == codename
        (packaged_dir / name).write_text(text)
    files2, summary2 = update_data.update(packaged_dir, FIXTURES, "2099-01-02")
    assert summary2 == []
    assert files2 == files


@pytest.mark.parametrize(
    ("version", "darwin"), [("27", 26), ("26", 25), ("15", 24), ("11", 20), ("10.15", 19), ("10.4", 8)]
)
def test_darwin_for_macos(version, darwin):
    assert update_data.darwin_for_macos(version) == darwin


def test_set_codenames_reports_a_missing_codenames_line():
    text = '[[distros]]\nid = "ubuntu"\nname = "Ubuntu"\n'
    with pytest.raises(ValueError, match="no codenames line in the 'ubuntu'"):
        update_data.set_codenames(text, "ubuntu", {"40.04": "futurefox"})


# --- main(): the command-line entry point (issue #87) ---


def _snapshot(directory: Path) -> dict[str, bytes]:
    """Every file under directory, by relative path: catches changed bytes, new files and removed files."""
    return {str(p.relative_to(directory)): p.read_bytes() for p in sorted(directory.rglob("*")) if p.is_file()}


def _argv(data_dir: Path, cache: Path = FIXTURES) -> list[str]:
    return ["--data-dir", str(data_dir), "--cache", str(cache), "--today", "2099-01-02"]


EXPECTED_SUMMARY = [
    "- Windows client build 39500: Windows 11 39H2",
    "- Windows Server build 49000: Windows Server 2028",
    "- Windows product: Windows Server 2028",
    "- macOS 40 Future Peak (Darwin 39)",
    "- Ubuntu 40.04: futurefox",
    "- Debian 40: futuredeb",
    "- Huawei CPE product: cloudengine_16800_firmware",
    "- Huawei CPE product: s9999_firmware",
    "- ESXi build 1500: ESXi 6.0 Express Patch 99",
    "- ESXi build 99999001: ESXi Arm Edition v9.0",
    "- ESXi build 99999002: ESXi 8.0 Update 9z (Security Only)",
    "- ESXi build 99999003: ESXi 9.9.0.0100",
]


def test_main_dry_run_reports_changes_and_writes_nothing(data_dir, capsys):
    before = _snapshot(data_dir)
    assert update_data.main([*_argv(data_dir), "--dry-run"]) == 0
    assert _snapshot(data_dir) == before  # same file names, same bytes, nothing added or removed
    assert capsys.readouterr().out.splitlines() == ["## Release data refresh", "", *EXPECTED_SUMMARY]


def test_main_writes_updated_tables(data_dir, capsys):
    before = _snapshot(data_dir)
    expected, _ = update_data.update(data_dir, FIXTURES, "2099-01-02")
    assert update_data.main(_argv(data_dir)) == 0
    after = _snapshot(data_dir)
    assert set(after) == set(before) == DATA_FILES  # files rewritten in place, none added
    for name in DATA_FILES:
        text = after[name].decode("utf-8")
        assert text == expected[name]
        assert text.encode("utf-8") != before[name]  # every table at least gets a new generated_at
        assert tomllib.loads(text)["meta"]["generated_at"] == "2099-01-02"
    assert capsys.readouterr().out.splitlines() == ["## Release data refresh", "", *EXPECTED_SUMMARY]


def test_main_second_run_reports_no_new_releases(data_dir, capsys):
    assert update_data.main(_argv(data_dir)) == 0
    written = _snapshot(data_dir)
    capsys.readouterr()
    assert update_data.main(_argv(data_dir)) == 0
    assert _snapshot(data_dir) == written
    assert capsys.readouterr().out.splitlines() == [
        "## Release data refresh",
        "",
        "No new releases found; generated_at updated.",
    ]


def test_main_fails_before_writing_when_a_late_input_is_malformed(data_dir, tmp_path, capsys):
    """ESXi is the last source read, so every other table's new text exists when it fails."""
    cache = tmp_path / "cache"
    shutil.copytree(FIXTURES, cache)
    (cache / "esxiReleases.json").write_text('{"data": {"esxiReleases": [', encoding="utf-8")
    before = _snapshot(data_dir)
    with pytest.raises(json.JSONDecodeError):
        update_data.main(_argv(data_dir, cache))
    assert _snapshot(data_dir) == before
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize(("corrupt", "status"), [(False, 0), (True, 1)])
def test_script_exit_status(data_dir, tmp_path, corrupt, status):
    """Run the script as a process: success exits 0; a malformed input exits non-zero and writes nothing."""
    cache = tmp_path / "cache"
    shutil.copytree(FIXTURES, cache)
    if corrupt:
        (cache / "esxiReleases.json").write_text("not json", encoding="utf-8")
    before = _snapshot(data_dir)
    result = subprocess.run(  # noqa: S603 - fixed argv: this interpreter and our own script
        [sys.executable, str(ROOT / "scripts" / "update_data.py"), *_argv(data_dir, cache), "--dry-run"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == status, result.stderr
    assert _snapshot(data_dir) == before
    if corrupt:
        assert "JSONDecodeError" in result.stderr
    else:
        assert result.stdout.startswith("## Release data refresh\n")
