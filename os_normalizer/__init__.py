"""Normalize raw OS strings and metadata into structured OS data.

The names in ``__all__`` are the public API. Modules whose names start with an underscore
(``os_normalizer._helpers``, ``os_normalizer._parsers``, ...) are internal and may change in any
release.
"""

from ._constants import OSFamily, PrecisionLevel
from ._models import OSData
from ._os_normalizer import choose_best_fact, merge_os, normalize_os, update_os
from ._overrides import clear_overrides, load_overrides

__all__ = [
    "OSData",
    "OSFamily",
    "PrecisionLevel",
    "choose_best_fact",
    "clear_overrides",
    "load_overrides",
    "merge_os",
    "normalize_os",
    "update_os",
]
