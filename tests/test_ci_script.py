"""scripts/ci.py: CI matrix from the noxfile and the interpreter build check (issue #97)."""

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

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
