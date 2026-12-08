"""Unit tests for edge cases in os_normalizer.helpers that the parser tests don't reach."""

import pytest

from os_normalizer import helpers
from os_normalizer.constants import PrecisionLevel
from os_normalizer.helpers import norm_arch, parse_semver_like, update_confidence
from os_normalizer.models import OSData


@pytest.mark.parametrize("value", [None, ""])
def test_norm_arch_empty_is_none(value: str | None) -> None:
    assert norm_arch(value) is None


def test_norm_arch_applies_synonyms() -> None:
    assert norm_arch(" AMD64 ") == "x86_64"


def test_parse_semver_like_without_digits() -> None:
    assert parse_semver_like("no digits here") == (None, None, None)


@pytest.mark.parametrize("level", list(PrecisionLevel))
def test_update_confidence_accepts_string_precision(level: PrecisionLevel) -> None:
    from_enum, from_str = OSData(), OSData()
    update_confidence(from_enum, level)
    update_confidence(from_str, str(level))
    assert from_str.confidence == from_enum.confidence


def test_update_confidence_invalid_string_is_unknown() -> None:
    bogus, unknown = OSData(), OSData()
    update_confidence(bogus, "bogus")
    update_confidence(unknown, PrecisionLevel.UNKNOWN)
    assert bogus.confidence == unknown.confidence == 0.5


def test_update_confidence_never_lowers() -> None:
    p = OSData(confidence=0.9)
    update_confidence(p, "patch")
    assert p.confidence == 0.9


def test_canonical_key_removed() -> None:
    # Superseded by OSData.os_key (#165).
    assert not hasattr(helpers, "canonical_key")
