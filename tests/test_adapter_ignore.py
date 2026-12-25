"""Acceptance tests for Keyed Values 0.7.0: `ignore=` on the cachetools adapter (PLAN_v07.md, section 4).
Written and hashed BEFORE the code exists. They are not edited after hashing; a change needs a dated addendum.
Target: keyed_values/adapters/cachetools_cache.py, `cached` and `cachedmethod` with `ignore=`.
Tested against cachetools 8.0.5 only."""
import difflib
import hashlib
import os
import re
import subprocess
import sys
import types

import cachetools
import pytest
from cachetools.keys import hashkey

import keyed_values as kv
from keyed_values.adapters.cachetools_cache import cached, cachedmethod

NS = types.SimpleNamespace
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECKED_MODES = ["strict", "warn", "deferred"]


@pytest.fixture(autouse=True)
def _reset():
    kv.clear_violations()
    kv.clear_pending()
    yield
    kv.configure(mode="off")
    kv.clear_violations()
    kv.clear_pending()


def observe(mode, build, calls):
    """Run `calls` on the function built by `build()` in `mode`; return the finding texts (empty list: none)."""
    kv.clear_violations()
    kv.configure(mode=mode)
    f = build()
    texts = []
    try:
        for args, kwargs in calls:
            f(*args, **kwargs)
        if mode == "deferred":
            texts += [str(v) for v in kv.flush(raise_on_violation=False).violations]
    except (kv.CoverageError, kv.ConsistencyError) as e:
        texts.append(str(e))
    texts += [str(v) for v in kv.violations()]
    return texts


def about(texts, name):
    """True if any finding names the input `name` (a whole name, not a longer one that starts with it)."""
    return any(re.search(r"read %s\b" % re.escape(name), t) or re.search(r"values of %s\b" % re.escape(name), t) for t in texts)


def key_a(a, *rest, **kw):
    return hashkey(a)


# ---- 1: off mode ------------------------------------------------------------------------------

def test_1_off_mode_accepts_ignore_and_is_the_real_cachetools():
    kv.configure(mode="off")
    calls = []
    cache = cachetools.LRUCache(maxsize=2)

    @cached(cache, ignore=("b",))
    def f(x):
        calls.append(x)
        return x * 2

    assert [f(1), f(1), f(2), f(3)] == [2, 2, 4, 6]
    assert calls == [1, 2, 3]
    assert len(cache) == 2                      # the project's own cache object is the one filled
    assert f(1) == 2 and calls == [1, 2, 3, 1]  # and its own eviction applies
    assert kv.violations() == []


# ---- 2: declared omission is not reported (control: undeclared omission is) ---------------------

@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_2_control_without_ignore_reports_the_omitted_input(mode):
    def build():
        @cached(cachetools.LRUCache(10), key=key_a)
        def f(a, b=0):
            return a * 100 + b
        return f
    texts = observe(mode, build, [((1,), {"b": 1}), ((1,), {"b": 2})])
    assert about(texts, "b"), texts


@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_2_with_ignore_the_declared_input_is_not_reported(mode):
    def build():
        @cached(cachetools.LRUCache(10), key=key_a, ignore=("b",))
        def f(a, b=0):
            return a * 100 + b
        return f
    texts = observe(mode, build, [((1,), {"b": 1}), ((1,), {"b": 2})])
    assert texts == [], texts


# ---- 3: declared means declared -----------------------------------------------------------------

@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_3_an_undeclared_leak_is_still_reported(mode):
    def build():
        @cached(cachetools.LRUCache(10), key=key_a, ignore=("b",))
        def f(a, b=0, c=0):
            return a * 100 + b + c * 10
        return f
    texts = observe(mode, build, [((1,), {"b": 1, "c": 1}), ((1,), {"b": 2, "c": 2})])
    assert about(texts, "c"), texts
    assert not about(texts, "b"), texts


# ---- 4: prefix rule -----------------------------------------------------------------------------

@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_4_a_name_prefix_is_not_a_path_prefix(mode):
    def build():
        @cached(cachetools.LRUCache(10), key=key_a, ignore=("time",))
        def f(a, timeout=0):
            return a * 100 + timeout
        return f
    texts = observe(mode, build, [((1,), {"timeout": 1}), ((1,), {"timeout": 2})])
    assert about(texts, "timeout"), texts


@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_4_an_entry_hides_attribute_reads_below_it(mode):
    def mk(ignore):
        def build():
            @cached(cachetools.LRUCache(10), key=key_a, ignore=ignore)
            def f(a, opts):
                return a * 100 + opts.timeout
            return f
        return build
    calls = [((1, NS(timeout=1)), {}), ((1, NS(timeout=2)), {})]
    assert about(observe(mode, mk(()), calls), "opts")            # control
    assert observe(mode, mk(("opts",)), calls) == []


@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_4_an_entry_hides_item_reads_below_it(mode):
    def mk(ignore):
        def build():
            @cached(cachetools.LRUCache(10), key=key_a, ignore=ignore)
            def f(a, opts):
                return a * 100 + opts["timeout"]
            return f
        return build
    calls = [((1, {"timeout": 1}), {}), ((1, {"timeout": 2}), {})]
    assert about(observe(mode, mk(()), calls), "opts")            # control
    assert observe(mode, mk(("opts",)), calls) == []


# ---- 5: a bare string is one entry --------------------------------------------------------------

@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_5_a_bare_string_is_one_entry_not_its_letters(mode):
    def build():
        @cached(cachetools.LRUCache(10), key=key_a, ignore="timeout")
        def f(a, timeout=0, tail=0):
            return a * 100 + timeout + tail * 10
        return f
    texts = observe(mode, build, [((1,), {"timeout": 1, "tail": 1}), ((1,), {"timeout": 2, "tail": 2})])
    assert not about(texts, "timeout"), texts
    assert about(texts, "tail"), texts


# ---- 6: cachedmethod ----------------------------------------------------------------------------

@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_6_cachedmethod_ignore_hides_the_declared_input_only(mode):
    def build():
        class C:
            def __init__(self):
                self.cache = cachetools.LRUCache(10)

            @cachedmethod(lambda self: self.cache, key=lambda self, a, b=0, c=0: hashkey(a), ignore=("b",))
            def m(self, a, b=0, c=0):
                return a * 100 + b + c * 10
        return C().m
    texts = observe(mode, build, [((1,), {"b": 1, "c": 1}), ((1,), {"b": 2, "c": 2})])
    assert about(texts, "c"), texts
    assert not about(texts, "b"), texts


@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_6_cachedmethod_still_does_not_check_self(mode):
    def build():
        class C:
            def __init__(self):
                self.cache = cachetools.LRUCache(10)
                self.k = 1

            @cachedmethod(lambda self: self.cache, key=lambda self, a: hashkey(a), ignore=("b",))
            def m(self, a):
                return a + self.k
        return C().m
    assert observe(mode, build, [((1,), {}), ((1,), {})]) == []


# ---- 7: nothing else changed when ignore is passed ------------------------------------------------

@pytest.mark.parametrize("mode", ["off", "strict", "warn"])
def test_7_attributes_and_clear_still_work_with_ignore(mode):
    kv.configure(mode=mode)
    cache = cachetools.LRUCache(10)
    ran = []

    @cached(cache, key=lambda a: hashkey(a), info=True, ignore=("zzz",))
    def f(a):
        ran.append(a)
        return a

    f(1)
    f(1)
    assert hasattr(f, "cache_info") and f.cache is cache
    assert callable(f.cache_key) and f.cache_lock is None
    n = len(ran)
    f.cache_clear()
    f(1)
    assert len(ran) > n                  # cleared: the function ran again


# ---- 8: deferred mode with ignore keeps call counts ----------------------------------------------

def test_8_deferred_with_ignore_gives_no_finding_and_the_call_count_of_a_normal_cache():
    kv.configure(mode="deferred")
    ran = []

    @cached(cachetools.LRUCache(10), key=key_a, ignore=("b",))
    def f(a, b=0):
        ran.append((a, b))
        return a * 100 + b

    assert [f(1, b=1), f(1, b=2), f(1, b=1)] == [101, 101, 101]
    assert len(ran) == 1
    rep = kv.flush(raise_on_violation=False)
    assert rep.violations == [] and not about([str(v) for v in kv.violations()], "b")


# ---- 9: additive change --------------------------------------------------------------------------

def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _changed_lines(ref_path, cur_path):
    ref = open(ref_path).read().splitlines()
    cur = open(cur_path).read().splitlines()
    removed, added = [], []
    for line in difflib.unified_diff(ref, cur, lineterm="", n=0):
        if line.startswith("---") or line.startswith("+++") or line.startswith("@@"):
            continue
        (removed if line.startswith("-") else added).append(line[1:])
    return removed, added


def test_9_references_are_the_060_files():
    assert _sha(os.path.join(ROOT, "evaluation", "v07", "core_0.6.0_reference.py")).startswith("8e3be9a565bf")
    assert _sha(os.path.join(ROOT, "evaluation", "v07", "init_0.6.0_reference.py")).startswith("56f971c7c271")


def test_9_plugin_and_lru_adapter_are_byte_identical_to_060():
    assert _sha(os.path.join(ROOT, "keyed_values", "pytest_plugin.py")) == "dea0a5d9e06d4a4996d712b96f8020b83e7b7483d0eaad1c3e67e744a4b6b8b8"
    assert _sha(os.path.join(ROOT, "keyed_values", "adapters", "lru.py")) == "22f7add14f4a1510f0c88caa51a2917fdbe20ec493dbc1abecf2a800d1a7a78e"


def test_9_core_and_init_differ_from_060_only_in_the_version_label():
    ref = os.path.join(ROOT, "evaluation", "v07")
    rem, add = _changed_lines(os.path.join(ref, "core_0.6.0_reference.py"), os.path.join(ROOT, "keyed_values", "core.py"))
    assert len(rem) <= 1 and len(add) <= 1 and len(rem) == len(add), (rem, add)
    assert all(r.startswith('"""Keyed Values 0.6.0') for r in rem), rem
    rem, add = _changed_lines(os.path.join(ref, "init_0.6.0_reference.py"), os.path.join(ROOT, "keyed_values", "__init__.py"))
    assert len(rem) == len(add) and len(rem) <= 1, (rem, add)
    assert all(r.startswith("__version__") for r in rem), rem


# ---- 10: nothing changes without ignore ----------------------------------------------------------

def test_10_existing_suites_still_pass():
    env = dict(os.environ, PYTHONPATH=ROOT)
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider",
                          os.path.join(ROOT, "tests", "test_cachetools_adapter.py"),
                          os.path.join(ROOT, "tests", "test_deferred.py")],
                         capture_output=True, text=True, timeout=300, env=env, cwd=ROOT)
    assert out.returncode == 0, out.stdout[-800:] + out.stderr[-400:]
    for name in ["test_core", "test_adapters", "test_inventory", "test_overkeying", "test_adapter_cache_clear", "test_warn_private"]:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tests", name + ".py")],
                           capture_output=True, text=True, timeout=300, env=env, cwd=ROOT)
        assert r.returncode == 0, name + "\n" + r.stdout[-500:] + r.stderr[-300:]
