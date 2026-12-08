"""Shared helpers for OS normalization test fixtures."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

if TYPE_CHECKING:
    from collections.abc import Sequence

    from os_normalizer.models import OSData


def safe_id(text: str) -> str:
    """Return a short, pytest-friendly identifier."""
    return text.replace(" ", "_").replace("/", "_").replace(".", "_")[:30]


def build_params(group: str, cases: Sequence[tuple[str, dict | None, object]]) -> list:
    """Create pytest parameters with stable IDs for a set of cases."""
    params: list = []
    for idx, (raw, data, expected) in enumerate(cases):
        params.append(
            pytest.param(
                raw,
                data,
                expected,
                id=f"{group}_{idx:03d}_{safe_id(raw)}",
            )
        )
    return params


def assert_osdata(result: OSData, expected: OSData) -> None:
    """Assert a complete normalization snapshot, os_key included.

    ``==`` already compares ``os_key`` (#106); the second assert keeps the key check explicit
    (#13). Every ``*_CASES`` snapshot passed here is complete: ``expected.os_key=None`` means
    the result must have no key, not that the key is unchecked (#88). Tests that check only some fields
    assert them directly (as field tuples) instead of going through this helper.
    """
    assert result == expected
    assert result.os_key == expected.os_key
