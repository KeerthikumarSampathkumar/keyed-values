"""Tests of the stage scripts on MADE-UP data only (no real repository is touched).
usage: python3 run_tests.py   (run from the folder holding the stage scripts)"""
import csv
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage0_extract as s0
import stage1_clone as s1
import stage2_screen as s2
import stage3_sites as s3

FAILS = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)) if (detail and not cond) else ""))
    if not cond:
        FAILS.append(name)


def git(*a, cwd=None):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True,
                   env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@e", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@e"))


def make_repo(base, owner, repo, files):
    work = os.path.join(base, "_work", owner + "__" + repo)
    for rel, text in files.items():
        p = os.path.join(work, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(text)
    git("init", "-q", cwd=work)
    git("add", ".", cwd=work)
    git("commit", "-q", "-m", "init", cwd=work)
    bare = os.path.join(base, owner, repo + ".git")
    os.makedirs(os.path.dirname(bare), exist_ok=True)
    git("clone", "-q", "--bare", work, bare)


README = """# list
- [a](https://github.com/Alpha/App) app
- [a again](https://github.com/alpha/app.git) duplicate, other case, .git
- [b](https://github.com/beta/lib.) trailing dot
- [g](https://github.com/gamma/plain)
- [d](https://github.com/delta/broken)
- [m](https://github.com/missing/none)
- [x](https://github.com/someone/Flask_Caching) excluded by normalised name
- [org page](https://github.com/justanowner) not a repo
- [issues](https://github.com/gamma/plain/issues/3) same repo, deeper path
"""

ALPHA = '''from flask import Blueprint
from flask_caching import Cache
bp = Blueprint("a", __name__)

@cache.memoize(timeout=60, args_to_ignore=["user"])
def settings_for(tenant, user):
    return tenant

@cache.memoize(timeout=60, args_to_ignore=("self",))
def only_self(self, x):
    return x

@cache.memoize(60)
def plain(x):
    return x

@bp.route("/home")
@cache.cached(timeout=30)
def home():
    return "h"

@cache.cached(timeout=30)
def helper():
    return 1
'''
BETA = '''import cachetools
from cachetools import cached, cachedmethod, LRUCache

@cached(LRUCache(8), key=lambda request, n: n)
def f(request, n):
    return n

@cached(LRUCache(8))
def g(x):
    return x

class K:
    @cachedmethod(lambda self: self.c)
    def m(self, session):
        return 1
'''
GAMMA = "from functools import lru_cache\n@lru_cache\ndef a(x):\n    return x\n@lru_cache(maxsize=3)\ndef b(x):\n    return x\n"
DELTA = "import flask_caching\n@cache.memoize(5)\ndef broken(:\n    pass\n"


def main():
    tmp = tempfile.mkdtemp(prefix="fswtest_")
    base = os.path.join(tmp, "remote")
    make_repo(base, "Alpha", "App", {
        "src/views.py": ALPHA, "README.md": "x", "LICENSE": "MIT",
        "tests/test_x.py": "import cachetools\n@cached(1)\ndef t(): pass\n",
        "docs/conf.py": "import flask_caching\n"})
    make_repo(base, "beta", "lib", {"lib/core.py": BETA, "COPYING": "GPL"})
    make_repo(base, "gamma", "plain", {"p/a.py": GAMMA})
    make_repo(base, "delta", "broken", {"b.py": DELTA})

    # ---- stage 0
    rd = os.path.join(tmp, "README.md")
    open(rd, "w").write(README)
    ex = os.path.join(tmp, "excl.txt")
    open(ex, "w").write("# comment\nflask-caching\napache-superset\n")
    repos_csv = os.path.join(tmp, "repos.csv")
    rows = s0.main(rd, ex, repos_csv)
    names = [(r[1], r[2]) for r in rows]
    check("s0 distinct count (alpha/app, beta/lib, gamma/plain, delta/broken, missing/none, someone/Flask_Caching, gamma/plain issues dedup)", len(rows) == 6, names)
    check("s0 keeps first-seen casing and order", names[0] == ("Alpha", "App") and names[1] == ("beta", "lib"), names)
    check("s0 strips .git and trailing dot", ("beta", "lib") in names and not any(r.endswith(".git") or r.endswith(".") for _, r in names))
    check("s0 org-only link not a repo", not any(o == "justanowner" for o, _ in names))
    st = {r[2]: r[3] for r in rows}
    check("s0 excluded by normalised name", st["Flask_Caching"] == "already_examined" and st["App"] == "pending", st)

    # ---- stage 1
    clones = os.path.join(tmp, "clones")
    log = os.path.join(tmp, "clone_log.csv")
    s1.main([repos_csv, clones, log, "--base", "file://" + base + "/", "--workers", "2", "--timeout", "60"])
    lg = {(r["owner"], r["repo"]): r for r in csv.DictReader(open(log))}
    check("s1 ok clones", all(lg[k]["status"] == "ok" for k in [("Alpha", "App"), ("beta", "lib"), ("gamma", "plain"), ("delta", "broken")]), {k: v["status"] for k, v in lg.items()})
    check("s1 missing repo is clone_failed", lg[("missing", "none")]["status"] == "clone_failed", lg[("missing", "none")])
    check("s1 excluded repo never cloned", ("someone", "Flask_Caching") not in lg)
    check("s1 commit hash recorded (40 hex)", len(lg[("Alpha", "App")]["commit"]) == 40)
    check("s1 licence files recorded", lg[("Alpha", "App")]["license_files"] == "LICENSE" and lg[("beta", "lib")]["license_files"] == "COPYING", lg[("beta", "lib")]["license_files"])
    before = open(log).read()
    s1.main([repos_csv, clones, log, "--base", "file://" + base + "/"])
    check("s1 resume does not repeat logged repos", open(log).read() == before)
    big = s1.clone_one("gamma", "plain", os.path.join(tmp, "clones_big"), "file://" + base + "/", 60, 0.000001)
    check("s1 too_large logged and clone removed", big["status"] == "too_large" and not os.path.exists(os.path.join(tmp, "clones_big", "gamma__plain")), big)

    # ---- stage 2
    scr = os.path.join(tmp, "screen.csv")
    s2.main(clones, log, scr)
    sc = {(r["owner"], r["repo"]): r for r in csv.DictReader(open(scr))}
    check("s2 alpha candidate (flask_caching in src; docs/tests ignored)", sc[("Alpha", "App")]["candidate"] == "True" and sc[("Alpha", "App")]["fc_files"] == "1" and sc[("Alpha", "App")]["ct_files"] == "0", sc[("Alpha", "App")])
    check("s2 beta candidate via cachetools", sc[("beta", "lib")]["candidate"] == "True" and sc[("beta", "lib")]["ct_files"] == "1")
    check("s2 gamma not candidate, lru counted", sc[("gamma", "plain")]["candidate"] == "False" and sc[("gamma", "plain")]["lru_cache_uses"] == "3", sc[("gamma", "plain")])
    check("s2 delta candidate", sc[("delta", "broken")]["candidate"] == "True")

    # ---- stage 3
    sit = os.path.join(tmp, "sites.csv")
    s3.main(clones, scr, sit)
    sites = list(csv.DictReader(open(sit)))
    A = [s for s in sites if s["repo"] == "App"]
    cls = [(s["func"], s["provisional_class"]) for s in A]
    check("s3 alpha classes", cls == [("settings_for", "memoize_args_to_ignore"), ("only_self", "memoize_default"), ("plain", "memoize_default"), ("home", "view_cached"), ("helper", "other_cached")], cls)
    check("s3 args_to_ignore captured and caller-like flagged", A[0]["args_to_ignore"] == "user" and "tenant" in A[0]["caller_like"] and "user" in A[0]["caller_like"], A[0])
    B = {s["func"]: s for s in sites if s["repo"] == "lib"}
    check("s3 beta classes", B["f"]["provisional_class"] == "ct_custom_key" and B["g"]["provisional_class"] == "ct_default" and B["m"]["provisional_class"] == "ct_default", {k: v["provisional_class"] for k, v in B.items()})
    check("s3 beta caller-like params", "request" in B["f"]["caller_like"] and "session" in B["m"]["caller_like"] and "self" not in B["m"]["caller_like"], B)
    D = [s for s in sites if s["repo"] == "broken"]
    check("s3 syntax-error file falls back to regex and is not silently dropped", len(D) == 1 and D[0]["parse"] == "regex_fallback" and D[0]["provisional_class"] == "unparsed", D)
    check("s3 no sites for non-candidates", not any(s["repo"] == "plain" for s in sites))
    check("s3 test dirs excluded", not any("tests/" in s["path"] for s in sites))

    print("\nRESULT:", "ALL PASSED" if not FAILS else "FAILED: %s" % FAILS)
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
