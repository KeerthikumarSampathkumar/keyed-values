"""Unit tests: python3 tests/test_core.py"""
import os
import sys
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import keyed_values as kv  # noqa: E402

R = []


def t(name, cond):
    R.append((name, bool(cond)))


def raises(exc, fn):
    try:
        fn()
    except exc as e:
        return e
    return None


def req(user_id=1, path="/dash", headers=None, query=None):
    return NS(path=path, user=NS(id=user_id, name=f"u{user_id}", role="admin"),
              headers=dict(headers or {}), query=dict(query or {}))


kv.configure(mode="strict")
current = {"tenant": "acme"}
kv.source("tenant", lambda: current["tenant"])

# C1: key omits the user ------------------------------------------------------
@kv.cached(key=lambda r: r.path, cache=kv.Cache("pages"))
def dashboard(r):
    return f"orders of {r.user.name}"

e = raises(kv.CoverageError, lambda: dashboard(req()))
t("C1 flags user read missing from key, on a single call", e and "r.user.name" in str(e))

@kv.cached(key=lambda r: (r.path, r.user.id), cache=kv.Cache("pages2"))
def dashboard_ok(r):
    return f"orders of {r.user.name}"

t("identity field user.id covers user.name", dashboard_ok(req()) == "orders of u1")
t("served per user", dashboard_ok(req(2)) == "orders of u2")

# headers via .get, missing vs empty ---------------------------------------------
@kv.cached(key=lambda r: (r.path, r.headers.get("Accept-Language") or ""), cache=kv.Cache("lang"))
def page(r):
    lang = r.headers.get("Accept-Language")
    return "default" if lang is None else f"lang={lang}"

e = raises(kv.ConsistencyError, lambda: page(req(headers={})))
t("0.2: a key that turns a missing header into '' is flagged on a single call (synthesised pair)",
  e is not None and "<missing>" in str(e))

@kv.cached(key=lambda r: (r.path, r.user.id), cache=kv.Cache("ident"))
def ident(r):
    return r.user.name

ident(req(1))
stale = req(1); stale.user.name = "renamed"      # same id, different data: identity assumption broken
t("C2 flags same key with different input values", raises(kv.ConsistencyError, lambda: ident(stale)))

@kv.cached(key=lambda r: (r.path, kv.read("tenant") and "")[0:1], cache=kv.Cache("discard"))
def discards(r):
    return r.path
t("key that reads a value but drops it is fine when the result does not use it",
  raises(kv.Violation, lambda: discards(req())) is None)

@kv.cached(key=lambda r: (r.path, r.headers.get("Accept-Language")), cache=kv.Cache("lang2"))
def page_ok(r):
    lang = r.headers.get("Accept-Language")
    return "default" if lang is None else f"lang={lang}"

t("injective encoding keeps missing and empty apart",
  page_ok(req(headers={})) == "default" and page_ok(req(headers={"Accept-Language": ""})) == "lang=")

# C3 private --------------------------------------------------------------------
@kv.cached(key=lambda r: r.path, cache=kv.Cache("resp", shared=True))
def login_page(r):
    kv.mark_private("sets a new session cookie")
    return "Set-Cookie: sessionid=abc"

t("C3 flags private result in shared cache", raises(kv.PrivateError, lambda: login_page(req())))

@kv.cached(key=lambda r: r.path, cache=kv.Cache("per-caller", shared=False))
def login_page_local(r):
    kv.mark_private("sets a new session cookie")
    return "x"

t("private result allowed in per-caller cache", login_page_local(req()) == "x")

# ambient sources ---------------------------------------------------------------

@kv.cached(key=lambda name: name, cache=kv.Cache("cust"))
def customers(name):
    return f"{kv.read('tenant')}:{name}"

t("ambient tenant read is a dependency", raises(kv.CoverageError, lambda: customers("all")))

@kv.cached(key=lambda name: (kv.read("tenant"), name)[1], cache=kv.Cache("cust3"))
def customers_forgot(name):
    return f"{kv.read('tenant')}:{name}"

t("key that reads the tenant but leaves it out does not cover it",
  raises(kv.CoverageError, lambda: customers_forgot("all")))

@kv.cached(key=lambda name: (name, kv.read("tenant")), cache=kv.Cache("cust2"))
def customers_ok(name):
    return f"{kv.read('tenant')}:{name}"

a = customers_ok("all")
current["tenant"] = "globex"
t("tenant in key: separate entries", a == "acme:all" and customers_ok("all") == "globex:all")

# whole-object reads ------------------------------------------------------------
@kv.cached(key=lambda r: r.path, cache=kv.Cache("q"))
def search(r):
    return sorted(r.query.items())

t("iterating all query params needs them in the key", raises(kv.CoverageError, lambda: search(req(query={"a": 1}))))

@kv.cached(key=lambda r: (r.path, r.query), cache=kv.Cache("q2"))
def search_ok(r):
    return sorted(r.query.items())

t("whole query in key covers iteration", search_ok(req(query={"a": 1})) == [("a", 1)])

# ignore= -------------------------------------------------------------------------
@kv.cached(key=lambda r: r.path, cache=kv.Cache("log"), ignore=["r.headers"])
def logged(r):
    _ = r.headers.get("User-Agent")
    return "same for all"

t("ignore= excludes declared irrelevant reads", logged(req(headers={"User-Agent": "x"})) == "same for all")

# untracked ------------------------------------------------------------------------
@kv.cached(key=lambda r: r.path, cache=kv.Cache("log2"))
def logged2(r):
    with kv.untracked():
        _ = r.user.id
    return "same"

t("untracked block excluded", logged2(req()) == "same")

# nested caches: outer inherits inner's dependencies even on an inner hit -------
@kv.cached(key=lambda r: (r.path, r.user.id), cache=kv.Cache("inner"))
def inner(r):
    return r.user.name

@kv.cached(key=lambda r: r.path, cache=kv.Cache("outer"))
def outer(r):
    return "<" + inner(r) + ">"

e1 = raises(kv.CoverageError, lambda: outer(req(1)))
inner.cache.clear()
inner(req(1))                       # warm the inner cache
outer.cache.clear()
e2 = raises(kv.CoverageError, lambda: outer(req(1)))
t("outer cache must cover inner dependencies (miss and hit)", e1 and e2)

# warn mode ------------------------------------------------------------------------
kv.configure(mode="warn")
kv.clear_violations()
@kv.cached(key=lambda r: r.path, cache=kv.Cache("w"))
def warned(r):
    return r.user.id
warned(req())
t("warn mode records instead of raising", len(kv.violations()) == 1)

# off mode -------------------------------------------------------------------------
kv.configure(mode="off")
@kv.cached(key=lambda r: r.path, cache=kv.Cache("off"))
def plain(r):
    return r.user.id
t("off mode: ordinary cache (and the bug)", plain(req(1)) == 1 and plain(req(2)) == 1)
kv.configure(mode="strict")

# 0.2: transformed key parts count as covering ----------------------------------------
import hashlib  # noqa: E402

@kv.cached(key=lambda r: (r.path, hashlib.sha256(str(r.user.id).encode()).hexdigest()), cache=kv.Cache("h"))
def hashed(r):
    return r.user.name
t("0.2: hashed user id in the key covers the user", hashed(req(1)) == "u1")

@kv.cached(key=lambda r: (r.path, "admin" if r.user.role == "admin" else r.user.id), cache=kv.Cache("flag"))
def scoped(r):
    return "all rows" if r.user.role == "admin" else f"rows of {r.user.id}"
t("0.2: a flag derived from the role covers the role", scoped(req(1)) == "all rows")

@kv.cached(key=lambda r: (r.path, "-," if r.headers.get("X") is None else "1:" + r.headers.get("X")), cache=kv.Cache("mark"))
def marked(r):
    return r.headers.get("X")
t("0.2: a marker for a missing header covers it", marked(req(headers={})) is None)

@kv.cached(key=lambda body: ("post",) + ((body,) if body else ()), cache=kv.Cache("falsy"))
def post(body):
    return f"sent {body!r}"
t("0.2: falsy values dropped from the key are found on one call",
  raises(kv.ConsistencyError, lambda: post(0)) is not None)

kv.configure(verify_compute=False)
post.cache.clear()
t("verify_compute=False: computation is never re-run (no synthesised pairs)", post(0) == "sent 0")
kv.configure(verify_compute=True)

calls = {"n": 0}
@kv.cached(key=lambda r: (r.path, r.user.id), cache=kv.Cache("count"))
def counted(r):
    calls["n"] += 1
    return r.user.name
counted(req(1))
t("covered, truthy inputs need no extra runs of the computation", calls["n"] == 1)

@kv.cached(key=lambda path, verbose: path, cache=kv.Cache("unused"))
def unused_arg(path, verbose):
    return f"page {path}"
t("an argument the function never uses raises no alarm", unused_arg("/x", True) == "page /x")

@kv.cached(key=lambda path, n: path, cache=kv.Cache("usedarg"))
def used_arg(path, n):
    return f"page {path} x{n}"
t("a plain argument that changes the result must be in the key",
  raises(kv.CoverageError, lambda: used_arg("/x", 3)) is not None)

# 0.3: witness rule -----------------------------------------------------------------
@kv.cached(key=lambda r: (r.path, r.headers.get("T") == "1"), cache=kv.Cache("yesno"))
def yesno(r):
    return "translated" if r.headers.get("T") == "1" else "original"
t("0.3: a key that reduces an input to yes/no raises no false alarm",
  yesno(req(headers={"T": "0"})) == "original" and yesno(req(headers={"T": "1"})) == "translated")

@kv.cached(key=lambda r: r.path, cache=kv.Cache("wit"))
def witnessed(r):
    return f"orders of {r.user.id}"
err = raises(kv.CoverageError, lambda: witnessed(req(1)))
t("0.3: an alarm shows the two values that give the same key but different results",
  err is not None and "give the same key but different results" in str(err))

TABLE = {(1, "A"): "admin"}
@kv.cached(key=lambda r: r.user.id, cache=kv.Cache("untestable"))
def lookup(r):
    return TABLE[(r.user.id, r.headers.get("S"))]
t("0.3: an input no changed value can test is still reported (conservative)",
  raises(kv.CoverageError, lambda: lookup(req(1, headers={"S": "A"}))) is not None)

# read-only --------------------------------------------------------------------------
tr = kv.track(NS(a=1), "x")
t("tracked inputs are read-only", raises(TypeError, lambda: setattr(tr, "a", 2)))

for name, ok in R:
    print(("PASS " if ok else "FAIL ") + name)
print(f"{sum(ok for _, ok in R)}/{len(R)} passed")
sys.exit(0 if all(ok for _, ok in R) else 1)
