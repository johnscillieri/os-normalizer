"""Windows build-range invariants and lookup boundaries (issue #91).

Packaged build ranges must not overlap: lookup takes the first range containing a build, so
an overlap would silently give the overlapped builds to the lower-starting range. Boundary
behavior is tested against controlled tables so new release data can't invalidate it.
"""

import dataclasses
from itertools import pairwise

import pytest

from os_normalizer import _datastore as datastore
from os_normalizer import normalize_os

Build = tuple[int, int, str, str]


def range_problems(builds: list[Build]) -> list[str]:
    """Return why ``builds`` (sorted by start, as the loader returns them) isn't a set of disjoint ranges."""
    problems = [f"{b} ends before it starts" for b in builds if b[1] < b[0]]
    for prev, cur in pairwise(builds):
        if cur[0] == prev[0]:
            problems.append(f"duplicate start {cur[0]}: {prev} and {cur}")
        elif cur[0] <= prev[1]:
            problems.append(f"{prev} overlaps {cur}")
    return problems


@pytest.mark.parametrize(
    ("builds", "expected"),
    [
        ([(100, 110, "A", "x"), (111, 115, "B", "y")], []),  # adjacent is fine
        ([(100, 110, "A", "x"), (120, 130, "B", "y")], []),  # gap is fine
        ([(100, 110, "A", "x"), (105, 115, "B", "y")], ["overlaps"]),
        ([(100, 110, "A", "x"), (110, 115, "B", "y")], ["overlaps"]),  # shared boundary build
        ([(100, 100, "A", "x"), (100, 100, "B", "y")], ["duplicate start 100"]),
        ([(100, 90, "A", "x")], ["ends before it starts"]),
    ],
)
def test_range_problems_detects_invalid_tables(builds, expected):
    problems = range_problems(builds)
    assert len(problems) == len(expected)
    for problem, fragment in zip(problems, expected, strict=True):
        assert fragment in problem


@pytest.mark.parametrize("table", ["windows_client_builds", "windows_server_builds"])
def test_packaged_build_ranges_are_disjoint(table):
    assert range_problems(getattr(datastore.tables(), table)) == []


# Controlled tables: two adjacent ranges, a gap, then a third range. Client builds stay below
# windows11_min_build (22000) so a gap isn't inferred as Windows 11.
CLIENT = [
    (20000, 20009, "Windows 10", "AA"),
    (20010, 20019, "Windows 10", "BB"),
    (20030, 20039, "Windows 10", "CC"),
]
SERVER = [
    (30000, 30009, "Windows Server 2022", "S1"),
    (30010, 30019, "Windows Server 2025", "S2"),
    (30030, 30039, "Windows Server 2025", "S3"),
]


@pytest.fixture
def controlled_tables(monkeypatch):
    t = dataclasses.replace(datastore.tables(), windows_client_builds=CLIENT, windows_server_builds=SERVER)
    assert range_problems(CLIENT) == []
    assert range_problems(SERVER) == []
    monkeypatch.setattr(datastore, "tables", lambda: t)


@pytest.mark.usefixtures("controlled_tables")
@pytest.mark.parametrize(
    ("build", "channel"),
    [
        (19999, None),  # before the first range
        (20000, "AA"),  # start
        (20009, "AA"),  # end
        (20010, "BB"),  # adjacent range's start
        (20019, "BB"),  # end, followed by the gap
        (20020, None),  # gap start
        (20029, None),  # gap end
        (20030, "CC"),
        (20039, "CC"),
        (20040, None),  # after the last range
    ],
)
def test_client_build_range_boundaries(build, channel):
    r = normalize_os(f"Windows build {build}")
    assert r.version_build == str(build)
    assert r.kernel_version == channel
    if channel is None:
        assert r.product == "Windows"
        assert r.os_key == f"cpe:2.3:o:microsoft:windows:{build}:*:*:*:*:*:*:*"
    else:
        assert r.product == "Windows 10"
        assert r.os_key.split(":")[4] == f"windows_10_{channel.lower()}"
        assert "inferred" not in r.evidence


@pytest.mark.usefixtures("controlled_tables")
@pytest.mark.parametrize(
    ("build", "product", "channel"),
    [
        (29999, "Windows", None),
        (30000, "Windows Server 2022", "S1"),
        (30009, "Windows Server 2022", "S1"),
        (30010, "Windows Server 2025", "S2"),
        (30019, "Windows Server 2025", "S2"),
        (30020, "Windows", None),  # gap
        (30029, "Windows", None),
        (30030, "Windows Server 2025", "S3"),
        (30039, "Windows Server 2025", "S3"),
    ],
)
def test_server_build_range_boundaries(build, product, channel):
    r = normalize_os(f"Windows Server build {build}")
    assert r.product == product
    assert r.kernel_version == channel
    assert "inferred" not in r.evidence


@pytest.mark.usefixtures("controlled_tables")
def test_server_build_past_last_range_is_inferred():
    r = normalize_os("Windows Server build 30040")
    assert r.product == "Windows Server 2025"
    assert r.kernel_version is None
    assert "newer than the newest known server build (30039)" in r.evidence["inferred"]["product"]


@pytest.mark.usefixtures("controlled_tables")
@pytest.mark.parametrize("build", [30000, 30010, 30039])
def test_client_lookup_ignores_server_ranges(build):
    r = normalize_os(f"Windows build {build}")
    assert not r.product.startswith("Windows Server")
    assert r.kernel_version is None


# Real boundaries from the audit, independent of the controlled tables.
@pytest.mark.parametrize(
    ("banner", "product", "channel", "inferred"),
    [
        ("Windows build 25999", "Windows 11", "23H2", False),  # end of the 23H2 range
        ("Windows build 26000", "Windows 11", None, True),  # gap before 24H2
        ("Windows build 26099", "Windows 11", None, True),
        ("Windows build 26100", "Windows 11", "24H2", False),
        ("Windows build 26199", "Windows 11", "24H2", False),  # 24H2/25H2 transition
        ("Windows build 26200", "Windows 11", "25H2", False),
        ("Windows Server build 26199", "Windows Server 2025", "24H2", False),
        ("Windows Server build 26200", "Windows Server 2025", None, True),
    ],
)
def test_packaged_build_boundaries(banner, product, channel, inferred):
    r = normalize_os(banner)
    assert r.product == product
    assert r.kernel_version == channel
    assert ("inferred" in r.evidence) is inferred
