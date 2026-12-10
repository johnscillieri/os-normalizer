"""The sdist ships the package, data and test suite, and no agent, CI or dev-config files (issue #109).

Builds the sdist with `uv build`, so it runs only from a git checkout with uv on PATH. It skips inside
an unpacked sdist, where packagers run the rest of the suite. CI also runs pytest from the unpacked
sdist (the `sdist` job in .github/workflows/ci.yml).
"""

import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

pytestmark = pytest.mark.skipif(
    not (ROOT / ".git").exists() or shutil.which("uv") is None,
    reason="builds the sdist from a git checkout with uv",
)

# Files that exist only to develop the repository, never in the sdist.
REPO_ONLY = {
    ".github/workflows/ci.yml",
    ".github/workflows/release.yml",
    ".github/workflows/update-data.yml",
    ".python-version",
    "AGENTS.md",
    "CLAUDE.md",
    "RELEASING.md",
    "noxfile.py",
    "scripts/ci.py",
    "tests/test_ci_script.py",
    "tests/test_noxfile.py",
    "uv.lock",
}


@pytest.fixture(scope="module")
def sdist_members(tmp_path_factory) -> set[str]:
    out_dir = tmp_path_factory.mktemp("dist")
    uv = shutil.which("uv")
    assert uv is not None
    subprocess.run(  # noqa: S603 - fixed argv, builds our own sdist
        [uv, "build", "--sdist", "--out-dir", str(out_dir)],
        cwd=ROOT,
        capture_output=True,
        check=True,
        stdin=subprocess.DEVNULL,
    )
    (archive,) = out_dir.glob("*.tar.gz")
    with tarfile.open(archive) as tar:
        names = [m.name for m in tar.getmembers() if m.isfile()]
    # Strip the "<name>-<version>/" top-level directory.
    return {name.split("/", 1)[1] for name in names}


def git_files(*paths: str) -> set[str]:
    git = shutil.which("git")
    assert git is not None
    listing = subprocess.run(  # noqa: S603 - fixed argv, lists tracked files
        [git, "ls-files", "--", *paths],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return set(listing.splitlines())


def test_sdist_has_project_metadata_and_docs(sdist_members):
    assert {"PKG-INFO", "pyproject.toml", "README.md", "LICENSE", "CHANGELOG.md"} <= sdist_members


def test_sdist_has_package_and_data(sdist_members):
    package = git_files("os_normalizer")
    assert any(path.startswith("os_normalizer/data/") and path.endswith(".toml") for path in package)
    assert package <= sdist_members


def test_sdist_has_tests_and_fixtures(sdist_members):
    tests = git_files("tests") - REPO_ONLY
    assert any(path.startswith("tests/fixtures/") for path in tests)
    assert tests <= sdist_members
    # test_update_data_script.py loads the data generator from scripts/.
    assert "scripts/update_data.py" in sdist_members


def test_sdist_has_no_repo_only_files(sdist_members):
    assert not sdist_members & REPO_ONLY


def test_sdist_has_nothing_unexpected(sdist_members):
    """Everything shipped is in the include list, so no new repo file or local cache leaks in."""
    # Hatchling always adds PKG-INFO and .gitignore; an `exclude` entry can't drop .gitignore.
    always_added = {"PKG-INFO", ".gitignore"}
    shipped_files = {"pyproject.toml", "README.md", "LICENSE", "CHANGELOG.md", "scripts/update_data.py"}
    others = sdist_members - always_added - shipped_files
    assert not {path for path in others if not path.startswith(("os_normalizer/", "tests/"))}
    # Only tracked files ship, so no local caches (__pycache__, .pytest_cache) leak in.
    assert not others - git_files()
