"""Drop-in adapters that put Keyed Values' checks behind caching APIs people already use,
so you don't have to write `@kv.cached(key=...)` by hand.

    from keyed_values.adapters import lru_cache   # instead of functools.lru_cache
"""
from .lru import lru_cache

__all__ = ["lru_cache"]
