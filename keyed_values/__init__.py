"""Keyed Values: caches whose keys provably cover what the cached value depends on."""
from .core import (cached, Cache, track, source, read, mark_private, untracked, configure,
                   violations, clear_violations, encode_key, Violation, CoverageError,
                   ConsistencyError, PrivateError, MISSING)

__version__ = "0.3.0"
