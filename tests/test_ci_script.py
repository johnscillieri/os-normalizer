"""scripts/ci.py: CI matrix, interpreter build check (issue #97), release tag and installed-wheel checks (#112)."""

import importlib.util
import json
import subprocess
import sys
import tomllib
from importlib import metadata
from pathlib import Path

import pytest

import os_normalizer
from os_normalizer import normalize_os

ROOT = Path(__file__).resolve().parent.parent

spec = importlib.util.spec_from_file_location("ci", ROOT / "scripts" / "ci.py")
assert spec is not None
assert spec.loader is not None
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)


@pytest.mark.parametrize(
    ("request_spec", "expected"),
    [
        ("3.11", ("3.11", "GIL")),
        ("3.14t", ("3.14", "free-threaded")),
        ("3.15+gil", ("3.15", "GIL")),
        ("3.15+freethreaded", ("3.15", "free-threaded")),
    ],
)
def test_parse_spec(request_spec, expected):
    assert ci.parse_spec(request_spec) == expected


@pytest.mark.parametrize("request_spec", ["3", "pypy3.11", "3.14x", ">=3.11", ""])
def test_parse_spec_rejects_unknown_requests(request_spec):
    with pytest.raises(ValueError, match="unsupported interpreter request"):
        ci.parse_spec(request_spec)


def test_build_matrix_keeps_only_tests_sessions():
    sessions = [
        {"session": "tests-3.13", "name": "tests", "python": "3.13"},
        {"session": "tests-3.14t", "name": "tests", "python": "3.14t"},
        {"session": "tests-3.15+gil", "name": "tests", "python": "3.15+gil"},
        {"session": "lint", "name": "lint", "python": None},
    ]
    assert ci.build_matrix(sessions) == {
        "include": [
            {"python": "3.13", "build": "GIL", "uv_install": "3.13", "uv_python": "3.13+gil"},
            {"python": "3.14t", "build": "free-threaded", "uv_install": "3.14t", "uv_python": "3.14t"},
            {"python": "3.15+gil", "build": "GIL", "uv_install": "3.15", "uv_python": "3.15+gil"},
        ]
    }


def test_build_matrix_reads_per_interpreter_tagged_sessions():
    """The noxfile style from #95: one `tests-<python>` session per interpreter, python null."""
    sessions = [
        {"session": "tests-3.15", "name": "tests-3.15", "python": None, "tags": ["tests"]},
        {"session": "tests-3.15t", "name": "tests-3.15t", "python": None, "tags": ["tests"]},
        {"session": "tests-extra", "name": "docs", "python": None, "tags": ["tests"]},
        {"session": "lint", "name": "lint", "python": None, "tags": []},
    ]
    assert ci.build_matrix(sessions) == {
        "include": [
            {"python": "3.15", "build": "GIL", "uv_install": "3.15", "uv_python": "3.15+gil"},
            {"python": "3.15t", "build": "free-threaded", "uv_install": "3.15t", "uv_python": "3.15t"},
        ]
    }


def test_build_matrix_fails_when_no_tests_sessions():
    with pytest.raises(ValueError, match="no nox 'tests' sessions"):
        ci.build_matrix([{"session": "lint", "name": "lint", "python": None}])


def test_matrix_from_real_noxfile():
    """Every interpreter in noxfile.py must be one the CI matrix and build check understand."""
    listing = subprocess.run(  # noqa: S603 - fixed argv, runs our own nox
        [sys.executable, "-m", "nox", "-l", "--json"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    matrix = ci.build_matrix(json.loads(listing))
    pythons = [entry["python"] for entry in matrix["include"]]
    assert len(pythons) == len(set(pythons))
    builds = {entry["build"] for entry in matrix["include"]}
    assert builds == {"GIL", "free-threaded"}, "the matrix must cover both GIL and free-threaded builds"
    assert {"3.15", "3.15t"} <= set(pythons), "AGENTS.md requires 3.15 with and without the GIL"


@pytest.mark.parametrize(
    ("request_spec", "actual", "problems"),
    [
        ("3.14t", ("3.14", "free-threaded"), []),
        ("3.15+gil", ("3.15", "GIL"), []),
        ("3.14t", ("3.14", "GIL"), ["GIL build != requested free-threaded build"]),
        ("3.15+gil", ("3.15", "free-threaded"), ["free-threaded build != requested GIL build"]),
        ("3.13", ("3.12", "GIL"), ["version 3.12 != requested 3.13"]),
    ],
)
def test_check_interpreter(request_spec, actual, problems):
    assert ci.check_interpreter(request_spec, actual) == problems


def test_check_interpreter_accepts_running_interpreter():
    version, build = ci.running_interpreter()
    request_spec = f"{version}t" if build == "free-threaded" else f"{version}+gil"
    assert ci.main(["check-interpreter", request_spec]) == 0


def test_check_interpreter_cli_fails_on_wrong_build(capsys):
    version, build = ci.running_interpreter()
    wrong = f"{version}+gil" if build == "free-threaded" else f"{version}t"
    assert ci.main(["check-interpreter", wrong]) == 1
    assert "build != requested" in capsys.readouterr().err


# ---------------------------------------------------------------- check-tag and smoke-installed (#112)


def _pyproject(tmp_path: Path, version: str) -> Path:
    path = tmp_path / "pyproject.toml"
    path.write_text(f'[project]\nname = "os-normalizer"\nversion = "{version}"\n', encoding="utf-8")
    return path


@pytest.mark.parametrize("tag", ["v0.10.0", "refs/tags/v0.10.0"])
def test_check_tag_accepts_the_project_version(tmp_path, tag):
    assert ci.check_tag(tag, _pyproject(tmp_path, "0.10.0")) == []


@pytest.mark.parametrize("tag", ["v0.10.1", "0.10.0", "v0.10", "refs/heads/v0.10.0", "v0.10.0rc1"])
def test_check_tag_rejects_other_tags(tmp_path, tag):
    (problem,) = ci.check_tag(tag, _pyproject(tmp_path, "0.10.0"))
    assert "'0.10.0'" in problem


def test_check_tag_reads_the_real_pyproject():
    version = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"]
    assert ci.check_tag(f"v{version}") == []
    assert ci.main(["check-tag", f"v{version}"]) == 0
    assert ci.main(["check-tag", "v0.0.0-nope"]) == 1


def test_smoke_installed_passes_for_the_running_package(tmp_path):
    version = metadata.version("os-normalizer")
    assert ci.smoke_installed(version, forbid_prefix=tmp_path) == []


def test_smoke_installed_reports_checkout_import_and_wrong_version(capsys):
    checkout = ROOT
    assert ci.main(["smoke-installed", "0.0.0", "--forbid-prefix", str(checkout)]) == 1
    err = capsys.readouterr().err
    assert "imported from the checkout" in err
    assert "installed version" in err


def test_smoke_cases_match_the_package():
    for text, expected in ci.SMOKE_CASES.items():
        assert normalize_os(text).os_key == expected
    assert set(os_normalizer.__all__) == ci.PUBLIC_API
    assert {p.name for p in (Path(os_normalizer.__file__).parent / "data").glob("*.toml")} == ci.DATA_FILES
