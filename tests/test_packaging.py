"""The built wheel and sdist ship the py.typed marker, the data files (issue #108) and the right metadata (#110)."""

import shutil
import subprocess
import tarfile
import tomllib
import zipfile
from email.message import Message
from email.parser import Parser
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "os_normalizer"

# Files the package needs at run time that aren't Python modules: the PEP 561 marker, so type
# checkers read the package's annotations, and the release lookup data.
REQUIRED = [
    "os_normalizer/py.typed",
    *sorted(f"os_normalizer/data/{path.name}" for path in (PACKAGE / "data").glob("*.toml")),
]


# Building the package is a repository check (issue #112): it needs uv and the git checkout, which a
# downstream packager running the suite from the unpacked sdist doesn't have. There the build tests
# skip and test_required_files_exist_in_source still runs; CI runs them from the checkout, and the
# `sdist` job runs the sdist's suite with uv off PATH to prove the rest needs only pytest.
requires_build = pytest.mark.skipif(
    not (ROOT / ".git").exists() or shutil.which("uv") is None,
    reason="builds the package from a git checkout with uv",
)


@pytest.fixture(scope="module")
def dist(tmp_path_factory) -> Path:
    """Build the sdist, then the wheel from it (as `uv build` does), into a temporary directory."""
    uv = shutil.which("uv")
    assert uv, "uv is needed to build the package"
    out = tmp_path_factory.mktemp("dist")
    subprocess.run(  # noqa: S603 - fixed arguments, uv from PATH
        [uv, "build", "--quiet", "--out-dir", str(out), str(ROOT)], check=True, capture_output=True
    )
    return out


def test_required_files_exist_in_source():
    assert (PACKAGE / "py.typed").is_file()
    assert len(REQUIRED) > 1, "expected data/*.toml files"


@requires_build
def test_wheel_contains_marker_and_data(dist):
    (wheel,) = dist.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
    assert [name for name in REQUIRED if name not in names] == []


@requires_build
def test_sdist_contains_marker_and_data(dist):
    (sdist,) = dist.glob("*.tar.gz")
    with tarfile.open(sdist) as archive:
        # Members are "<name>-<version>/os_normalizer/...": drop the top-level directory.
        names = {member.name.split("/", 1)[1] for member in archive.getmembers() if "/" in member.name}
    assert [name for name in REQUIRED if name not in names] == []


def _metadata(dist: Path) -> tuple[Message, Message]:
    """Return the wheel's METADATA and the sdist's PKG-INFO, parsed."""
    (wheel,) = dist.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        (name,) = [n for n in archive.namelist() if n.endswith(".dist-info/METADATA")]
        wheel_meta = archive.read(name).decode()
    (sdist,) = dist.glob("*.tar.gz")
    with tarfile.open(sdist) as archive:
        (member,) = [m for m in archive.getmembers() if m.name.count("/") == 1 and m.name.endswith("/PKG-INFO")]
        extracted = archive.extractfile(member)
        assert extracted is not None
        sdist_meta = extracted.read().decode()
    return Parser().parsestr(wheel_meta), Parser().parsestr(sdist_meta)


@requires_build
def test_built_metadata(dist):
    # Issue #110: SPDX license with its file, current classifiers, changelog URL, no runtime deps.
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    for meta in _metadata(dist):
        assert meta["Name"] == "os-normalizer"
        assert meta["Version"] == project["version"]
        assert meta["Requires-Python"] == ">=3.11"
        assert meta["License-Expression"] == "MIT"
        assert meta.get_all("License-File") == ["LICENSE"]
        assert meta.get_all("Requires-Dist") is None
        classifiers = meta.get_all("Classifier") or []
        assert not [c for c in classifiers if c.startswith("License ::")], "PEP 639: the license is an SPDX expression"
        for version in ("3.11", "3.12", "3.13", "3.14", "3.15"):
            assert f"Programming Language :: Python :: {version}" in classifiers
        assert any(c.startswith("Programming Language :: Python :: Free Threading :: ") for c in classifiers)
        assert "Typing :: Typed" in classifiers
        urls = dict(url.split(", ", 1) for url in meta.get_all("Project-URL") or [])
        assert urls["Changelog"] == "https://github.com/johnscillieri/os-normalizer/blob/main/CHANGELOG.md"
        assert "CPE" in meta["Summary"]


@requires_build
def test_built_archives_ship_the_license(dist):
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    (wheel,) = dist.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        (name,) = [n for n in archive.namelist() if n.endswith(".dist-info/licenses/LICENSE")]
        assert archive.read(name).decode() == license_text
    (sdist,) = dist.glob("*.tar.gz")
    with tarfile.open(sdist) as archive:
        (member,) = [m for m in archive.getmembers() if m.name.count("/") == 1 and m.name.endswith("/LICENSE")]
        extracted = archive.extractfile(member)
        assert extracted is not None
        assert extracted.read().decode() == license_text
