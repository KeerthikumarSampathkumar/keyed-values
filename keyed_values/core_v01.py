"""Keyed Values: a cached value must not depend on anything its key leaves out.

How it works
------------
Inputs that can differ between callers (the request, the user, the tenant, headers,
cookies, call arguments) are read through *tracked* objects. While a cached function
computes its value, every tracked read is recorded as a path, for example
``req.user.id`` or ``req.headers['Authorization']``, together with a fingerprint of the
value read. The key function is run the same way, so we also know which inputs the key
covers.

Three checks
------------
C1 coverage     every input the computation read must be covered by an input the key read
                (the same path, an ancestor of it, or the identity field ``.id``/``.pk`` of an
                ancestor). One ordinary call is enough to find an omission.
C2 consistency  two calls with the same key must have read the same values. Catches keys
                that are lossy (a missing and an empty header encoded alike) and omissions
                hidden behind an identity field. Needs two calls that differ.
C3 private      a result marked private (``mark_private``), for example one that sets a new
                session cookie, must never be stored in a shared cache.

Modes: "strict" raises (use in tests), "warn" records violations, "off" does no checking
(production: the cache then behaves like an ordinary memo cache).
"""
from __future__ import annotations

import contextvars
import functools
import hashlib
import inspect
import json
import threading
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

__all__ = ["cached", "Cache", "track", "source", "read", "mark_private", "untracked",
           "configure", "violations", "clear_violations", "Violation", "CoverageError",
           "ConsistencyError", "PrivateError", "MISSING"]


class _Missing:
    def __repr__(self):
        return "<missing>"


MISSING = _Missing()

_PRIMITIVES = (str, int, float, bool, bytes, type(None), _Missing)


# ---------------------------------------------------------------------------
# violations and configuration
# ---------------------------------------------------------------------------
class Violation(Exception):
    kind = "violation"


class CoverageError(Violation):
    kind = "coverage"


class ConsistencyError(Violation):
    kind = "consistency"


class PrivateError(Violation):
    kind = "private"


_config = {"mode": "strict", "identity_fields": (".id", ".pk", "['id']", "['pk']")}
_violations: list = []
_lock = threading.Lock()


def configure(mode: Optional[str] = None, identity_fields=None):
    if mode is not None:
        if mode not in ("strict", "warn", "off"):
            raise ValueError("mode must be strict, warn or off")
        _config["mode"] = mode
    if identity_fields is not None:
        _config["identity_fields"] = tuple(identity_fields)


def violations():
    return list(_violations)


def clear_violations():
    _violations.clear()


def _report(err: Violation):
    if _config["mode"] == "strict":
        raise err
    with _lock:
        _violations.append(err)


# ---------------------------------------------------------------------------
# recording
# ---------------------------------------------------------------------------
@dataclass
class _Recorder:
    reads: dict = field(default_factory=dict)       # path -> fingerprint (first seen)
    values: dict = field(default_factory=dict)      # path -> value (first seen)
    whole: set = field(default_factory=set)         # paths taken as a whole (all children)
    private: list = field(default_factory=list)     # reasons the result is private


_frames: contextvars.ContextVar = contextvars.ContextVar("kv_frames", default=())
_suspended: contextvars.ContextVar = contextvars.ContextVar("kv_suspended", default=False)


def _fp(value) -> str:
    if isinstance(value, _Tracked):
        value = object.__getattribute__(value, "_kv_obj")
    try:
        s = repr((type(value).__name__, value))
    except Exception:                                   # pragma: no cover
        s = f"<unreprable {type(value).__name__}>"
    return hashlib.sha256(s.encode("utf-8", "replace")).hexdigest()[:16]


def _note(path: str, value) -> None:
    if _suspended.get():
        return
    fp = _fp(value)
    for r in _frames.get():
        r.reads.setdefault(path, fp)
        r.values.setdefault(path, value)


def _note_whole(path: str, value) -> None:
    if _suspended.get():
        return
    fp = _fp(value)
    for r in _frames.get():
        r.reads.setdefault(path + "[*]", fp)
        r.whole.add(path)


class untracked:
    """Reads inside this block do not count (logging, metrics): use sparingly."""

    def __enter__(self):
        self._tok = _suspended.set(True)

    def __exit__(self, *exc):
        _suspended.reset(self._tok)


def mark_private(reason: str) -> None:
    """Mark the value being computed as private to one caller (e.g. it sets a session cookie)."""
    for r in _frames.get():
        r.private.append(reason)


# ---------------------------------------------------------------------------
# tracked objects
# ---------------------------------------------------------------------------
def _wrap(value, path: str):
    if isinstance(value, _Tracked):
        return value
    if isinstance(value, _PRIMITIVES):
        _note(path, value)
        return value
    if isinstance(value, (tuple, frozenset)) and all(isinstance(v, _PRIMITIVES) for v in value):
        _note(path, value)
        return value
    return _Tracked(value, path)


class _Tracked:
    """A read-only view that records which parts of an object are read."""

    __slots__ = ("_kv_obj", "_kv_path")

    def __init__(self, obj, path):
        object.__setattr__(self, "_kv_obj", obj)
        object.__setattr__(self, "_kv_path", path)

    # attribute and item access -------------------------------------------
    def __getattr__(self, name):
        obj = object.__getattribute__(self, "_kv_obj")
        path = object.__getattribute__(self, "_kv_path")
        if isinstance(obj, dict) and name in ("get", "keys", "items", "values"):
            return _DictMethod(self, name)
        value = getattr(obj, name)
        if callable(value) and not isinstance(value, type):
            return _Method(value, f"{path}.{name}")
        return _wrap(value, f"{path}.{name}")

    def __getitem__(self, key):
        obj = object.__getattribute__(self, "_kv_obj")
        path = object.__getattribute__(self, "_kv_path")
        try:
            value = obj[key]
        except (KeyError, IndexError):
            _note(f"{path}[{key!r}]", MISSING)
            raise
        return _wrap(value, f"{path}[{key!r}]")

    def __contains__(self, key):
        obj = object.__getattribute__(self, "_kv_obj")
        path = object.__getattribute__(self, "_kv_path")
        present = key in obj
        _note(f"{path}[{key!r}]", obj[key] if present and isinstance(obj, dict) else
              (True if present else MISSING))
        return present

    # whole-object uses --------------------------------------------------------
    def _whole(self):
        obj = object.__getattribute__(self, "_kv_obj")
        _note_whole(object.__getattribute__(self, "_kv_path"), obj)
        return obj

    def __iter__(self):
        return iter(self._whole())

    def __len__(self):
        return len(self._whole())

    def __bool__(self):
        return bool(self._whole())

    def __eq__(self, other):
        if isinstance(other, _Tracked):
            other = other._whole()
        return self._whole() == other

    def __hash__(self):
        return hash(_canonical(self._whole()))

    def __str__(self):
        return str(self._whole())

    def __repr__(self):
        return f"tracked({object.__getattribute__(self, '_kv_path')})"

    def __setattr__(self, name, value):
        raise TypeError("tracked inputs are read-only")


class _Method:
    def __init__(self, fn, path):
        self._fn, self._path = fn, path

    def __call__(self, *args, **kwargs):
        result = self._fn(*args, **kwargs)
        suffix = ", ".join([repr(a) for a in args] + [f"{k}={v!r}" for k, v in kwargs.items()])
        return _wrap(result, f"{self._path}({suffix})")


class _DictMethod:
    def __init__(self, tracked, name):
        self._t, self._name = tracked, name

    def __call__(self, *args):
        obj = object.__getattribute__(self._t, "_kv_obj")
        path = object.__getattribute__(self._t, "_kv_path")
        if self._name == "get":
            key = args[0]
            default = args[1] if len(args) > 1 else None
            if key in obj:
                return _wrap(obj[key], f"{path}[{key!r}]")
            _note(f"{path}[{key!r}]", MISSING)
            return default
        return getattr(self._t._whole(), self._name)()


def track(obj, name: str):
    """Wrap an input (request, user, headers, settings...) so reads are recorded under `name`."""
    return _wrap(obj, name)


_sources: dict = {}


def source(name: str, getter: Callable[[], Any]) -> None:
    """Register an ambient input (current user, tenant, locale) read with `read(name)`."""
    _sources[name] = getter


def read(name: str):
    if name not in _sources:
        raise KeyError(f"no source named {name!r}; register it with keyed_values.source")
    return _wrap(_sources[name](), name)


# ---------------------------------------------------------------------------
# keys
# ---------------------------------------------------------------------------
def _canonical(value):
    """Injective, type-tagged encoding: a missing value, None and "" never collide."""
    if isinstance(value, _Tracked):
        value = value._whole()
    if isinstance(value, _Missing):
        return ["missing"]
    if value is None:
        return ["none"]
    if isinstance(value, bool):
        return ["bool", value]
    if isinstance(value, (int, float)):
        return [type(value).__name__, repr(value)]
    if isinstance(value, str):
        return ["str", value]
    if isinstance(value, bytes):
        return ["bytes", value.hex()]
    if isinstance(value, (list, tuple)):
        return [type(value).__name__] + [_canonical(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return ["set"] + sorted((_canonical(v) for v in value), key=json.dumps)
    if isinstance(value, dict):
        return ["dict"] + sorted(([_canonical(k), _canonical(v)] for k, v in value.items()),
                                 key=json.dumps)
    return ["obj", type(value).__name__, repr(value)]


def encode_key(value) -> str:
    return hashlib.sha256(json.dumps(_canonical(value)).encode()).hexdigest()


def _atoms(value, out=None) -> set:
    """String forms of every primitive inside a key value."""
    out = set() if out is None else out
    if isinstance(value, _Tracked):
        return out
    if isinstance(value, (list, tuple, set, frozenset)):
        for v in value:
            _atoms(v, out)
    elif isinstance(value, dict):
        for k, v in value.items():
            _atoms(k, out)
            _atoms(v, out)
    else:
        out.add("None" if isinstance(value, _Missing) else str(value))
    return out


def _used_reads(key_rec, key_value) -> dict:
    """Key reads whose value actually reached the key. A key function that reads a value and
    then leaves it out of the key does not cover it."""
    atoms = _atoms(key_value)
    used = {}
    for p, fp in key_rec.reads.items():
        if p.endswith("[*]"):
            used[p] = fp
            continue
        v = key_rec.values.get(p)
        s = "None" if isinstance(v, _Missing) else str(v)
        if s in atoms or any(s and s in a for a in atoms):
            used[p] = fp
    return used


def _under(path: str, ancestor: str) -> bool:
    return path == ancestor or path.startswith(ancestor + ".") or path.startswith(ancestor + "[")


def _covered(dep: str, key_reads: dict, key_whole: set) -> bool:
    """Is a dependency path covered by what the key read?"""
    base = dep[:-3] if dep.endswith("[*]") else dep
    if any(_under(base, w) for w in key_whole):
        return True
    for k in key_reads:
        if k.endswith("[*]"):
            if _under(base, k[:-3]):
                return True
            continue
        if base == k:
            return True
        for ident in _config["identity_fields"]:
            if k.endswith(ident) and _under(base, k[: -len(ident)]):
                return True
    return False


# ---------------------------------------------------------------------------
# the cache
# ---------------------------------------------------------------------------
@dataclass
class _Entry:
    value: Any
    deps: dict
    private: bool


class Cache:
    """A dictionary-backed cache. `shared=True` means different callers may be served
    the same entry (an application, page, HTTP or LLM response cache)."""

    def __init__(self, name: str = "cache", shared: bool = True):
        self.name, self.shared = name, shared
        self._store: dict = {}

    def clear(self):
        self._store.clear()

    def __len__(self):
        return len(self._store)


def cached(key: Callable, cache: Optional[Cache] = None, ignore=()):
    """Decorator. `key` receives the same (tracked) arguments as the function and returns the
    key parts. Arguments are tracked automatically under their parameter names."""
    store = cache if cache is not None else Cache()

    def deco(fn):
        params = list(inspect.signature(fn).parameters)

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            mode = _config["mode"]
            names = params + [f"arg{i}" for i in range(len(params), len(args))]
            t_args = [track(a, names[i]) for i, a in enumerate(args)]
            t_kwargs = {k: track(v, k) for k, v in kwargs.items()}
            outer = _frames.get()

            if mode == "off":
                k = encode_key(key(*args, **kwargs))
                if k in store._store:
                    return store._store[k].value
                v = fn(*args, **kwargs)
                store._store[k] = _Entry(v, {}, False)
                return v

            # 1. the key, recorded
            key_rec = _Recorder()
            tok = _frames.set(outer + (key_rec,))
            try:
                key_value = key(*t_args, **t_kwargs)
                if isinstance(key_value, _Tracked):
                    key_rec.whole.add(object.__getattribute__(key_value, "_kv_path"))
                for part in (key_value if isinstance(key_value, (tuple, list)) else [key_value]):
                    if isinstance(part, _Tracked):
                        key_rec.whole.add(object.__getattribute__(part, "_kv_path"))
                k = encode_key(key_value)
            finally:
                _frames.reset(tok)

            # 2. compute (also on a hit, to check; the cached value is still returned)
            comp_rec = _Recorder()
            tok = _frames.set(outer + (comp_rec,))
            try:
                value = fn(*t_args, **t_kwargs)
            finally:
                _frames.reset(tok)
            if isinstance(value, _Tracked):
                value = value._whole()

            deps = {p: f for p, f in comp_rec.reads.items()
                    if not any(p == i or p.startswith(i + ".") or p.startswith(i + "[") for i in ignore)}
            where = f"{fn.__qualname__} (cache {store.name!r})"

            # C1 coverage
            key_used = _used_reads(key_rec, key_value)
            missing = sorted(p for p in deps if not _covered(p, key_used, key_rec.whole))
            if missing:
                _report(CoverageError(
                    f"{where}: the cached value read {', '.join(missing)}, but the key does not "
                    f"include it. Callers that differ only in this would share one entry. Add it "
                    f"to the key, or list it in ignore= if it cannot change the result."))

            # C3 private
            if comp_rec.private and store.shared:
                _report(PrivateError(
                    f"{where}: the value is private ({'; '.join(comp_rec.private)}) but the cache "
                    f"is shared. Do not cache it, or use a per-caller cache."))

            entry = store._store.get(k)
            if entry is not None:
                # C2 consistency: same key, different inputs
                diff = sorted(p for p in deps if p in entry.deps and entry.deps[p] != deps[p])
                if diff:
                    _report(ConsistencyError(
                        f"{where}: two calls produced the same key but read different values of "
                        f"{', '.join(diff)}. The key loses information that changes the result."))
                for r in outer:                 # the caller depends on what the entry depended on
                    for p, f in entry.deps.items():
                        r.reads.setdefault(p, f)
                    for p in key_rec.reads:
                        r.reads.setdefault(p, key_rec.reads[p])
                return entry.value
            store._store[k] = _Entry(value, deps, bool(comp_rec.private))
            for r in outer:
                for p, f in deps.items():
                    r.reads.setdefault(p, f)
            return value

        wrapper.cache = store
        return wrapper
    return deco
