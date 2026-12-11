"""The README's "What each platform puts in each field" table matches the parsers (issue #193).

Each row gives an example input and the value of each column's field; an en dash means ``None`` and
``version_*`` is ``major[.minor[.patch]]``. A parser change that moves a value to another field
fails here until the table, and so the documentation, is updated.
"""

import re
from pathlib import Path

import pytest

from os_normalizer import normalize_os

README = Path(__file__).resolve().parent.parent / "README.md"
HEADING = "#### What each platform puts in each field"
NONE = "\u2013"  # the en dash the table uses for None


def _rows() -> tuple[list[str], list[list[str]]]:
    text = README.read_text(encoding="utf-8")
    section = text[text.index(HEADING) :].splitlines()
    first = next(i for i, line in enumerate(section) if line.startswith("|"))
    table = []
    for line in section[first:]:
        if not line.startswith("|"):
            break
        table.append([cell.strip() for cell in line.strip("|").split(" | ")])
    header, _rule, *body = table
    return [cell.strip("`") for cell in header], body


HEADER, ROWS = _rows()


def _value(cell: str) -> str | None:
    return None if cell == NONE else cell.strip("`")


def _version(r) -> str | None:
    parts = [r.version_major, r.version_minor, r.version_patch]
    known = [str(part) for part in parts if part is not None]
    return ".".join(known) or None


def test_table_has_the_documented_columns():
    assert HEADER == [
        "Example",
        "product",
        "version_*",
        "version_build",
        "release",
        "channel",
        "codename",
        "kernel_name",
        "kernel_version",
        "hw_model",
        "build_id",
    ]
    assert len(ROWS) >= 20


@pytest.mark.parametrize("row", ROWS, ids=[re.sub(r"\W+", "_", row[0])[:40] for row in ROWS])
def test_row_matches_parser_output(row):
    r = normalize_os(row[0].strip("`"))
    for field, cell in zip(HEADER[1:], row[1:], strict=True):
        actual = _version(r) if field == "version_*" else getattr(r, field)
        assert actual == _value(cell), field
