"""Normalize raw OS strings and metadata into structured OS data."""

from .models import OSData
from .os_normalizer import choose_best_fact, merge_os, normalize_os, update_os
from .overrides import clear_overrides, load_overrides

__all__ = [
    "OSData",
    "choose_best_fact",
    "clear_overrides",
    "load_overrides",
    "merge_os",
    "normalize_os",
    "update_os",
]
