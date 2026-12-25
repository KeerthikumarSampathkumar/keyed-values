"""Keyed Values checks for Flask-Caching's `memoize`, with one line changed where the cache is created:

    from keyed_values.adapters.flask_caching_cache import checked
    cache = checked(Cache(app))          # instead of: cache = Cache(app)

    @cache.memoize(60, args_to_ignore=["b"])     # the decorator lines stay as they are
    def f(a, b=0): ...

`checked(cache)` forwards every attribute to the real cache except `memoize` (and `delete_memoized`, which also clears the checked store).

Off mode (`kv.configure(mode="off")`, the default) uses the real Flask-Caching decorator: the same cache, attributes and behaviour.
In strict, warn and deferred mode the checks run and results are served from a Keyed Values store, so the project's own cache is not filled.
The key is Flask-Caching's own, taken from the public `make_cache_key` attribute of the real decorated function, so `args_to_ignore`, `make_name`,
`hash_method` and `source_check` are honoured. An argument listed in `args_to_ignore` is left out of the key; if the function uses it, that is reported.

`ignore=("b",)` on `memoize` declares that a read of `b` (or anything below it) cannot change the result, so it is not reported. It has the meaning it has in
`keyed_values.cached(..., ignore=...)` and a bare string counts as one entry. It is a promise by the person who writes it: the tool does not check it,
and a wrong promise hides a real leak.

Not supported: if `unless`, `forced_update`, `is_stale`, `response_filter` or a true `cache_none` is passed, the function is NOT checked. The real decorator is used
and a UserWarning says so (serving it from another store would silently ignore the option). `memoize` on methods is not tested.
Tested with Flask-Caching 2.5.1 and Flask 3.1.3 only.
"""
import functools
import warnings

from .. import core as kv


def _flask_caching():
    try:
        import flask_caching
    except ImportError as e:
        raise ImportError("keyed_values.adapters.flask_caching_cache needs the 'flask-caching' package "
                          "(tested with Flask-Caching 2.5.1): pip install flask-caching") from e
    return flask_caching


def _entries(ignore):
    """`ignore` as a tuple of entries; a bare string is one entry (the core would iterate its letters)."""
    return (ignore,) if isinstance(ignore, str) else tuple(ignore)


class _CheckedCache:
    """A Flask-Caching `Cache` whose `memoize` also runs Keyed Values' checks."""

    def __init__(self, cache):
        _flask_caching()
        object.__setattr__(self, "_cache", cache)

    def __getattr__(self, name):
        return getattr(self._cache, name)

    def delete_memoized(self, f, *args, **kwargs):
        self._cache.delete_memoized(getattr(f, "_kv_real", f), *args, **kwargs)
        store = getattr(f, "_kv_store", None)
        if store is not None:
            store.clear()

    def memoize(self, *args, ignore=(), **kwargs):
        real_decorator = self._cache.memoize(*args, **kwargs)
        unsupported = [n for n in ("unless", "forced_update", "is_stale", "response_filter") if kwargs.get(n) is not None]
        if kwargs.get("cache_none"):
            unsupported.append("cache_none")
        entries = _entries(ignore)

        def decorate(fn):
            real = real_decorator(fn)
            if unsupported:
                warnings.warn("keyed_values: %s is not checked because memoize(%s=...) is not supported; the real Flask-Caching decorator is used."
                              % (fn.__qualname__, "/".join(unsupported)), UserWarning, stacklevel=2)
                return real
            checked_fn = kv.cached(key=lambda *a, **k: real.make_cache_key(fn, *a, **k), ignore=entries)(fn)
            store = checked_fn.cache

            @functools.wraps(fn)
            def wrapper(*a, **k):
                if kv._config["mode"] == "off":
                    return real(*a, **k)
                return checked_fn(*a, **k)

            def _delete():
                real.delete_memoized()
                store.clear()

            wrapper.uncached = fn
            wrapper.cache_timeout = real.cache_timeout
            wrapper.make_cache_key = real.make_cache_key
            wrapper.delete_memoized = _delete
            wrapper._kv_real, wrapper._kv_store = real, store
            return wrapper

        return decorate


def checked(cache):
    """Wrap a Flask-Caching `Cache` so that `cache.memoize` also runs the checks."""
    return _CheckedCache(cache)
