"""Tests of the scripts on MADE-UP data only (no listed project is touched; the mechanism checks use cases whose outcome is
fixed by construction or was seen in the spike recorded in PLAN.md section 2, never the reads whose outcome is a prediction).
usage: python3 run_tests.py   (from the folder holding the scripts; needs git, Django and Django REST framework installed)"""
import csv
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mechanism as M
import p0_extract as p0
import p1_clone as p1
import p2_screen as p2
import p3_sites as p3
import run_mechanism as RM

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


README = """# awesome
## Third-Party Packages
- [x](https://github.com/outside/pkg) not in the section
## Projects
### Boilerplate
- [a](https://github.com/Alpha/App/) one
- [a2](https://github.com/alpha/app.git) duplicate, other case, .git
- [b](https://github.com/beta/lib.) trailing dot
### Open Source Projects
- [g](https://github.com/gamma/plain/tree/main/sub) deeper path
- [c](https://codeberg.org/someone/thing) not GitHub
- [m](https://github.com/missing/none)
- [e](https://github.com/someone/Wemake_Thing) excluded by normalised name
## Django REST Framework
- [y](https://github.com/after/section)
"""
EXCL = "# comment\nwemake-thing\n"

ALPHA = '''from django.views.decorators.cache import cache_page, cache_control
from django.utils.decorators import method_decorator

@cache_page(60)
def home(request):
    return request.headers["X-Tenant"]

@cache_page(60 * 5)
@vary_on_cookie
def other(request):
    return 1

@method_decorator(cache_page(30), name="dispatch")
class V:
    pass

urlpatterns = [path("a/", cache_page(60)(home)), path("b/", cache_control(max_age=5)(other))]
'''
BETA = "MIDDLEWARE = ['django.middleware.cache.UpdateCacheMiddleware', 'django.middleware.cache.FetchFromCacheMiddleware']\n"
GAMMA = "def f(request):\n    return 1\n"
TESTFILE = "from django.views.decorators.cache import cache_page\n@cache_page(1)\ndef t():\n    pass\n"


def main():
    # classify
    check("classify not cached", M.classify(2, 2) == "not cached")
    check("classify shared", M.classify(1, 1) == "shared")
    check("classify separate", M.classify(1, 2) == "separate")

    # p0
    gh, other = p0.extract(README)
    names = [o + "/" + r for o, r in gh]
    check("p0 only the Projects section", "outside/pkg" not in names and "after/section" not in names, names)
    check("p0 distinct GitHub repositories", names == ["Alpha/App", "beta/lib", "gamma/plain", "missing/none", "someone/Wemake_Thing"], names)
    check("p0 non-GitHub logged", other == ["https://codeberg.org/someone/thing"], other)
    with tempfile.TemporaryDirectory() as td:
        rp, ex, out = [os.path.join(td, n) for n in ("r.md", "e.txt", "o.csv")]
        open(rp, "w").write(README)
        open(ex, "w").write(EXCL)
        rows, _ = p0.main(rp, ex, out)
        st = {r[2]: r[3] for r in rows}
        check("p0 exclusion by normalised name", st["Wemake_Thing"] == "already_examined" and st["App"] == "pending", st)

        # p1 + p2 + p3 on made-up repositories
        base = os.path.join(td, "git")
        make_repo(base, "alpha", "app", {"app/views.py": ALPHA, "tests/test_x.py": TESTFILE, "docs/conf.py": TESTFILE})
        make_repo(base, "beta", "lib", {"proj/settings.py": BETA})
        make_repo(base, "gamma", "plain", {"g.py": GAMMA, "test_g.py": TESTFILE})
        with open(os.path.join(td, "repos.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["idx", "owner", "repo", "status"])
            for i, (o, r) in enumerate([("alpha", "app"), ("beta", "lib"), ("gamma", "plain"), ("missing", "none")], 1):
                w.writerow([i, o, r, "pending"])
        clones, log = os.path.join(td, "clones"), os.path.join(td, "log.csv")
        p1.main([os.path.join(td, "repos.csv"), clones, log, "--base", "file://" + base + "/", "--workers", "2", "--timeout", "30"])
        lg = {r["repo"]: r["status"] for r in csv.DictReader(open(log))}
        check("p1 clones, failure logged", lg == {"app": "ok", "lib": "ok", "plain": "ok", "none": "clone_failed"}, lg)
        scr = os.path.join(td, "screen.csv")
        p2.main(clones, log, scr)
        sc = {r["repo"]: r for r in csv.DictReader(open(scr))}
        check("p2 candidates", sc["app"]["candidate"] == "True" and sc["lib"]["candidate"] == "True" and sc["plain"]["candidate"] == "False",
              {k: v["candidate"] for k, v in sc.items()})
        check("p2 test and docs files excluded", sc["app"]["n_cache_page"] == "5" and sc["plain"]["n_cache_page"] == "0", sc["app"])
        sites = os.path.join(td, "sites.csv")
        p3.main(clones, scr, sites)
        ss = list(csv.DictReader(open(sites)))
        app = [s for s in ss if s["repo"] == "app"]
        dec = {s["func"] for s in app if s["kind"] == "decorator"}
        check("p3 decorators found with function names", dec == {"home", "other", "V"}, dec)
        calls = {(s["name"], s["func"]) for s in app if s["kind"] == "call"}
        check("p3 call form wraps a view", ("cache_page", "home") in calls and ("cache_control", "other") in calls, calls)
        mw = [s for s in ss if s["repo"] == "lib" and s["kind"] == "middleware"]
        check("p3 middleware lines", {s["name"] for s in mw} == {"UpdateCacheMiddleware", "FetchFromCacheMiddleware"} and len(mw) == 2, mw)
        check("p3 import lines are not sites", not [s for s in ss if s["kind"] == "other"], [s for s in ss if s["kind"] == "other"])
        check("p3 no sites in non-candidate", not [s for s in ss if s["repo"] == "plain"])

    # mechanism harness
    here = os.path.dirname(os.path.abspath(__file__))

    def one(name, variant):
        p = subprocess.run([sys.executable, os.path.join(here, "mechanism.py"), "--one", name, variant], capture_output=True, text=True, cwd=here)
        return json.loads(p.stdout.strip().splitlines()[-1]) if p.returncode == 0 else {"outcome": "error", "err": p.stderr[-300:]}

    check("mechanism GET q separate", one("get_q", "plain")["outcome"] == "separate")
    check("mechanism POST not cached", one("post", "plain")["outcome"] == "not cached")
    check("mechanism custom header via META shared (seen in spike)", one("tenant_meta", "plain")["outcome"] == "shared")
    check("mechanism declared vary_on_headers separates", one("tenant_meta", "declared")["outcome"] == "separate")
    check("mechanism declared vary_on_cookie separates", one("cookie_direct", "declared")["outcome"] == "separate")
    r = one("tenant_headers", "plain")
    check("mechanism second body equals first when shared", r["bodies"][0] == r["bodies"][1] == "acme", r)

    # table
    fake = {"4.2": dict(version="4.2.9 3.15", rows=[dict(read="x", variant="plain", outcome="shared"), dict(read="x", variant="declared", outcome="separate")]),
            "latest": dict(version="6.0 3.16", rows=[dict(read="x", variant="plain", outcome="separate"), dict(read="x", variant="declared", outcome="separate")])}
    t = RM.table(fake)
    check("table cells", "| x | shared | separate | separate | separate |" in t, t)

    print("\n%d failures" % len(FAILS))
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
