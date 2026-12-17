"""Keyed Values: caches whose keys provably cover what the cached value depends on."""
from .core import (cached, Cache, track, source, read, mark_private, untracked, configure,
                   violations, clear_violations, over_keys, encode_key, Violation, CoverageError,
                   ConsistencyError, PrivateError, OverKey, MISSING)

__version__ = "0.4.0"
