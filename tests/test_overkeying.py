"""Tests for the over-keying (cost) check. Self-running, like test_core.py."""
import sys
import keyed_values as kv

R = []


def case(name):
    def deco(fn):
        kv.clear_violations()
        kv.configure(mode="warn", verify_compute=True, synthesize=True)
        try:
            fn()
            R.append((name, True))
            print("PASS", name)
        except AssertionError as e:
            R.append((name, False))
            print("FAIL", name, "-", e)
    return deco


# 1. flags an input that is in the key but never changes the result
@case("over-keying flags an irrelevant key input")
def _():
    kv.configure(overkeying=True)
    answers = {("m", "p"): "a"}

    @kv.cached(key=lambda r: (r["model"], r["prompt"], r["request_id"]))
    def f(r):
        return answers[(r["model"], r["prompt"])]

    f({"model": "m", "prompt": "p", "request_id": "x"})
    paths = {o.path for o in kv.over_keys()}
    assert "r['request_id']" in paths, paths
    assert not kv.violations(), "no leak expected"


# 2. does NOT flag an input that does change the result
@case("over-keying leaves a relevant key input alone")
def _():
    kv.configure(overkeying=True)
    answers = {("m1", "p"): "a1", ("m2", "p"): "a2"}

    @kv.cached(key=lambda r: (r["model"], r["prompt"]))
    def f(r):
        return answers[(r["model"], r["prompt"])]

    f({"model": "m1", "prompt": "p"})
    f({"model": "m2", "prompt": "p"})
    paths = {o.path for o in kv.over_keys()}
    assert "r['model']" not in paths, "model matters, must not be flagged"
    assert "r['prompt']" not in paths, "prompt matters, must not be flagged"


# 3. silent by default (overkeying=False): no behaviour change for existing users
@case("over-keying is off by default")
def _():
    kv.configure(overkeying=False)
    answers = {("m", "p"): "a"}

    @kv.cached(key=lambda r: (r["model"], r["prompt"], r["request_id"]))
    def f(r):
        return answers[(r["model"], r["prompt"])]

    f({"model": "m", "prompt": "p", "request_id": "x"})
    assert kv.over_keys() == [], "must stay silent unless explicitly enabled"


# 4. both checks coexist: one leak (missing input that matters) and one over-key
#    (included input that never matters) in the same function
@case("leak and over-key reported together")
def _():
    kv.configure(overkeying=True)
    # answer depends on model AND prompt; key includes model and request_id,
    # leaves out prompt (leak) and includes request_id (over-key).
    answers = {("m", "p1"): "a1", ("m", "p2"): "a2"}

    @kv.cached(key=lambda r: (r["model"], r["request_id"]))
    def f(r):
        return answers[(r["model"], r["prompt"])]

    f({"model": "m", "prompt": "p1", "request_id": "x"})
    f({"model": "m", "prompt": "p2", "request_id": "y"})
    leaks = {str(v) for v in kv.violations()}
    overs = {o.path for o in kv.over_keys()}
    assert any("prompt" in s for s in leaks), ("prompt leak expected", leaks)
    assert "r['request_id']" in overs, ("request_id over-key expected", overs)


print(f"{sum(ok for _, ok in R)}/{len(R)} passed")
sys.exit(0 if all(ok for _, ok in R) else 1)
