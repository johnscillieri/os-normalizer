"""Contract tests for the public ``choose_best_fact`` API.

The documented contract (README, "Combining results"): the candidate with the highest
``precision`` wins, ties are broken by ``confidence``, then by list order (the earlier one wins),
and an empty list raises ``ValueError``. Expected winners are written as literals here rather than
computed with the library's own scoring helpers.
"""

from itertools import pairwise
from typing import cast

import pytest

from os_normalizer import OSData, choose_best_fact
from os_normalizer.constants import PrecisionLevel

# Lowest to highest, as documented for OSData.precision.
PRECISION_ASCENDING = [
    PrecisionLevel.UNKNOWN,
    PrecisionLevel.FAMILY,
    PrecisionLevel.PRODUCT,
    PrecisionLevel.MAJOR,
    PrecisionLevel.MINOR,
    PrecisionLevel.PATCH,
    PrecisionLevel.BUILD,
]


def fact(precision: PrecisionLevel | str | None, confidence: float, label: str = "") -> OSData:
    """Build a candidate; ``label`` goes in ``product`` so failures say which one won."""
    # Plain strings and None are accepted at runtime (fixtures and callers pass them), even though
    # the field is annotated as PrecisionLevel.
    return OSData(precision=cast("PrecisionLevel", precision), confidence=confidence, product=label)


def test_empty_list_raises_value_error() -> None:
    with pytest.raises(ValueError, match=r"^No candidates$"):
        choose_best_fact([])


def test_single_candidate_is_returned_by_identity() -> None:
    only = fact(PrecisionLevel.MAJOR, 0.5, "only")
    assert choose_best_fact([only]) is only


def test_precision_outranks_confidence() -> None:
    minor = fact(PrecisionLevel.MINOR, 0.6, "minor")
    major = fact(PrecisionLevel.MAJOR, 0.95, "major")

    assert choose_best_fact([major, minor]) is minor
    assert choose_best_fact([minor, major]) is minor


@pytest.mark.parametrize(
    ("lower", "higher"),
    list(pairwise(PRECISION_ASCENDING)),
    ids=lambda level: level.value,
)
def test_each_precision_level_beats_the_one_below(lower: PrecisionLevel, higher: PrecisionLevel) -> None:
    # The higher precision carries the lower confidence, so only precision can pick it.
    low = fact(lower, 0.99, "low")
    high = fact(higher, 0.01, "high")

    assert choose_best_fact([low, high]) is high
    assert choose_best_fact([high, low]) is high


def test_equal_precision_picks_greatest_confidence() -> None:
    a = fact(PrecisionLevel.PATCH, 0.4, "a")
    b = fact(PrecisionLevel.PATCH, 0.9, "b")
    c = fact(PrecisionLevel.PATCH, 0.7, "c")

    assert choose_best_fact([a, b, c]) is b
    assert choose_best_fact([b, c, a]) is b
    assert choose_best_fact([c, a, b]) is b


def test_full_tie_returns_the_earliest_candidate() -> None:
    first = fact(PrecisionLevel.MINOR, 0.8, "first")
    second = fact(PrecisionLevel.MINOR, 0.8, "second")
    third = fact(PrecisionLevel.MINOR, 0.8, "third")

    assert choose_best_fact([first, second, third]) is first
    assert choose_best_fact([third, first, second]) is third


def test_full_tie_after_a_weaker_candidate_returns_the_earliest_tied_one() -> None:
    weaker = fact(PrecisionLevel.MINOR, 0.3, "weaker")
    first = fact(PrecisionLevel.MINOR, 0.8, "first")
    second = fact(PrecisionLevel.MINOR, 0.8, "second")

    assert choose_best_fact([weaker, first, second]) is first


def test_input_list_is_not_modified() -> None:
    a = fact(PrecisionLevel.FAMILY, 0.9, "a")
    b = fact(PrecisionLevel.BUILD, 0.5, "b")
    c = fact(PrecisionLevel.MAJOR, 0.7, "c")
    candidates = [a, b, c]

    assert choose_best_fact(candidates) is b
    assert len(candidates) == 3
    assert candidates[0] is a
    assert candidates[1] is b
    assert candidates[2] is c
    assert (a.precision, a.confidence) == (PrecisionLevel.FAMILY, 0.9)


def test_string_precision_ranks_like_the_enum() -> None:
    as_string = fact("minor", 0.6, "string")
    as_enum = fact(PrecisionLevel.MAJOR, 0.95, "enum")

    assert choose_best_fact([as_enum, as_string]) is as_string


def test_string_and_enum_with_the_same_level_tie() -> None:
    as_enum = fact(PrecisionLevel.PATCH, 0.5, "enum")
    as_string = fact("patch", 0.5, "string")

    assert choose_best_fact([as_enum, as_string]) is as_enum
    assert choose_best_fact([as_string, as_enum]) is as_string


@pytest.mark.parametrize("invalid", ["bogus", "", None], ids=["bogus", "empty", "none"])
def test_unrecognised_precision_ranks_as_unknown(invalid: str | None) -> None:
    unrecognised = fact(invalid, 0.99, "unrecognised")
    family = fact(PrecisionLevel.FAMILY, 0.01, "family")

    # Below every real level...
    assert choose_best_fact([unrecognised, family]) is family

    # ...and level with UNKNOWN, so confidence and then order decide.
    unknown_low = fact(PrecisionLevel.UNKNOWN, 0.5, "unknown-low")
    assert choose_best_fact([unknown_low, unrecognised]) is unrecognised
    unknown_tied = fact(PrecisionLevel.UNKNOWN, 0.99, "unknown-tied")
    assert choose_best_fact([unknown_tied, unrecognised]) is unknown_tied
    assert choose_best_fact([unrecognised, unknown_tied]) is unrecognised
