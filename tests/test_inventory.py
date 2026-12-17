"""Tests for the cache inventory. Self-running, like test_core.py."""
import sys
import keyed_values as kv

R = []


def case(name):
    def deco(fn):
        kv.clear_violations(); kv.clear_inventory()
        kv.configure(mode="warn", overkeying=True)
        try:
            fn(); R.append((name, True)); print("PASS", name)
        except AssertionError as e:
            R.append((name, False)); print("FAIL", name, "-", e)
    return deco


@case("inventory lists a cache with key and result inputs")
def _():
    prices = {("A", "USD"): 1.0, ("A", "EUR"): 2.0}
    @kv.cached(key=lambda sku, cur: (sku, cur))
    def price(sku, cur):
        return prices[(sku, cur)]
    price("A", "USD"); price("A", "EUR")
    rows = kv.inventory()
    assert len(rows) == 1, rows
    e = rows[0]
    assert e.function.endswith("price") and e.status == "ok", str(e)
    assert set(e.key_inputs) == {"sku", "cur"}, e.key_inputs
    assert set(e.result_inputs) == {"sku", "cur"}, e.result_inputs


@case("inventory marks a leak and names the missing input")
def _():
    data = {(1, "/x"): "a", (2, "/x"): "b"}
    cur = {"u": 1}
    kv.source("u", lambda: cur["u"])
    @kv.cached(key=lambda req: req["path"])
    def view(req):
        return data[(kv.read("u"), req["path"])]
    cur["u"] = 1; view({"path": "/x"})
    cur["u"] = 2; view({"path": "/x"})
    e = next(r for r in kv.inventory() if r.function.endswith("view"))
    assert e.status == "leak", str(e)
    assert "u" in e.uncovered, e.uncovered


@case("inventory marks an over-keyed cache")
def _():
    prices = {("A", "USD"): 1.0}
    @kv.cached(key=lambda sku, cur, t: (sku, cur, t))
    def price(sku, cur, t):
        return prices[(sku, cur)]
    price("A", "USD", "t1"); price("A", "USD", "t2")
    e = next(r for r in kv.inventory() if r.function.endswith("price"))
    assert e.status == "over-keyed", str(e)
    assert "t" in e.over_keyed, e.over_keyed


@case("inventory accumulates across calls (one row per function)")
def _():
    prices = {("A", "USD"): 1.0, ("B", "USD"): 2.0}
    @kv.cached(key=lambda sku, cur: (sku, cur))
    def price(sku, cur):
        return prices[(sku, cur)]
    for sku in ("A", "B", "A", "B"):
        price(sku, "USD")
    rows = [r for r in kv.inventory() if r.function.endswith("price")]
    assert len(rows) == 1 and rows[0].calls == 4, rows


@case("inventory_markdown renders a table")
def _():
    @kv.cached(key=lambda x: x)
    def f(x):
        return x
    f(1)
    md = kv.inventory_markdown()
    assert md.startswith("| Function |"), md
    assert "f`" in md, md


print(f"{sum(ok for _, ok in R)}/{len(R)} passed")
sys.exit(0 if all(ok for _, ok in R) else 1)
