"""Reference shim for the 0.8.0 tests: the obvious design, written only to check that the tests can be satisfied. Not the implementation."""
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
    return (ignore,) if isinstance(ignore, str) else tuple(ignore)


class _Checked:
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
        real_deco = self._cache.memoize(*args, **kwargs)
        unsupported = [n for n in ("unless", "forced_update", "is_stale", "response_filter") if kwargs.get(n) is not None]
        if kwargs.get("cache_none"):
            unsupported.append("cache_none")

        def deco(fn):
            real = real_deco(fn)
            if unsupported:
                warnings.warn("keyed_values: %s was not checked because memoize(%s=...) is not supported; the real Flask-Caching decorator is used."
                              % (fn.__qualname__, "/".join(unsupported)), UserWarning, stacklevel=2)
                return real
            checked_fn = kv.cached(key=lambda *a, **k: real.make_cache_key(fn, *a, **k), ignore=_entries(ignore))(fn)
            store = checked_fn.cache

            @functools.wraps(fn)
            def wrapper(*a, **k):
                if kv._config["mode"] == "off":
                    return real(*a, **k)
                return checked_fn(*a, **k)

            wrapper.uncached = fn
            wrapper.cache_timeout = real.cache_timeout
            wrapper.make_cache_key = real.make_cache_key

            def _delete():
                real.delete_memoized()
                store.clear()
            wrapper.delete_memoized = _delete
            wrapper._kv_real, wrapper._kv_store = real, store
            return wrapper
        return deco


def checked(cache):
    return _Checked(cache)
