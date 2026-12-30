"""Keyed Values: caches whose keys provably cover what the cached value depends on."""
from .core import (cached, Cache, track, source, read, mark_private, untracked, configure,
                   violations, clear_violations, over_keys, inventory, inventory_markdown,
                   clear_inventory, encode_key, Violation, CoverageError,
                   ConsistencyError, PrivateError, OverKey, InventoryEntry, MISSING,
                   flush, pending, clear_pending, FlushReport)

__version__ = "0.10.1"
