"""Keyed Values 0.7.0: a cached value must not depend on anything its key leaves out.

New in 0.2 (counterfactual checks): whether the key covers an input is decided by re-running
the key function with that one input changed and seeing whether the key changes. This works
however the key transforms the value (hashing, flags, markers, formatting). Uncovered reads are
confirmed by re-running the computation with the input changed (reads that cannot change the
result, such as logging, raise no alarm), and falsy inputs (missing, None, "", 0, False) are
swapped for one another to find keys that map different inputs to one entry. Re-running the
computation can be switched off with configure(verify_compute=False) when it has side effects.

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


_config = {"mode": "strict", "identity_fields": (".id", ".pk", "['id']", "['pk']"),
           "verify_compute": True, "runtime_consistency": True, "synthesize": True,
           "overkeying": False}
_violations: list = []
_overkeys: list = []
_inventory: dict = {}
_lock = threading.Lock()


@dataclass
class InventoryEntry:
    """One row of the cache inventory: a cached function, the cache it uses, what its key is built
    from, what its result depends on, and where those two disagree. Built from the reads the engine
    already records, accumulated across every call seen while checking was on."""
    function: str
    cache: str
    key_inputs: tuple        # what the key is built from
    result_inputs: tuple     # what the cached result actually read
    uncovered: tuple         # result inputs missing from the key (a leak)
    over_keyed: tuple        # key inputs that never changed the result (cost)
    calls: int

    @property
    def status(self):
        if self.uncovered:
            return "leak"
        if self.over_keyed:
            return "over-keyed"
        return "ok"

    def __str__(self):
        return (f"{self.function} [cache {self.cache!r}] status={self.status}: "
                f"key={list(self.key_inputs)} result-depends-on={list(self.result_inputs)}"
                + (f" MISSING={list(self.uncovered)}" if self.uncovered else "")
                + (f" OVER-KEYED={list(self.over_keyed)}" if self.over_keyed else ""))


@dataclass
class OverKey:
    """An advisory finding (not a leak): an input that is part of the cache key but, across every
    value tested, never changed the result. Keeping it in the key fragments the cache and lowers
    the hit rate for no benefit. This is an empirical observation over the values tested, not a
    proof, so it is a candidate to review before removing, never an automatic deletion. Dropping a
    truly-irrelevant input only merges entries that would have held the same value; the under-keying
    check guards the other direction, so an efficiency fix cannot silently create a leak."""
    where: str
    path: str
    tested: tuple          # the alternative values tried, all of which changed the key
    result: str            # fingerprint of the (unchanged) result

    def __str__(self):
        shown = ", ".join(repr(t) for t in self.tested[:3])
        return (f"{self.where}: the key includes {self.path}, but changing it "
                f"({shown}) never changed the result. It fragments the cache without affecting "
                f"the value. Consider dropping it from the key to raise the hit rate.")


def configure(mode: Optional[str] = None, identity_fields=None, verify_compute=None,
              runtime_consistency=None, synthesize=None, overkeying=None):
    for name, val in (("verify_compute", verify_compute), ("runtime_consistency", runtime_consistency),
                      ("synthesize", synthesize), ("overkeying", overkeying)):
        if val is not None:
            _config[name] = bool(val)
    if mode is not None:
        if mode not in ("strict", "warn", "off", "deferred"):
            raise ValueError("mode must be strict, warn, off or deferred")
        _config["mode"] = mode
    if identity_fields is not None:
        _config["identity_fields"] = tuple(identity_fields)


def violations():
    return list(_violations)


def over_keys():
    """Advisory over-keying findings collected when overkeying=True. Separate from violations():
    these are cost/efficiency candidates, not correctness errors, and never raise."""
    return list(_overkeys)


def inventory():
    """The cache inventory: one InventoryEntry per cached function seen while checking was on.
    Accumulates across calls and tests, so it is NOT cleared by clear_violations(); use
    clear_inventory() to reset it."""
    return list(_inventory.values())


def inventory_markdown():
    """The inventory as a Markdown table, for a report or a PR comment."""
    rows = inventory()
    if not rows:
        return "No instrumented caches were exercised."
    out = ["| Function | Cache | Key built from | Result depends on | Status |",
           "| --- | --- | --- | --- | --- |"]
    icon = {"leak": "leak", "over-keyed": "over-keyed", "ok": "ok"}
    for e in sorted(rows, key=lambda r: (r.status != "leak", r.function)):
        key = ", ".join(e.key_inputs) or "-"
        res = ", ".join(e.result_inputs) or "-"
        note = e.status
        if e.uncovered:
            note = "LEAK: missing " + ", ".join(e.uncovered)
        elif e.over_keyed:
            note = "over-keyed: " + ", ".join(e.over_keyed)
        out.append(f"| `{e.function}` | {e.cache} | {key} | {res} | {note} |")
    return "\n".join(out)


def clear_inventory():
    _inventory.clear()


def clear_violations():
    _violations.clear()
    _overkeys.clear()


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
_override: contextvars.ContextVar = contextvars.ContextVar("kv_override", default=None)
_cf: contextvars.ContextVar = contextvars.ContextVar("kv_counterfactual", default=False)


def _ov(path):
    """(True, value) if a counterfactual run replaces the value read at `path`."""
    o = _override.get()
    if o is not None and path in o:
        return True, o[path]
    return False, None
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
        r.values.setdefault(path + "[*]", value)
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
    hit, ov = _ov(path)
    if hit:
        value = ov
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
        hit, ov = _ov(f"{path}[{key!r}]")
        if hit:
            if isinstance(ov, _Missing):
                _note(f"{path}[{key!r}]", MISSING)
                raise KeyError(key)
            return _wrap(ov, f"{path}[{key!r}]")
        try:
            value = obj[key]
        except (KeyError, IndexError):
            _note(f"{path}[{key!r}]", MISSING)
            raise
        return _wrap(value, f"{path}[{key!r}]")

    def __contains__(self, key):
        obj = object.__getattribute__(self, "_kv_obj")
        path = object.__getattribute__(self, "_kv_path")
        hit, ov = _ov(f"{path}[{key!r}]")
        if hit:
            _note(f"{path}[{key!r}]", ov)
            return not isinstance(ov, _Missing)
        present = key in obj
        _note(f"{path}[{key!r}]", obj[key] if present and isinstance(obj, dict) else
              (True if present else MISSING))
        return present

    # whole-object uses --------------------------------------------------------
    def _whole(self):
        obj = object.__getattribute__(self, "_kv_obj")
        path = object.__getattribute__(self, "_kv_path")
        hit, ov = _ov(path + "[*]")
        if hit:
            obj = ov
        _note_whole(path, obj)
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
            hit, ov = _ov(f"{path}[{key!r}]")
            if hit:
                if isinstance(ov, _Missing):
                    _note(f"{path}[{key!r}]", MISSING)
                    return default
                return _wrap(ov, f"{path}[{key!r}]")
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
        self._linked: list = []         # 0.6.0: checker stores of deferred mode, cleared together with this one

    def clear(self):
        self._store.clear()
        for linked in self._linked:
            _clear_linked(linked)

    def __len__(self):
        return len(self._store)

    def efficiency(self):
        """How much of the cache is redundant: (entries, distinct_values, redundant_fraction).
        When several keys hold the same value, those extra entries are wasted - usually a sign
        the key includes an input that does not change the result. redundant_fraction is the
        share of entries that could be collapsed (0.0 = none wasted, 0.5 = half are duplicates)."""
        entries = len(self._store)
        if entries == 0:
            return (0, 0, 0.0)
        distinct = len({_fp(e.value) for e in self._store.values()})
        return (entries, distinct, 1.0 - distinct / entries)


_NOPE = object()
_MARK = "\u2063kv"


def _distinct(v):
    """A different value of the same kind, used to ask 'does this input matter?'."""
    if isinstance(v, _Missing) or v is None:
        return _MARK
    if isinstance(v, bool):
        return not v
    if isinstance(v, int):
        return v + 7919
    if isinstance(v, float):
        return v + 0.5
    if isinstance(v, str):
        return v + _MARK
    if isinstance(v, bytes):
        return v + b"\x00kv"
    if isinstance(v, tuple):
        return v + (_MARK,)
    if isinstance(v, frozenset):
        return v | {_MARK}
    if isinstance(v, dict):
        d = dict(v)
        d[_MARK] = _MARK
        return d
    if isinstance(v, list):
        return list(v) + [_MARK]
    if isinstance(v, set):
        return set(v) | {_MARK}
    return _NOPE


def _opposite(v):
    """A value of opposite truthiness (to reach the other side of an `if`)."""
    if isinstance(v, bool):
        return not v
    if not v:
        return _distinct(v)
    if isinstance(v, str):
        return ""
    if isinstance(v, (int, float)):
        return 0
    if isinstance(v, bytes):
        return b""
    return None


def _falsy_family(v) -> bool:
    return (isinstance(v, _Missing) or v is None or (isinstance(v, str) and v == "")
            or v is False or (isinstance(v, int) and not isinstance(v, bool) and v == 0))


def _falsy_siblings(path: str, v):
    if not _falsy_family(v):
        return []
    sibs = [None, "", 0, False] + ([MISSING] if path.endswith("]") else [])
    return [a for a in sibs if _fp(a) != _fp(v)]


def _run_cf(fn, args, kwargs, names, overrides, post):
    """Re-run fn with some inputs replaced; nothing is recorded or cached."""
    t1, t2, t3 = _override.set(overrides), _cf.set(True), _frames.set(())
    try:
        t_args = [track(a, names[i]) for i, a in enumerate(args)]
        t_kwargs = {k: track(v, k) for k, v in kwargs.items()}
        out = fn(*t_args, **t_kwargs)
        if isinstance(out, _Tracked):
            out = out._whole()
        return ("ok", post(out))
    except Exception as e:          # a changed input that makes the function fail still "matters"
        return ("err", type(e).__name__)
    finally:
        _frames.reset(t3)
        _cf.reset(t2)
        _override.reset(t1)


def cached(key: Callable, cache: Optional[Cache] = None, ignore=()):
    """Decorator. `key` receives the same (tracked) arguments as the function and returns the
    key parts. Arguments are tracked automatically under their parameter names."""
    store = cache if cache is not None else Cache()

    def deco(fn):
        params = list(inspect.signature(fn).parameters)
        seen = {}
        box: list = []                          # 0.6.0: the checker built on first use in deferred mode

        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            if _cf.get():                       # inside a counterfactual re-run: just compute
                return fn(*args, **kwargs)
            mode = _config["mode"]
            if mode == "deferred":
                return _deferred_call(fn, key, store, ignore, box, args, kwargs)
            names = params + [f"arg{i}" for i in range(len(params), len(args))]
            outer = _frames.get()

            if mode == "off":
                k = encode_key(key(*args, **kwargs))
                if k in store._store:
                    return store._store[k].value
                v = fn(*args, **kwargs)
                store._store[k] = _Entry(v, {}, False)
                return v

            # 1. the key, recorded (arguments are wrapped inside each recording, so plain-value
            #    arguments such as numbers and strings are recorded too; 0.1 missed them)
            key_rec = _Recorder()
            tok = _frames.set(outer + (key_rec,))
            try:
                t_args = [track(a, names[i]) for i, a in enumerate(args)]
                t_kwargs = {kk: track(v, kk) for kk, v in kwargs.items()}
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
                t_args = [track(a, names[i]) for i, a in enumerate(args)]
                t_kwargs = {kk: track(v, kk) for kk, v in kwargs.items()}
                value = fn(*t_args, **t_kwargs)
            finally:
                _frames.reset(tok)
            if isinstance(value, _Tracked):
                value = value._whole()

            deps = {p: f for p, f in comp_rec.reads.items()
                    if not any(p == i or p.startswith(i + ".") or p.startswith(i + "[") for i in ignore)}
            where = f"{fn.__qualname__} (cache {store.name!r})"

            # 3. which key reads really reach the key? change each one and re-run the key
            key_used = {}
            for p, fp in key_rec.reads.items():
                alt = _distinct(key_rec.values.get(p))
                if alt is _NOPE:
                    key_used[p] = fp
                    continue
                if _run_cf(key, args, kwargs, names, {p: alt}, encode_key) != ("ok", k):
                    key_used[p] = fp

            # C1 coverage, witness variant (experiment): a candidate gap is reported only when a
            # concrete pair is found: the same key but a different result. Candidate values are a
            # marked copy, the opposite truthiness, the "nothing-like" values, and the values this
            # input took on earlier calls of this cached function.
            candidates = sorted(p for p in deps if not _covered(p, key_used, key_rec.whole))
            missing, witnesses = [], {}
            comp_fp0 = _fp(value)
            for p in candidates:
                v = comp_rec.values.get(p, key_rec.values.get(p))
                alts = []
                for a in [_distinct(v), _opposite(v)] + _falsy_siblings(p, v) + list(seen.get(p, ())):
                    if a is _NOPE or _fp(a) == _fp(v) or any(_fp(a) == _fp(b) for b in alts):
                        continue
                    alts.append(a)
                tested = False
                for a in alts:
                    if _run_cf(key, args, kwargs, names, {p: a}, encode_key) != ("ok", k):
                        tested = True               # the key does see this change
                        continue
                    res = _run_cf(fn, args, kwargs, names, {p: a}, _fp)
                    if res[0] != "ok":
                        continue                    # inconclusive: the function rejects this value
                    tested = True
                    if res[1] != comp_fp0:
                        witnesses[p] = a
                        break
                if p in witnesses or not tested:    # a pair found, or nothing could be tested
                    missing.append(p)
            for p in deps:                          # remember this call's values for later calls
                v = comp_rec.values.get(p)
                if v is not None or p in comp_rec.values:
                    lst = seen.setdefault(p, [])
                    if _fp(v) not in [_fp(x) for x in lst]:
                        lst.append(v)
                        del lst[:-5]
            if missing:
                detail = "; ".join(f"{p} = {comp_rec.values.get(p)!r} and {witnesses[p]!r} give the "
                                   f"same key but different results" for p in missing if p in witnesses)
                _report(CoverageError(
                    f"{where}: the cached value read {', '.join(missing)}, but the key does not "
                    f"include it. Callers that differ only in this would share one entry"
                    f"{' (' + detail + ')' if detail else ''}. Add it "
                    f"to the key, or list it in ignore= if it cannot change the result."))

            # Over-keying (advisory, never raises): an input that reaches the key but, across every
            # value tested, never changes the result. It fragments the cache for no benefit. Mirror
            # image of the coverage check: there we look for a changed result the key missed; here we
            # look for a changed key the result ignored. Only inputs that genuinely reach the key
            # (key_used) and are not already flagged as under-keyed are considered.
            overkeyed_here = []
            if _config["overkeying"] and _config["verify_compute"]:
                comp_fp_ok = _fp(value)
                for p in sorted(key_used):
                    if p in missing:
                        continue
                    v = key_rec.values.get(p, comp_rec.values.get(p))
                    # genuinely different values of this input: the opposite, falsy siblings, and the
                    # real other values it took on earlier calls. (A marked copy is excluded: it is
                    # the same value, so it proves nothing about whether the input matters.)
                    alts, tried = [], []
                    for a in [_opposite(v)] + _falsy_siblings(p, v) + list(seen.get(p, ())):
                        if a is _NOPE or _fp(a) == _fp(v) or any(_fp(a) == _fp(b) for b in alts):
                            continue
                        alts.append(a)
                    changed_result = False
                    for a in alts:
                        # only count a value that actually changes the key (so we test the key's effect)
                        if _run_cf(key, args, kwargs, names, {p: a}, encode_key) == ("ok", k):
                            continue
                        res = _run_cf(fn, args, kwargs, names, {p: a}, _fp)
                        if res[0] != "ok":
                            continue                # inconclusive: the function rejects this value
                        tried.append(a)
                        if res[1] != comp_fp_ok:
                            changed_result = True
                            break
                    if tried and not changed_result:
                        overkeyed_here.append(p)
                        with _lock:
                            prior = next((o for o in _overkeys if o.where == where and o.path == p), None)
                            if prior is None:
                                _overkeys.append(OverKey(where, p, tuple(tried), comp_fp_ok))
                            else:                   # merge values tried across calls into one finding
                                merged = list(prior.tested) + [a for a in tried
                                                               if _fp(a) not in [_fp(b) for b in prior.tested]]
                                prior.tested = tuple(merged)

            # Cache inventory: accumulate what this function's key covers and what its result reads.
            inv_key = (fn.__qualname__, store.name)
            key_inputs = set(key_rec.reads) | set(key_rec.whole)
            with _lock:
                prev = _inventory.get(inv_key)
                if prev is None:
                    _inventory[inv_key] = InventoryEntry(
                        fn.__qualname__, store.name, tuple(sorted(key_inputs)),
                        tuple(sorted(deps)), tuple(sorted(missing)), tuple(sorted(set(overkeyed_here))), 1)
                else:
                    _inventory[inv_key] = InventoryEntry(
                        fn.__qualname__, store.name,
                        tuple(sorted(set(prev.key_inputs) | key_inputs)),
                        tuple(sorted(set(prev.result_inputs) | set(deps))),
                        tuple(sorted(set(prev.uncovered) | set(missing))),
                        tuple(sorted(set(prev.over_keyed) | set(overkeyed_here))),
                        prev.calls + 1)

            # C2, synthesised: swap falsy inputs (missing, None, "", 0, False) for one another;
            # same key but a different result means two callers would collide
            if _config["synthesize"] and _config["verify_compute"]:
                comp_fp = _fp(value)
                for p in sorted(deps):
                    if p in missing:
                        continue
                    v = comp_rec.values.get(p, key_rec.values.get(p))
                    for alt in _falsy_siblings(p, v):
                        if _run_cf(key, args, kwargs, names, {p: alt}, encode_key) != ("ok", k):
                            continue
                        res = _run_cf(fn, args, kwargs, names, {p: alt}, _fp)
                        if res[0] == "ok" and res[1] != comp_fp:
                            _report(ConsistencyError(
                                f"{where}: {p} = {v!r} and {p} = {alt!r} give the same key but "
                                f"different results. The key loses information that changes "
                                f"the result."))
                            break

            # C3 private
            if comp_rec.private and store.shared:
                _report(PrivateError(
                    f"{where}: the value is private ({'; '.join(comp_rec.private)}) but the cache "
                    f"is shared. Do not cache it, or use a per-caller cache."))

            entry = store._store.get(k)
            if entry is not None:
                # C2 at run time: same key, different inputs
                if _config["runtime_consistency"]:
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


# ---------------------------------------------------------------------------
# 0.6.0: deferred mode (everything below is new; strict and warn mode are unchanged)
# ---------------------------------------------------------------------------
# In deferred mode a cached function behaves like an ordinary memo cache while a test body runs: the key is
# computed from the plain arguments, a hit returns the stored value without calling the function, and a miss calls
# it exactly once. Each call is queued with a snapshot of its arguments and of every registered source. flush()
# replays the queued calls through the strict-mode checker (built on first use, one private store per cached
# function, cleared together with the real store) with the snapshots in place, records the findings, and raises
# the first one unless told not to.
import copy as _copy                                                      # noqa: E402

__all__ += ["flush", "pending", "clear_pending", "FlushReport"]
MAX_PENDING = 1000
_pending: list = []                         # _Job and _ClearEvent items, in call order
_dstate = {"dropped": 0, "jobs": 0}


@dataclass
class _ClearEvent:
    """A cache was cleared while calls were queued: replay the clear in order, so calls queued before it
    are replayed against the old checker store and calls queued after it against an empty one."""
    store: Any


def _clear_linked(store):
    with _lock:
        if _pending:
            _pending.append(_ClearEvent(store))
            return
    store.clear()


@dataclass
class FlushReport:
    replayed: int
    dropped: int
    uncopied: int
    violations: list


@dataclass
class _Job:
    checker: Callable
    args: tuple
    kwargs: dict
    sources: dict           # name -> captured value, for sources whose getter worked at queue time
    copied: bool


def _try_copy(value):
    try:
        return _copy.deepcopy(value), True
    except Exception:
        return value, False


def _get_checker(fn, key, store, ignore, box):
    if not box:
        scratch = Cache(store.name, shared=store.shared)
        store._linked.append(scratch)
        box.append(cached(key, cache=scratch, ignore=ignore)(fn))
    return box[0]


def _deferred_call(fn, key, store, ignore, box, args, kwargs):
    k = encode_key(key(*args, **kwargs))
    entry = store._store.get(k)
    if entry is not None:
        value = entry.value
    else:
        value = fn(*args, **kwargs)
        store._store[k] = _Entry(value, {}, False)
    with _lock:
        full = _dstate["jobs"] >= MAX_PENDING
        if full:
            _dstate["dropped"] += 1
    if full:
        return value
    (a, kw), copied = _try_copy((args, kwargs))
    snap = {}
    for name, getter in list(_sources.items()):
        try:
            v = getter()
        except Exception:
            continue                                # left live for the replay
        snap[name] = _try_copy(v)[0]
    job = _Job(_get_checker(fn, key, store, ignore, box), a, kw, snap, copied)
    with _lock:
        _pending.append(job)
        _dstate["jobs"] += 1
    return value


def pending() -> int:
    """Number of calls queued for the next flush()."""
    with _lock:
        return _dstate["jobs"]


def clear_pending() -> None:
    """Drop every queued call and the dropped-call counter."""
    with _lock:
        _pending.clear()
        _dstate["dropped"] = 0
        _dstate["jobs"] = 0


def flush(raise_on_violation: bool = True) -> "FlushReport":
    """Replay the queued calls through the strict-mode checker. Findings are added to violations().
    Raises the first new finding (like strict mode) unless raise_on_violation=False."""
    with _lock:
        items = list(_pending)
        _pending.clear()
        dropped = _dstate["dropped"]
        _dstate["dropped"] = 0
        _dstate["jobs"] = 0
        before = len(_violations)
    live = dict(_sources)
    prev_mode = _config["mode"]
    _config["mode"] = "warn"
    try:
        for job in items:
            if isinstance(job, _ClearEvent):
                job.store.clear()
                continue
            for name, value in job.sources.items():
                _sources[name] = (lambda v=value: v)
            try:
                job.checker(*job.args, **job.kwargs)
            except Exception:
                pass                                # a replay that cannot run is inconclusive, not a finding
            finally:
                _sources.clear()
                _sources.update(live)
    finally:
        _config["mode"] = prev_mode
    with _lock:
        new = list(_violations[before:])
    jobs = [j for j in items if isinstance(j, _Job)]
    report = FlushReport(len(jobs), dropped, sum(1 for j in jobs if not j.copied), new)
    if raise_on_violation and new:
        raise new[0]
    return report

