"""Acceptance tests for Keyed Values 0.8.0: the Flask-Caching `memoize` adapter (PLAN_v08.md, section 4, items 1 to 10, 14, 15).
Written and hashed BEFORE the code exists. They are not edited after hashing; a change needs a dated addendum.
Target: keyed_values/adapters/flask_caching_cache.py (`checked`).
Tested against Flask-Caching 2.5.1, Flask 3.1.3, cachetools 8.0.5 only. These tests need Flask-Caching installed; nothing is skipped."""
import difflib
import hashlib
import os
import re
import subprocess
import sys
import warnings

import pytest
from flask import Flask
from flask_caching import Cache

import keyed_values as kv
from keyed_values.adapters.flask_caching_cache import checked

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


def make_cache(wrap=True):
    app = Flask("t")
    real = Cache(app, config={"CACHE_TYPE": "SimpleCache"})
    return app, real, (checked(real) if wrap else real)


def about(texts, name):
    return any(re.search(r"read %s\b" % re.escape(name), t) or re.search(r"values of %s\b" % re.escape(name), t) for t in texts)


def observe(mode, build, calls):
    """Run `calls` on the function from build(cache) in `mode`, inside an app context; return the finding texts."""
    kv.clear_violations()
    kv.configure(mode=mode)
    app, real, cache = make_cache()
    texts = []
    with app.app_context():
        f = build(cache)
        try:
            for args, kwargs in calls:
                f(*args, **kwargs)
            if mode == "deferred":
                texts += [str(v) for v in kv.flush(raise_on_violation=False).violations]
        except (kv.CoverageError, kv.ConsistencyError) as e:
            texts.append(str(e))
    texts += [str(v) for v in kv.violations()]
    return texts


# ---- 1: off mode is the real decorator ------------------------------------------------------------

def test_1_off_mode_is_the_real_decorator():
    kv.configure(mode="off")
    app, real, cache = make_cache()
    ran = []

    @cache.memoize(60)
    def f(a):
        ran.append(a)
        return a * 2

    with app.app_context():
        assert [f(1), f(1), f(2)] == [2, 2, 4]
        assert ran == [1, 2]
        assert len(real.cache._cache) >= 2          # the project's own cache object is the one filled
    for attr in ("uncached", "make_cache_key", "cache_timeout", "delete_memoized"):
        assert hasattr(f, attr), attr
    assert f.uncached is not None and f.cache_timeout == 60
    assert kv.violations() == []


# ---- 2 and 3: the key is Flask-Caching's own; call counts match ------------------------------------

SEQ = [((1,), {"b": 1}), ((1,), {"b": 2}), ((1, 5), {}), ((1,), {"b": 5}), ((2,), {}), ((2, 7), {}), ((1,), {})]


def _run_sequence(mode, **opts):
    kv.configure(mode=mode)
    app, real, cache = make_cache()
    ran = []

    @cache.memoize(60, **opts)
    def f(a, b=0):
        ran.append((a, b))
        return a * 100 + b

    out = []
    with app.app_context():
        for args, kwargs in SEQ:
            out.append(f(*args, **kwargs))
        in_body = list(ran)                  # deferred mode keeps counts during the test body; flush() then re-runs the function to check
        if mode == "deferred":
            kv.flush(raise_on_violation=False)
    return out, in_body


@pytest.mark.parametrize("mode", ["warn", "deferred"])
@pytest.mark.parametrize("opts", [{"args_to_ignore": ["b"]}, {}], ids=["b-ignored-by-flask-caching", "b-in-key"])
def test_2_checked_results_equal_the_real_decorators(mode, opts):
    real_out, _ = _run_sequence("off", **opts)
    kv.clear_violations()
    checked_out, _ = _run_sequence(mode, **opts)
    assert checked_out == real_out


@pytest.mark.parametrize("opts", [{"args_to_ignore": ["b"]}, {}], ids=["b-ignored-by-flask-caching", "b-in-key"])
def test_3_deferred_call_count_equals_the_real_decorators(opts):
    _, real_ran = _run_sequence("off", **opts)
    kv.clear_violations()
    _, deferred_ran = _run_sequence("deferred", **opts)
    assert len(deferred_ran) == len(real_ran) and sorted(deferred_ran) == sorted(real_ran)


# ---- 4, 5, 6: an omission through args_to_ignore ----------------------------------------------------

def _leak_fn(cache, ignore_args, **extra):
    @cache.memoize(60, args_to_ignore=ignore_args, **extra)
    def f(a, b=0, c=0):
        return a * 100 + b + c * 10
    return f


@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_4_an_omission_through_args_to_ignore_is_reported(mode):
    texts = observe(mode, lambda c: _leak_fn(c, ["b"]), [((1,), {"b": 1}), ((1,), {"b": 2})])
    assert about(texts, "b"), texts


@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_5_a_key_that_covers_the_input_gives_no_finding(mode):
    texts = observe(mode, lambda c: _leak_fn(c, None), [((1,), {"b": 1}), ((1,), {"b": 2})])
    assert texts == [], texts


@pytest.mark.parametrize("mode", CHECKED_MODES)
def test_6_ignore_hides_the_declared_input_only(mode):
    def build(cache):
        @cache.memoize(60, args_to_ignore=["b", "c"], ignore=("b",))
        def f(a, b=0, c=0):
            return a * 100 + b + c * 10
        return f
    texts = observe(mode, build, [((1,), {"b": 1, "c": 1}), ((1,), {"b": 2, "c": 2})])
    assert about(texts, "c"), texts
    assert not about(texts, "b"), texts


def test_6_ignore_with_nothing_left_to_report_gives_no_finding():
    def build(cache):
        @cache.memoize(60, args_to_ignore=["b"], ignore=("b",))
        def f(a, b=0):
            return a * 100 + b
        return f
    assert observe("deferred", build, [((1,), {"b": 1}), ((1,), {"b": 2})]) == []


# ---- 7: delete_memoized clears both stores ----------------------------------------------------------

@pytest.mark.parametrize("how", ["attribute", "cache-method"])
@pytest.mark.parametrize("mode", ["off", "deferred"])
def test_7_delete_memoized_clears_everything(mode, how):
    kv.configure(mode=mode)
    app, real, cache = make_cache()
    ran = []

    @cache.memoize(60)
    def f(a):
        ran.append(a)
        return a

    with app.app_context():
        f(1)
        f(1)
        assert ran == [1]
        if how == "attribute":
            f.delete_memoized()
        else:
            cache.delete_memoized(f)
        f(1)
        in_body = list(ran)                  # count before flush(): the replay inside flush() calls the function again
        if mode == "deferred":
            kv.flush(raise_on_violation=False)
    assert in_body == [1, 1]


# ---- 8: pass-through --------------------------------------------------------------------------------

def test_8_other_cache_attributes_pass_through():
    kv.configure(mode="strict")
    app, real, cache = make_cache()
    assert cache.app is app
    with app.app_context():
        cache.set("k", 41)
        assert cache.get("k") == 41 and real.get("k") == 41
        assert callable(cache.cached) and callable(cache.delete_memoized)
        cache.clear()
        assert cache.get("k") is None


# ---- 9: unsupported options -------------------------------------------------------------------------

@pytest.mark.parametrize("mode", ["off", "strict"])
def test_9_unsupported_options_use_the_real_unchecked_decorator_with_one_warning(mode):
    kv.configure(mode=mode)
    app, real, cache = make_cache()
    ran = []
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")

        @cache.memoize(60, args_to_ignore=["b"], unless=lambda *a, **k: False)
        def f(a, b=0):
            ran.append((a, b))
            return a * 100 + b

        with app.app_context():
            r = [f(1, b=1), f(1, b=2), f(2)]
    assert r == [101, 101, 200] and len(ran) == 2          # behaves as the real decorator
    assert kv.violations() == []                           # and was not checked, although b leaks
    user_warnings = [x for x in w if issubclass(x.category, UserWarning) and "unless" in str(x.message)]
    if mode == "off":
        assert len(user_warnings) <= 1
    else:
        assert len(user_warnings) == 1


# ---- 10: import safety ------------------------------------------------------------------------------

def test_10_package_imports_without_flask_caching_and_fails_clearly_when_used():
    code = (
        "import sys\n"
        "sys.modules['flask_caching'] = None\n"
        "import keyed_values, keyed_values.adapters\n"
        "import keyed_values.adapters.flask_caching_cache as m\n"
        "try:\n"
        "    m.checked(object())\n"
        "    print('no error')\n"
        "except ImportError as e:\n"
        "    print('ImportError', 'flask-caching' in str(e).lower())\n"
    )
    env = dict(os.environ, PYTHONPATH=ROOT)
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60, env=env, cwd=ROOT)
    assert out.stdout.strip() == "ImportError True", out.stdout + out.stderr[-300:]


# ---- 14: additive change ----------------------------------------------------------------------------

def _sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def _changed_lines(ref_path, cur_path):
    ref = open(ref_path).read().splitlines()
    cur = open(cur_path).read().splitlines()
    removed, added = [], []
    for line in difflib.unified_diff(ref, cur, lineterm="", n=0):
        if line.startswith(("---", "+++", "@@")):
            continue
        (removed if line.startswith("-") else added).append(line[1:])
    return removed, added


def test_14_references_are_the_070_files():
    assert _sha(os.path.join(ROOT, "evaluation", "v08", "core_0.7.0_reference.py")).startswith("28c3ed97ab3e")
    assert _sha(os.path.join(ROOT, "evaluation", "v08", "init_0.7.0_reference.py")).startswith("887d73fee91a")


def test_14_other_files_are_byte_identical_to_070():
    assert _sha(os.path.join(ROOT, "keyed_values", "pytest_plugin.py")).startswith("dea0a5d9e06d")
    assert _sha(os.path.join(ROOT, "keyed_values", "adapters", "lru.py")).startswith("22f7add14f4a")
    assert _sha(os.path.join(ROOT, "keyed_values", "adapters", "cachetools_cache.py")).startswith("57c60510aca8")


def test_14_core_and_init_differ_from_070_only_in_the_version_label():
    ref = os.path.join(ROOT, "evaluation", "v08")
    rem, add = _changed_lines(os.path.join(ref, "core_0.7.0_reference.py"), os.path.join(ROOT, "keyed_values", "core.py"))
    assert len(rem) == len(add) and len(rem) <= 1, (rem, add)
    assert all(r.startswith('"""Keyed Values 0.7.0') for r in rem), rem
    rem, add = _changed_lines(os.path.join(ref, "init_0.7.0_reference.py"), os.path.join(ROOT, "keyed_values", "__init__.py"))
    assert len(rem) == len(add) and len(rem) <= 1, (rem, add)
    assert all(r.startswith("__version__") for r in rem), rem


# ---- 15: nothing else changed -----------------------------------------------------------------------

def test_15_existing_suites_still_pass():
    env = dict(os.environ, PYTHONPATH=ROOT)
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider",
                          os.path.join(ROOT, "tests", "test_adapter_ignore.py"),
                          os.path.join(ROOT, "tests", "test_cachetools_adapter.py"),
                          os.path.join(ROOT, "tests", "test_deferred.py")],
                         capture_output=True, text=True, timeout=400, env=env, cwd=ROOT)
    assert out.returncode == 0, out.stdout[-800:] + out.stderr[-400:]
    for name in ["test_core", "test_adapters", "test_inventory", "test_overkeying", "test_adapter_cache_clear", "test_warn_private"]:
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tests", name + ".py")],
                           capture_output=True, text=True, timeout=300, env=env, cwd=ROOT)
        assert r.returncode == 0, name + "\n" + r.stdout[-500:] + r.stderr[-300:]
