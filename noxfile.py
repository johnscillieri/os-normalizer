"""Nox sessions: run the test suite on every supported Python version, and type-check with ty."""

from pathlib import Path

import nox

# A trailing "t" selects the free-threaded (no-GIL) build; every other entry is the regular build.
PYTHON_VERSIONS = ["3.11", "3.12", "3.13", "3.14", "3.14t", "3.15", "3.15t"]

# Run as `python -c INTERPRETER_CHECK <X.Y> <gil|free-threaded>`. Exits non-zero unless the running
# interpreter is that version and build, with the GIL in the matching state at runtime.
INTERPRETER_CHECK = """
import sys
import sysconfig

expected_version, expected_build = sys.argv[1:3]
version = f"{sys.version_info.major}.{sys.version_info.minor}"
free_threaded_build = bool(sysconfig.get_config_var("Py_GIL_DISABLED"))
gil_enabled = getattr(sys, "_is_gil_enabled", lambda: True)()
build = "free-threaded" if free_threaded_build else "gil"
print(f"{sys.executable}: Python {sys.version.split()[0]}, {build} build, GIL enabled: {gil_enabled}")
if version != expected_version or build != expected_build or gil_enabled != (build == "gil"):
    sys.exit(f"Expected Python {expected_version} ({expected_build} build, GIL enabled: {expected_build == 'gil'})")
"""


def expected_interpreter(python: str) -> tuple[str, str]:
    """Return the (X.Y version, build) a session's python entry should run."""
    if python.endswith("t"):
        return python.removesuffix("t"), "free-threaded"
    return python, "gil"


def uv_python_request(python: str) -> str:
    """Return the uv interpreter request for a session's python entry.

    A bare "3.14" lets uv pick a free-threaded build when it is the newest installed 3.14, so
    regular builds are requested explicitly as "X.Y+gil".
    """
    version, build = expected_interpreter(python)
    return f"{version}t" if build == "free-threaded" else f"{version}+gil"


# nox creates its venvs with `uv venv -p <entry>`, and nox can't pass "X.Y+gil" through (it hands
# the entry to `uv python install`, which rejects it). So nox only names the sessions here
# (venv_backend="none"), and `uv run --python` picks the interpreter and builds a per-session
# environment. uv downloads a missing interpreter, or fails the session if it can't.
def make_tests_session(python: str) -> None:
    """Register the `tests-<python>` session."""

    @nox.session(name=f"tests-{python}", venv_backend="none", tags=["tests"])
    def tests(session: nox.Session) -> None:
        """Check the session's interpreter, then run the test suite with pytest."""
        version, build = expected_interpreter(python)
        # Drop VIRTUAL_ENV (set by `uv run nox`) so uv targets the session's own environment.
        env = {"UV_PROJECT_ENVIRONMENT": str(Path(".nox") / f"tests-{python}"), "VIRTUAL_ENV": None}
        uv_run = ["uv", "run", "--locked", "--python", uv_python_request(python)]
        session.run(*uv_run, "python", "-c", INTERPRETER_CHECK, version, build, env=env)
        session.run(*uv_run, "pytest", "-q", *session.posargs, env=env)


for _python in PYTHON_VERSIONS:
    make_tests_session(_python)


@nox.session(name="typecheck", venv_backend="none")
def typecheck(session: nox.Session) -> None:
    """Type-check the package, tests and scripts with ty (settings in pyproject.toml)."""
    session.run("uv", "run", "--locked", "ty", "check", *session.posargs)
