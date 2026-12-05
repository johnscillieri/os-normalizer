"""Warn (without failing) when packaged data is getting old (issue #11)."""

import datetime as dt
import warnings

import pytest

from os_normalizer import datastore

MAX_AGE_DAYS = 90


@pytest.mark.parametrize("name", datastore.DATA_FILES)
def test_data_freshness(name):
    generated = dt.date.fromisoformat(str(datastore.packaged(name)["meta"]["generated_at"]))
    age = (dt.datetime.now(tz=dt.UTC).date() - generated).days
    assert age >= -1, f"{name}.toml generated_at is in the future: {generated}"
    if age > MAX_AGE_DAYS:
        warnings.warn(
            f"os_normalizer/data/{name}.toml was generated {age} days ago ({generated}); "
            "run scripts/update_data.py",
            UserWarning,
            stacklevel=1,
        )
