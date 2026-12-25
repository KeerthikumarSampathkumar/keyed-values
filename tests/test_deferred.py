"""Acceptance tests for Keyed Values 0.6.0 "deferred" mode (plan: evaluation/v06/PLAN_v06.md and ADDENDUM1).

Written and hashed BEFORE the implementation. Run from the repository root:
    python3 -m pytest tests/test_deferred.py -q
"""
import difflib
import os
import subprocess
import sys
import textwrap
import threading
from types import SimpleNamespace as NS

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "evaluation", "real-bugs"))

import keyed_values as kv                      # noqa: E402
import keyed_values.core as core               # noqa: E402
import evaluate_v02 as ev                      # noqa: E402
import cases_third as third                    # noqa: E402
import cases_fourth as fourth                  # noqa: E402
import cases_fourth_out as fourth_out          # noqa: E402


def reset(mode="deferred"):
    kv.configure(mode=mode, overkeying=False, verify_compute=True, runtime_consistency=True, synthesize=True)
    kv.clear_violations()
    if hasattr(kv, "clear_pending"):
        kv.clear_pending()


@pytest.fixture(autouse=True)
def _restore():
    yield
    kv.configure(mode="off", overkeying=False, verify_compute=True, runtime_consistency=True, synthesize=True)
    kv.clear_violations()
    if hasattr(kv, "clear_pending"):
        kv.clear_pending()


def req(user_id=1, path="/dash", headers=None):
    return NS(path=path, user=NS(id=user_id, name=f"u{user_id}"), headers=dict(headers or {}))


def kinds():
    return sorted({v.kind for v in kv.violations()})


# ---- 1, 2: call counts equal an ordinary cache -------------------------------------------------
SEQUENCE = [1, 2, 1, 3, 2, 1, 1, 4]


def counted(mode):
    reset(mode)
    calls = []

    @kv.cached(key=lambda x: x, cache=kv.Cache("count-" + mode))
    def f(x):
        calls.append(x)
        return x * 10

    out = [f(x) for x in SEQUENCE]
    return calls, out


def test_1_call_count_equals_an_ordinary_memo_cache_before_any_flush():
    plain, memo = [], {}
    for x in SEQUENCE:
        if x not in memo:
            plain.append(x)
            memo[x] = x * 10
    calls, out = counted("deferred")
    assert out == [memo[x] for x in SEQUENCE]
    assert len(calls) == len(plain) == 4
    assert calls == plain
    strict_calls, _ = counted("warn")
    assert len(strict_calls) > len(plain)       # the baseline this mode fixes


def test_2_a_hit_does_not_call_the_function_and_a_miss_calls_it_once():
    reset("deferred")
    calls = []

    @kv.cached(key=lambda x: x, cache=kv.Cache("hitmiss"))
    def f(x):
        calls.append(x)
        return x

    f(5)
    assert len(calls) == 1
    f(5)
    f(5)
    assert len(calls) == 1
    assert kv.pending() == 3
    kv.flush(raise_on_violation=False)
    assert kv.pending() == 0


# ---- 3: detection equals warn mode on the library's own scenarios -----------------------------
def _scenarios():
    def stale_steps():
        r = req(1)
        stale = req(1)
        stale.user.name = "renamed"
        return [(r,), (stale,)]

    def private_fn(r):
        kv.mark_private("sets a new session cookie")
        return "x"

    return [
        ("key omits the user", lambda r: r.path, lambda r: f"orders of {r.user.name}", lambda: [(req(),)], True, ["coverage"]),
        ("identity covers name", lambda r: (r.path, r.user.id), lambda r: f"orders of {r.user.name}", lambda: [(req(),), (req(2),)], True, []),
        ("missing header encoded as empty", lambda r: (r.path, r.headers.get("Accept-Language") or ""),
         lambda r: "default" if r.headers.get("Accept-Language") is None else f"lang={r.headers.get('Accept-Language')}",
         lambda: [(req(headers={}),)], True, ["consistency"]),
        ("same id, different name", lambda r: (r.path, r.user.id), lambda r: r.user.name, stale_steps, True, ["consistency"]),
        ("private result in a shared cache", lambda r: (r.path, r.user.id), private_fn, lambda: [(req(),)], True, ["private"]),
        ("private result in a per-caller cache", lambda r: (r.path, r.user.id), private_fn, lambda: [(req(),)], False, []),
        ("correct key, repeated", lambda r: (r.path,), lambda r: r.path, lambda: [(req(),), (req(),)], True, []),
    ]


def _run_scenario(mode, key, fn, steps, shared, i):
    reset(mode)
    wrapped = kv.cached(key=key, cache=kv.Cache(f"sc{i}-{mode}", shared=shared))(fn)
    for step in steps():
        wrapped(*step)
    if mode == "deferred":
        kv.flush(raise_on_violation=False)
    return kinds()


@pytest.mark.parametrize("i", range(7))
def test_3_deferred_gives_the_same_findings_as_warn_mode(i):
    name, key, fn, steps, shared, expected = _scenarios()[i]
    baseline = _run_scenario("warn", key, fn, steps, shared, i)
    deferred = _run_scenario("deferred", key, fn, steps, shared, i)
    assert baseline == expected, f"{name}: warn mode gave {baseline}"
    assert deferred == baseline, f"{name}: deferred gave {deferred}, warn gave {baseline}"


# ---- 4: the four real-bug evaluation sets ------------------------------------------------------
CASE_SETS = [("original", ev.original), ("heldout", ev.heldout), ("third", third), ("fourth", fourth), ("fourth_out", fourth_out)]


def _run_case(casemod, case, version, scenario, deferred):
    mod = core
    casemod.kv = mod
    for name, getter in case.get("sources", {}).items():
        mod.source(name, getter)
    ev.heldout.DYN["department"] = "sales"
    fn, key = case[version]
    wrapped = mod.cached(key=key, cache=mod.Cache(case["id"], shared=case["shared"]), ignore=case["ignore"])(fn)
    mod.clear_violations()
    if deferred:
        mod.clear_pending()
    for step in case[scenario]:
        if isinstance(step, str):                       # environment change between calls
            k, v = step[4:].split("=")
            ev.heldout.DYN[k] = v
            continue
        if version == "after" and case["bypass"] and case["bypass"](*step):
            fn(*step)
        else:
            wrapped(*step)
    if deferred:
        mod.flush(raise_on_violation=False)
    return sorted({v.kind for v in mod.violations()})


def _all_runs(casemod, case, deferred):
    return tuple(_run_case(casemod, case, v, s, deferred) for v, s in
                 (("before", "single"), ("before", "pair"), ("after", "single"), ("after", "pair")))


def test_4a_published_numbers_in_warn_mode_are_unchanged():
    kv.configure(mode="warn")
    want = {"original": (21, 21), "heldout": (14, 14), "third": (10, 10), "fourth": (15, 15), "fourth_out": (5, 3)}
    for name, mod in CASE_SETS:
        s = ev.summary(ev.score(core, mod))
        assert (s["cases"], s["caught"]) == want[name], (name, s)
    s = ev.summary(ev.score(core, fourth))
    assert s["false_alarms_on_fix"] == 1


@pytest.mark.parametrize("name,casemod", CASE_SETS)
def test_4b_deferred_matches_warn_mode_case_by_case(name, casemod):
    mismatches = []
    for case in casemod.CASES:
        kv.configure(mode="warn")
        base = _all_runs(casemod, case, deferred=False)
        kv.configure(mode="deferred")
        dfr = _all_runs(casemod, case, deferred=True)
        if base != dfr:
            mismatches.append((case["id"], base, dfr))
    assert not mismatches, mismatches


# ---- 5: cache_clear starts fresh ----------------------------------------------------------------
def _renamed(user_id=1):
    r = req(user_id)
    r.user.name = "renamed"
    return r


def test_5a_clearing_a_core_cache_also_clears_the_checker_store():
    reset()

    @kv.cached(key=lambda r: (r.path, r.user.id), cache=kv.Cache("clr"))
    def ident(r):
        return r.user.name

    ident(req(1))
    ident.cache.clear()
    ident(_renamed())
    kv.flush(raise_on_violation=False)
    assert kv.violations() == []

    reset()                                             # control: without the clear the pair is a finding

    @kv.cached(key=lambda r: (r.path, r.user.id), cache=kv.Cache("clr2"))
    def ident2(r):
        return r.user.name

    ident2(req(1))
    ident2(_renamed())
    kv.flush(raise_on_violation=False)
    assert kinds() == ["consistency"]


def test_5b_cachetools_adapter_cache_clear_in_deferred_mode():
    cachetools = pytest.importorskip("cachetools")
    from keyed_values.adapters.cachetools_cache import cached as ct_cached
    reset()
    calls = []

    @ct_cached(cachetools.LRUCache(maxsize=16), key=lambda r: (r.path, r.user.id))
    def ident(r):
        calls.append(1)
        return r.user.name

    ident(req(1))
    ident.cache_clear()
    ident(_renamed())
    assert len(calls) == 2                              # the real store was cleared
    kv.flush(raise_on_violation=False)
    assert kv.violations() == []


def test_5c_lru_adapter_cache_clear_in_deferred_mode():
    from keyed_values.adapters import lru_cache
    reset()
    calls = []

    @lru_cache
    def g(x):
        calls.append(x)
        return x

    g(1)
    g.cache_clear()
    g(1)
    assert len(calls) == 2
    kv.flush()                                          # a correct function: nothing to raise
    assert kv.violations() == []


# ---- 6, 7: queue bound and flush semantics -----------------------------------------------------
def test_6_queue_is_bounded_and_the_report_says_what_was_dropped():
    reset()

    @kv.cached(key=lambda x: x, cache=kv.Cache("bound"))
    def sq(x):
        return x * x

    for i in range(1200):
        assert sq(i) == i * i
    assert kv.pending() == 1000
    rep = kv.flush(raise_on_violation=False)
    assert (rep.replayed, rep.dropped, rep.uncopied) == (1000, 200, 0)
    assert rep.violations == [] and kv.pending() == 0


def test_7_flush_raises_the_first_finding_and_a_second_flush_is_empty():
    reset()

    @kv.cached(key=lambda r: r.path, cache=kv.Cache("leaky"))
    def leaky(r):
        return f"orders of {r.user.name}"

    leaky(req())
    with pytest.raises(kv.CoverageError):
        kv.flush()
    assert any(v.kind == "coverage" for v in kv.violations())
    assert kv.pending() == 0
    assert kv.flush().replayed == 0                     # nothing queued, nothing raised

    reset()

    @kv.cached(key=lambda r: r.path, cache=kv.Cache("leaky2"))
    def leaky2(r):
        return f"orders of {r.user.name}"

    leaky2(req())
    rep = kv.flush(raise_on_violation=False)
    assert rep.replayed == 1 and len(rep.violations) == 1 and rep.violations[0].kind == "coverage"


# ---- 8: existing modes and suites are unchanged ------------------------------------------------
SCRIPT_SUITES = ["tests/test_core.py", "tests/test_adapters.py", "tests/test_inventory.py", "tests/test_overkeying.py"]
PYTEST_SUITES = ["tests/test_adapter_cache_clear.py", "tests/test_warn_private.py", "tests/test_cachetools_adapter.py",
                 "ci_tests/test_cache_keys.py"]


def _env():
    return dict(os.environ, PYTHONPATH=ROOT, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")


@pytest.mark.parametrize("path", SCRIPT_SUITES)
def test_8a_existing_script_suites_still_pass(path):
    out = subprocess.run([sys.executable, os.path.join(ROOT, path)], capture_output=True, text=True, env=_env(), cwd=ROOT)
    assert out.returncode == 0, out.stdout[-600:] + out.stderr[-600:]
    assert "FAIL" not in out.stdout


@pytest.mark.parametrize("path", PYTEST_SUITES)
def test_8b_existing_pytest_suites_still_pass(path):
    out = subprocess.run([sys.executable, "-m", "pytest", "-q", os.path.join(ROOT, path)], capture_output=True, text=True,
                         env=_env(), cwd=ROOT)
    assert out.returncode == 0, out.stdout[-800:]


# ---- 9: the pytest plugin --------------------------------------------------------------------
LEAKY = """
import keyed_values as kv
from types import SimpleNamespace as NS
calls = []

@kv.cached(key=lambda r: {key}, cache=kv.Cache("p"))
def dash(r):
    calls.append(1)
    return f"orders of {{r.user.name}}"

def test_counts_calls():
    r = NS(path="/d", user=NS(id=1, name="u1"))
    dash(r)
    dash(r)
    assert len(calls) == 1
"""


def _plugin_run(tmp_path, key, mode):
    (tmp_path / "test_sample.py").write_text(textwrap.dedent(LEAKY.format(key=key)))
    env = dict(os.environ, PYTHONPATH=ROOT, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "keyed_values.pytest_plugin",
                           f"--keyed-values={mode}", str(tmp_path / "test_sample.py")],
                          capture_output=True, text=True, env=env, cwd=str(tmp_path))


def test_9_plugin_deferred_mode_keeps_call_counts_and_fails_on_a_leak(tmp_path):
    good = _plugin_run(tmp_path, "(r.path, r.user.id)", "deferred")
    assert good.returncode == 0, good.stdout[-800:]
    leaky = _plugin_run(tmp_path, "r.path", "deferred")
    assert leaky.returncode != 0
    assert "r.user.name" in leaky.stdout                # the finding names what the key leaves out
    assert "assert len(calls) == 1" not in leaky.stdout  # the failure is the leak, not the call count
    control = _plugin_run(tmp_path, "(r.path, r.user.id)", "strict")
    assert control.returncode != 0                      # in strict mode the call-counting test cannot pass
    assert "assert 3 == 1" in control.stdout or "len(calls)" in control.stdout


# ---- 10: the change to core.py is additive -----------------------------------------------------
ALLOWED_REMOVED = {
    '"""Keyed Values 0.5.0: a cached value must not depend on anything its key leaves out.',
    '        if mode not in ("strict", "warn", "off"):',
    '            raise ValueError("mode must be strict, warn or off")',
}


def test_10_core_change_is_additive():
    ref = open(os.path.join(ROOT, "evaluation", "v06", "core_0.5.0_reference.py"), encoding="utf-8").read().splitlines()
    cur = open(os.path.join(ROOT, "keyed_values", "core.py"), encoding="utf-8").read().splitlines()
    removed = [l[1:] for l in difflib.unified_diff(ref, cur, lineterm="", n=0)
               if l.startswith("-") and not l.startswith("---")]
    assert len(removed) <= 3, removed
    assert set(removed) <= ALLOWED_REMOVED, [r for r in removed if r not in ALLOWED_REMOVED]


# ---- 12, 13: snapshots -------------------------------------------------------------------------
def test_12_source_snapshot_keeps_a_state_dependent_finding():
    cur = {"u": NS(id=1, name="a")}
    kv.source("t12_user", lambda: cur["u"])

    def run(mode):
        reset(mode)

        @kv.cached(key=lambda q: (q, kv.read("t12_user").id), cache=kv.Cache("t12-" + mode))
        def f(q):
            return f"{q}:{kv.read('t12_user').name}"

        cur["u"] = NS(id=1, name="a")
        f("q")
        cur["u"] = NS(id=1, name="b")                   # same id, different data, between the calls
        f("q")
        if mode == "deferred":
            kv.flush(raise_on_violation=False)
        return kinds()

    assert run("warn") == ["consistency"]
    assert run("deferred") == ["consistency"]


def test_13a_argument_snapshot_replays_call_time_values():
    def run(mode):
        reset(mode)

        @kv.cached(key=lambda r: (r.path, r.user.id), cache=kv.Cache("t13a-" + mode))
        def ident(r):
            return r.user.name

        r = req(1)
        ident(r)
        r.user.name = "changed after the first call"    # the same object, mutated
        ident(r)
        if mode == "deferred":
            kv.flush(raise_on_violation=False)
        return kinds()

    assert run("warn") == ["consistency"]
    assert run("deferred") == ["consistency"]


def test_13b_uncopyable_arguments_are_counted_and_still_replayed():
    reset()

    @kv.cached(key=lambda r: r.path, cache=kv.Cache("t13b"))
    def f(r):
        return r.path

    arg = NS(path="/p", lock=threading.Lock())          # a lock cannot be deep-copied
    assert f(arg) == "/p"
    rep = kv.flush(raise_on_violation=False)
    assert (rep.replayed, rep.uncopied) == (1, 1)
    assert rep.violations == []
