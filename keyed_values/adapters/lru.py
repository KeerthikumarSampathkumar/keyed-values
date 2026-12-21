"""A drop-in replacement for functools.lru_cache that also runs Keyed Values' checks.

    from keyed_values.adapters import lru_cache

    @lru_cache(maxsize=256)
    def price(sku, currency):
        return look_up(sku, currency)

functools.lru_cache keys on the function's arguments. So Keyed Values checks, during tests:
  - leak: the function reads something that is NOT an argument (a global, the current user,
    a request context via kv.read / kv.source) - two callers would then share one entry.
  - over-keying: an argument that never changes the result - it splits the cache for nothing.

In production (`kv.configure(mode="off")`) this is exactly functools.lru_cache, with its real
cache, speed, and `.cache_clear()` / `.cache_info()`.
"""
import functools

from .. import core as kv


def _arg_key(typed):
    def key(*args, **kwargs):
        a = tuple((type(x).__name__, x) for x in args) if typed else args
        k = tuple(sorted((name, (type(v).__name__, v) if typed else v)
                         for name, v in kwargs.items()))
        return (a, k)
    return key


def lru_cache(maxsize=128, typed=False):
    """Use like functools.lru_cache: @lru_cache, @lru_cache(maxsize=N) or @lru_cache(maxsize=N, typed=True)."""
    def deco(fn):
        real = functools.lru_cache(maxsize=maxsize, typed=typed)(fn)
        checked = kv.cached(key=_arg_key(typed))(fn)

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            if kv._config["mode"] == "off":
                return real(*args, **kwargs)
            return checked(*args, **kwargs)

        def _clear():
            real.cache_clear()
            checked.cache.clear()
        wrapper.cache_clear = _clear
        wrapper.cache_info = real.cache_info
        wrapper.__wrapped__ = fn
        return wrapper

    if callable(maxsize):                 # used as @lru_cache without parentheses
        fn, maxsize = maxsize, 128
        return deco(fn)
    return deco
