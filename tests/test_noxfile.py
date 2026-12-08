"""The nox matrix covers every supported runtime, and its interpreter check catches a wrong build."""

import subprocess
import sys
import sysconfig

import pytest

import noxfile


def test_matrix_includes_regular_and_free_threaded_315():
    assert "3.15" in noxfile.PYTHON_VERSIONS
    assert "3.15t" in noxfile.PYTHON_VERSIONS


def test_matrix_keeps_existing_versions():
    for version in ["3.11", "3.12", "3.13", "3.14", "3.14t"]:
        assert version in noxfile.PYTHON_VERSIONS


def test_each_version_has_a_tests_session():
    names = set(noxfile.nox.registry.get())
    for version in noxfile.PYTHON_VERSIONS:
        assert f"tests-{version}" in names


@pytest.mark.parametrize(
    ("python", "request_"),
    [
        # Regular builds must be requested as "+gil": a bare "3.14" can resolve to 3.14t.
        ("3.11", "3.11+gil"),
        ("3.14", "3.14+gil"),
        ("3.15", "3.15+gil"),
        ("3.14t", "3.14t"),
        ("3.15t", "3.15t"),
    ],
)
def test_uv_python_request(python, request_):
    assert noxfile.uv_python_request(python) == request_


@pytest.mark.parametrize(
    ("python", "expected"),
    [
        ("3.11", ("3.11", "gil")),
        ("3.15", ("3.15", "gil")),
        ("3.14t", ("3.14", "free-threaded")),
        ("3.15t", ("3.15", "free-threaded")),
    ],
)
def test_expected_interpreter(python, expected):
    assert noxfile.expected_interpreter(python) == expected


def run_check(version: str, build: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(  # noqa: S603 - fixed argv: this interpreter and the check script
        [sys.executable, "-c", noxfile.INTERPRETER_CHECK, version, build],
        capture_output=True,
        text=True,
        check=False,
    )


CURRENT_VERSION = f"{sys.version_info.major}.{sys.version_info.minor}"
CURRENT_BUILD = "free-threaded" if sysconfig.get_config_var("Py_GIL_DISABLED") else "gil"
OTHER_BUILD = "gil" if CURRENT_BUILD == "free-threaded" else "free-threaded"


def test_interpreter_check_accepts_matching_interpreter():
    result = run_check(CURRENT_VERSION, CURRENT_BUILD)
    assert result.returncode == 0, result.stderr


def test_interpreter_check_rejects_other_build():
    result = run_check(CURRENT_VERSION, OTHER_BUILD)
    assert result.returncode != 0
    assert f"Expected Python {CURRENT_VERSION} ({OTHER_BUILD} build" in result.stderr


def test_interpreter_check_rejects_other_version():
    result = run_check("2.7", CURRENT_BUILD)
    assert result.returncode != 0
    assert "Expected Python 2.7" in result.stderr


def test_typecheck_session_is_not_a_tests_session():
    # CI builds its pytest matrix from sessions tagged "tests"; the ty session must stay out of it.
    session = noxfile.nox.registry.get()["typecheck"]
    assert "tests" not in session.tags
