"""Drop-in replacements for `cachetools.cached` and `cachetools.cachedmethod` that also run Keyed Values' checks.

Change one import line and leave the decorator line as it is:

    from keyed_values.adapters.cachetools_cache import cached      # instead of: from cachetools import cached

    @cached(cache, key=my_key)
    def f(request): ...

Off mode (`kv.configure(mode="off")`, the default) returns the real cachetools decorator: the same cache object, eviction, TTL and attributes.
In strict and warn mode the checks run with the same `key`, and results are served from a Keyed Values store (as in the lru_cache adapter), so the
project's own cache object is not filled. `cache_clear()` clears both. Tested with cachetools 8.0.5 only.

Deliberate omissions (0.7.0): `ignore=("timeout",)` declares that a read of `timeout` (or of anything below it, such as `timeout.x` or `timeout[0]`)
cannot change the result, so it is not reported even though the key leaves it out. It has the meaning it has in `keyed_values.cached(..., ignore=...)`,
and a bare string counts as one entry. It is a promise by the person who writes it: the tool does not check it, and a wrong promise hides a real leak.
It does nothing in off mode and is not passed to cachetools.

Methods: `cachetools.cachedmethod` keeps a separate cache per instance, so the checked path keeps a separate Keyed Values store per instance and does not
check reads of `self`. Only the other arguments are checked. The mode is read when the method is looked up (`obj.method`), not when it is called.
"""
import functools
import inspect
import weakref

from .. import core as kv


def _cachetools():
    try:
        import cachetools
        import cachetools.keys  # noqa: F401
    except ImportError as e:
        raise ImportError("keyed_values.adapters.cachetools_cache needs the 'cachetools' package "
                          "(tested with cachetools 8.0.5): pip install cachetools") from e
    return cachetools


def _kwargs(key, lock, condition, info):
    out = {}
    if key is not None:
        out["key"] = key
    if lock is not None:
        out["lock"] = lock
    if condition is not None:
        out["condition"] = condition
    if info:
        out["info"] = True
    return out


def _entries(ignore):
    """`ignore` as a tuple of entries; a bare string is one entry (the core would iterate its letters)."""
    return (ignore,) if isinstance(ignore, str) else tuple(ignore)


def cached(cache, key=None, lock=None, condition=None, info=False, ignore=()):
    """Like `cachetools.cached(cache, key=hashkey, lock=None, condition=None, info=False)`, plus `ignore=` (see the module notes)."""
    ct = _cachetools()
    opts = _kwargs(key, lock, condition, info)

    def deco(fn):
        real = ct.cached(cache, **opts)(fn)
        checked = kv.cached(key=key if key is not None else ct.keys.hashkey, ignore=_entries(ignore))(fn)
        store = checked.cache

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            if kv._config["mode"] == "off":
                return real(*args, **kwargs)
            return checked(*args, **kwargs)

        def _clear():
            real.cache_clear()
            store.clear()

        wrapper.cache = cache
        wrapper.cache_key = real.cache_key
        wrapper.cache_lock = real.cache_lock
        if hasattr(real, "cache_condition"):
            wrapper.cache_condition = real.cache_condition
        wrapper.cache_clear = _clear
        if info:
            wrapper.cache_info = real.cache_info
        wrapper.__wrapped__ = fn
        return wrapper

    return deco


class _CheckedMethod:
    """The descriptor returned by `cachedmethod`."""

    def __init__(self, fn, real, cache, key_fn, first_param, ignore=()):
        self._fn, self._real, self._cache = fn, real, cache
        self._key_fn, self._first = key_fn, first_param
        self._ignore = (first_param,) + _entries(ignore)
        self._stores = weakref.WeakKeyDictionary()
        self._stores_by_id = {}
        functools.update_wrapper(self, fn)

    def _checked_for(self, obj):
        try:
            found = self._stores.get(obj)
            if found is None:
                found = self._stores[obj] = kv.cached(key=self._key_fn, ignore=self._ignore)(self._fn)
            return found
        except TypeError:                                  # not weak-referenceable or not hashable
            found = self._stores_by_id.get(id(obj))
            if found is None:
                found = self._stores_by_id[id(obj)] = kv.cached(key=self._key_fn, ignore=self._ignore)(self._fn)
            return found

    def __set_name__(self, owner, name):
        set_name = getattr(self._real, "__set_name__", None)
        if set_name is not None:
            set_name(owner, name)

    def __get__(self, obj, objtype=None):
        if obj is None:
            return self._real.__get__(obj, objtype)
        real_bound = self._real.__get__(obj, objtype)
        if kv._config["mode"] == "off":
            return real_bound
        checked = self._checked_for(obj)

        @functools.wraps(self._fn)
        def bound(*args, **kwargs):
            return checked(obj, *args, **kwargs)

        def _clear():
            real_bound.cache_clear()
            checked.cache.clear()

        bound.cache = real_bound.cache
        bound.cache_key = real_bound.cache_key
        bound.cache_lock = real_bound.cache_lock
        bound.cache_clear = _clear
        if hasattr(real_bound, "cache_info"):
            bound.cache_info = real_bound.cache_info
        return bound


def cachedmethod(cache, key=None, lock=None, condition=None, info=False, ignore=()):
    """Like `cachetools.cachedmethod(cache, key=methodkey, lock=None, condition=None, info=False)`, plus `ignore=` (added to the `self` entry)."""
    ct = _cachetools()
    opts = _kwargs(key, lock, condition, info)

    def deco(fn):
        real = ct.cachedmethod(cache, **opts)(fn)
        params = list(inspect.signature(fn).parameters)
        first = params[0] if params else "self"
        return _CheckedMethod(fn, real, cache, key if key is not None else ct.keys.methodkey, first, ignore)

    return deco
