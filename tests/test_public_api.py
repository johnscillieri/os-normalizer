"""The public API is exactly the names in os_normalizer.__all__ (issue #99).

A change to the public surface should be deliberate: update __all__, this test, the README's
"Public API" section and the CHANGELOG together.
"""

import importlib
import re
from pathlib import Path

import pytest

import os_normalizer
from os_normalizer import OSData, OSFamily, PrecisionLevel, normalize_os

PUBLIC_NAMES = {
    "OSData",
    "OSFamily",
    "PrecisionLevel",
    "choose_best_fact",
    "clear_overrides",
    "load_overrides",
    "merge_os",
    "normalize_os",
    "update_os",
}


def test_all_is_pinned():
    assert set(os_normalizer.__all__) == PUBLIC_NAMES
    assert len(os_normalizer.__all__) == len(PUBLIC_NAMES)


def test_readme_public_api_table_matches_all():
    readme = (Path(__file__).resolve().parent.parent / "README.md").read_text(encoding="utf-8")
    section = readme.split("## Public API\n", 1)[1].split("\n## ", 1)[0]
    assert set(re.findall(r"^\| `(\w+)` \|", section, re.MULTILINE)) == PUBLIC_NAMES


@pytest.mark.parametrize("name", sorted(PUBLIC_NAMES))
def test_public_name_is_importable(name):
    assert getattr(os_normalizer, name) is not None


def test_enums_are_the_ones_results_use():
    r = normalize_os("Windows 11 Pro")
    assert isinstance(r, OSData)
    assert r.family is OSFamily.WINDOWS
    assert isinstance(r.precision, PrecisionLevel)


@pytest.mark.parametrize(
    "module",
    [
        "os_normalizer.constants",
        "os_normalizer.cpe",
        "os_normalizer.datastore",
        "os_normalizer.helpers",
        "os_normalizer.models",
        "os_normalizer.os_normalizer",
        "os_normalizer.overrides",
        "os_normalizer.parsers",
    ],
)
def test_old_module_paths_are_gone(module):
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module(module)


@pytest.mark.parametrize(
    "name",
    [
        "WINDOWS_BUILD_MAP",
        "WINDOWS_SERVER_BUILD_MAP",
        "WINDOWS_NT_CLIENT_MAP",
        "WINDOWS_NT_SERVER_MAP",
        "WINDOWS_PRODUCT_PATTERNS",
        "MACOS_ALIASES",
        "MACOS_DARWIN_MAP",
    ],
)
def test_import_time_snapshots_are_removed(name):
    # These were copies of the release tables taken at import, so they ignored load_overrides().
    constants = importlib.import_module("os_normalizer._constants")
    assert not hasattr(constants, name)
