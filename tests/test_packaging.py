"""The built wheel and sdist ship the py.typed marker and the data files (issue #108)."""

import shutil
import subprocess
import tarfile
import zipfile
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


def test_wheel_contains_marker_and_data(dist):
    (wheel,) = dist.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
    assert [name for name in REQUIRED if name not in names] == []


def test_sdist_contains_marker_and_data(dist):
    (sdist,) = dist.glob("*.tar.gz")
    with tarfile.open(sdist) as archive:
        # Members are "<name>-<version>/os_normalizer/...": drop the top-level directory.
        names = {member.name.split("/", 1)[1] for member in archive.getmembers() if "/" in member.name}
    assert [name for name in REQUIRED if name not in names] == []
