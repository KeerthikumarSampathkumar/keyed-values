"""Acceptance tests for the Keyed Values 0.5.0 cachetools adapter (PLAN_v05.md).
Written and hashed BEFORE the adapter exists. They are not edited after hashing; a change needs a dated addendum.
Target: keyed_values/adapters/cachetools_cache.py with `cached` and `cachedmethod`.
Tested against cachetools 8.0.5 only."""
import hashlib
import os
import subprocess
import sys
import threading
import types

import cachetools
import pytest

import keyed_values as kv
from keyed_values.adapters.cachetools_cache import cached, cachedmethod

NS = types.SimpleNamespace
MODES = ["off", "strict", "warn"]


@pytest.fixture(autouse=True)
def _reset():
    kv.clear_violations()
    yield
    kv.configure(mode="off")
    kv.clear_violations()


def req(user="ann", path="/dash"):
    return NS(path=path, user=NS(name=user))


# ---- off mode is the real cachetools -------------------------------------------------

def test_off_mode_uses_the_projects_own_cache_object_and_eviction():
    kv.configure(mode="off")
    calls = []
    cache = cachetools.LRUCache(maxsize=2)

    @cached(cache)
    def f(x):
        calls.append(x)
        return x * 2

    assert [f(1), f(1), f(2), f(3)] == [2, 2, 4, 6]
    assert calls == [1, 2, 3]
    assert len(cache) == 2
    assert f(1) == 2 and calls == [1, 2, 3, 1]      # 1 was evicted by the project's own LRU


def test_off_mode_attributes():
    kv.configure(mode="off")
    cache = {}

    def kf(x):
        return x

    @cached(cache, key=kf)
    def f(x):
        return x

    assert f.cache is cache
    assert f.cache_key is kf
    f(1)
    assert cache
    f.cache_clear()
    assert not cache
    assert f.__name__ == "f" and callable(f.__wrapped__)


def test_off_mode_info():
    kv.configure(mode="off")

    @cached({}, info=True)
    def f(x):
        return x

    f(1)
    f(1)
    info = f.cache_info()
    assert info.hits == 1 and info.misses == 1


# ---- cache_clear in every mode (the gap found in the second external test) -------------

@pytest.mark.parametrize("mode", MODES)
def test_cache_clear_gives_fresh_value(mode):
    kv.configure(mode=mode)
    data = {"k": 1}

    @cached({})
    def f(k):
        return data[k]

    assert f("k") == 1
    data["k"] = 2
    assert f("k") == 1          # still cached until cleared
    f.cache_clear()
    assert f("k") == 2


# ---- the checks run in strict and warn mode --------------------------------------------

def test_strict_flags_a_key_that_leaves_out_what_the_function_reads():
    kv.configure(mode="strict")

    @cached({}, key=lambda r: r.path)
    def page(r):
        return "orders of " + r.user.name

    with pytest.raises(kv.CoverageError):
        page(req())


def test_strict_accepts_a_key_that_covers_what_the_function_reads():
    kv.configure(mode="strict")

    @cached({}, key=lambda r: (r.path, r.user.name))
    def page(r):
        return "orders of " + r.user.name

    assert page(req("ann")) == "orders of ann"
    assert page(req("bob")) == "orders of bob"
    assert page(req("ann")) == "orders of ann"
    assert kv.violations() == []


def test_warn_mode_records_and_does_not_raise():
    kv.configure(mode="warn")

    @cached({}, key=lambda r: r.path)
    def page(r):
        return "orders of " + r.user.name

    assert page(req()) == "orders of ann"
    assert len(kv.violations()) >= 1


def test_default_key_on_a_pure_function_is_silent():
    kv.configure(mode="strict")

    @cached({})
    def add(a, b):
        return a + b

    assert add(1, 2) == 3 and add(1, 2) == 3
    assert kv.violations() == []


def test_keyword_only_lambda_key_as_used_in_real_projects():
    kv.configure(mode="strict")

    @cached({}, key=lambda **kw: kw["uri"])
    def link(*, uri, run):
        return f"{uri}:{run.id}"

    with pytest.raises(kv.CoverageError):
        link(uri="u", run=NS(id=1))


@pytest.mark.parametrize("mode", MODES)
def test_lock_argument_is_accepted(mode):
    kv.configure(mode=mode)

    @cached({}, lock=threading.Lock())
    def f(x):
        return x + 1

    assert f(1) == 2 and f(1) == 2


# ---- cachedmethod ---------------------------------------------------------------------------

def test_cachedmethod_off_mode_keeps_one_cache_per_instance():
    kv.configure(mode="off")

    class A:
        def __init__(self):
            self.c = {}
            self.n = 0

        @cachedmethod(lambda self: self.c)
        def m(self, x):
            self.n += 1
            return x

    a, b = A(), A()
    a.m(1); a.m(1); b.m(1)
    assert a.n == 1 and b.n == 1
    assert a.c and b.c and a.c is not b.c


def test_cachedmethod_strict_flags_a_key_that_leaves_out_what_the_method_reads():
    kv.configure(mode="strict")

    class S:
        def __init__(self):
            self.c = {}

        @cachedmethod(lambda self: self.c, key=lambda self, r: r.path)
        def page(self, r):
            return "orders of " + r.user.name

    with pytest.raises(kv.CoverageError):
        S().page(req())


# ---- packaging and frozen files ---------------------------------------------------------------

def test_package_imports_without_cachetools_and_fails_clearly_when_used():
    code = (
        "import sys\n"
        "sys.modules['cachetools'] = None\n"
        "import keyed_values, keyed_values.adapters\n"
        "import keyed_values.adapters.cachetools_cache as m\n"
        "try:\n"
        "    m.cached({})\n"
        "    print('no error')\n"
        "except ImportError as e:\n"
        "    print('ImportError', 'cachetools' in str(e))\n"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == "ImportError True"


FROZEN = {
    "core.py": "65fe9a52e513290d923a9377a8c6177ed58d904f9b4b11f67250292a2d5192b1",
    "__init__.py": "2003f68e63d333f879529f2a292989e4c24a3bd567044d75215fe0100d888fb0",
    "pytest_plugin.py": "423f0e439846bd9304ed59062f823f0473b2874e1bac29f7d669852b25d19cdb",
    "adapters/lru.py": "22f7add14f4a1510f0c88caa51a2917fdbe20ec493dbc1abecf2a800d1a7a78e",
}


@pytest.mark.parametrize("name", sorted(FROZEN))
def test_files_unchanged_since_0_4_2(name):
    root = os.path.dirname(kv.__file__)
    with open(os.path.join(root, name), "rb") as f:
        data = f.read()
    if name in ("core.py", "__init__.py"):
        # ADDENDUM 1 (plan v05): only the version label may differ, exactly once per file.
        assert data.count(b"0.5.0") == 1
        data = data.replace(b"0.5.0", b"0.4.2")
    assert hashlib.sha256(data).hexdigest() == FROZEN[name]
