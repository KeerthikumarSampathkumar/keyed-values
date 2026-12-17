"""Tests for the drop-in adapters. Self-running, like test_core.py."""
import sys
import keyed_values as kv
from keyed_values.adapters import lru_cache

R = []


def case(name):
    def deco(fn):
        kv.clear_violations()
        kv.configure(mode="warn", overkeying=True)
        try:
            fn(); R.append((name, True)); print("PASS", name)
        except AssertionError as e:
            R.append((name, False)); print("FAIL", name, "-", e)
    return deco


@case("lru_cache adapter: hidden-state read is a leak")
def _():
    cur = {"u": "alice"}
    kv.source("u", lambda: cur["u"])
    data = {("alice", "q"): "a", ("bob", "q"): "b"}

    @lru_cache
    def f(q):
        return data[(kv.read("u"), q)]

    cur["u"] = "alice"; f("q")
    cur["u"] = "bob";   f("q")
    assert any("u" in str(v) for v in kv.violations()), "hidden user read should leak"


@case("lru_cache adapter: useless argument is over-keying")
def _():
    prices = {("A", "USD"): 1.0}

    @lru_cache
    def price(sku, currency, trace):
        return prices[(sku, currency)]

    price("A", "USD", "t1"); price("A", "USD", "t2")
    assert any(o.path == "trace" for o in kv.over_keys()), "trace should be over-keyed"


@case("lru_cache adapter: a correct key raises nothing")
def _():
    prices = {("A", "USD"): 1.0, ("A", "EUR"): 2.0}

    @lru_cache
    def price(sku, currency):
        return prices[(sku, currency)]

    price("A", "USD"); price("A", "EUR")
    assert not kv.violations(), "correct key: no leak"
    assert not kv.over_keys(), "both args matter: no over-key"


@case("lru_cache adapter: off mode uses the real functools cache")
def _():
    kv.configure(mode="off")
    calls = []

    @lru_cache
    def f(x):
        calls.append(x); return x * 2

    assert f(3) == 6 and f(3) == 6
    assert calls == [3], "second call should hit the real lru_cache"
    assert hasattr(f, "cache_info"), "cache_info exposed"


@case("Cache.efficiency reports redundant entries")
def _():
    c = kv.Cache()

    @kv.cached(key=lambda a, b: (a, b), cache=c)
    def g(a, b):
        return a                      # b never matters

    for b in range(4):
        g("x", b)
    entries, distinct, waste = c.efficiency()
    assert entries == 4 and distinct == 1, (entries, distinct)
    assert abs(waste - 0.75) < 1e-9, waste


print(f"{sum(ok for _, ok in R)}/{len(R)} passed")
sys.exit(0 if all(ok for _, ok in R) else 1)
