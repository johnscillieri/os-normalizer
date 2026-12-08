"""Helpers for the GitHub Actions CI workflow (.github/workflows/ci.yml).

Two subcommands:

``matrix``
    Read ``nox -l --json`` from stdin and print the GitHub Actions matrix for the ``tests``
    session, so the noxfile stays the single list of supported interpreters. Each entry has the
    interpreter as the noxfile spells it (``python``), its build (``GIL`` or ``free-threaded``)
    what to install (``uv_install``, e.g. ``3.14``) and a strict uv request that only matches
    that build (``uv_python``, e.g. ``3.14+gil``).

``check-interpreter SPEC``
    Confirm the running interpreter matches the uv/nox request ``SPEC`` (for example ``3.14t``
    or ``3.15+gil``): same major.minor, and free-threaded exactly when ``SPEC`` asks for it.
    Exits non-zero on a mismatch so CI never silently tests the wrong build.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import sysconfig

GIL = "GIL"
FREE_THREADED = "free-threaded"

_SPEC_RE = re.compile(r"^(?P<version>\d+\.\d+)(?P<variant>t|\+gil|\+freethreaded)?$")


def parse_spec(spec: str) -> tuple[str, str]:
    """Split an interpreter request such as ``3.14t`` into ``("3.14", "free-threaded")``."""
    match = _SPEC_RE.match(spec.strip())
    if match is None:
        msg = f"unsupported interpreter request {spec!r}; expected e.g. 3.13, 3.14t or 3.15+gil"
        raise ValueError(msg)
    build = FREE_THREADED if match["variant"] in {"t", "+freethreaded"} else GIL
    return match["version"], build


def uv_install(version: str, build: str) -> str:
    """Return the ``uv python install`` request for a build, e.g. ``3.14`` or ``3.14t``.

    uv has no download matching ``3.14+gil``, so install the plain version (the GIL build).
    """
    return f"{version}t" if build == FREE_THREADED else version


def uv_request(version: str, build: str) -> str:
    """Return the strict uv run request for a build, e.g. ``3.14+gil`` or ``3.14t``.

    A bare ``3.14`` can resolve to an installed free-threaded build, so GIL builds say ``+gil``.
    """
    return f"{version}t" if build == FREE_THREADED else f"{version}+gil"


def session_python(entry: dict, session_name: str = "tests") -> str | None:
    """Return the interpreter a ``nox -l --json`` entry tests, or None if it isn't a tests session.

    Handles both noxfile styles: one parametrized ``tests`` session with ``python`` set, and one
    session per interpreter named ``tests-<python>``, tagged ``tests``, with ``python`` null.
    """
    name = entry.get("name", "")
    if name != session_name and session_name not in (entry.get("tags") or []):
        return None
    if entry.get("python"):
        return entry["python"]
    prefix = f"{session_name}-"
    return name.removeprefix(prefix) if name.startswith(prefix) else None


def build_matrix(sessions: list[dict], session_name: str = "tests") -> dict[str, list[dict[str, str]]]:
    """Turn ``nox -l --json`` output into a GitHub Actions ``strategy.matrix`` value."""
    include = []
    for entry in sessions:
        python = session_python(entry, session_name)
        if python is None:
            continue
        version, build = parse_spec(python)
        include.append(
            {
                "python": python,
                "build": build,
                "uv_install": uv_install(version, build),
                "uv_python": uv_request(version, build),
            }
        )
    if not include:
        msg = f"no nox {session_name!r} sessions with a python version"
        raise ValueError(msg)
    return {"include": include}


def running_interpreter() -> tuple[str, str]:
    """Return the running interpreter's major.minor and build."""
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    build = FREE_THREADED if sysconfig.get_config_var("Py_GIL_DISABLED") else GIL
    return version, build


def check_interpreter(spec: str, actual: tuple[str, str] | None = None) -> list[str]:
    """Return the ways the running (or given) interpreter differs from ``spec``; empty if none."""
    expected_version, expected_build = parse_spec(spec)
    actual_version, actual_build = actual if actual is not None else running_interpreter()
    problems = []
    if actual_version != expected_version:
        problems.append(f"version {actual_version} != requested {expected_version}")
    if actual_build != expected_build:
        problems.append(f"{actual_build} build != requested {expected_build} build")
    return problems


def main(argv: list[str] | None = None) -> int:
    """Run the CLI."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("matrix", help="print the tests matrix from `nox -l --json` on stdin")
    check = sub.add_parser("check-interpreter", help="verify the running interpreter matches SPEC")
    check.add_argument("spec")
    args = parser.parse_args(argv)

    if args.command == "matrix":
        print(json.dumps(build_matrix(json.load(sys.stdin))))
        return 0

    _, build = running_interpreter()
    print(f"requested: {args.spec}")
    print(f"running:   Python {sys.version} ({build} build) at {sys.executable}")
    problems = check_interpreter(args.spec)
    for problem in problems:
        print(f"error: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
