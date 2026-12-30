"""Tests of the Part A scripts on MADE-UP data only (no real advisory or registry lookup).
usage: python3 run_tests.py   (from the folder holding the scripts; needs the 'packaging' package)"""
import csv
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import a_status as A
import a_tabulate as T
from versions import in_events, parse

FAILS = []


def check(name, cond, detail=""):
    print(("PASS " if cond else "FAIL ") + name + ((" :: " + str(detail)) if (detail and not cond) else ""))
    if not cond:
        FAILS.append(name)


# version ordering
check("npm 1.10.0 > 1.9.0", parse("npm", "1.10.0") > parse("npm", "1.9.0"))
check("npm release > its pre-release", parse("npm", "2.0.0") > parse("npm", "2.0.0-rc.1"))
check("npm pre-release numeric order", parse("npm", "2.0.0-rc.10") > parse("npm", "2.0.0-rc.2"))
check("npm leading v and build metadata", parse("npm", "v1.2.3+b5") == parse("npm", "1.2.3"))
check("npm junk unparseable", parse("npm", "latest") is None)
check("PyPI 1.10 > 1.9", parse("PyPI", "1.10") > parse("PyPI", "1.9"))
check("PyPI junk unparseable", parse("PyPI", "not a version") is None)

# event semantics (OSV)
ev = [{"introduced": "0"}, {"fixed": "2.0.0"}]
check("range: below fix is inside", in_events("npm", ev, "1.9.9") is True)
check("range: at fix is outside", in_events("npm", ev, "2.0.0") is False)
check("range: introduced later", in_events("npm", [{"introduced": "1.5.0"}, {"fixed": "2.0.0"}], "1.4.0") is False)
check("range: no fixed event is open", in_events("PyPI", [{"introduced": "0"}], "99.0") is True)
check("range: last_affected inclusive", in_events("npm", [{"introduced": "0"}, {"last_affected": "1.2.3"}], "1.2.3") is True)
check("range: above last_affected outside", in_events("npm", [{"introduced": "0"}, {"last_affected": "1.2.3"}], "1.2.4") is False)
two = [{"introduced": "0"}, {"fixed": "1.0.0"}, {"introduced": "3.0.0"}, {"fixed": "3.2.0"}]
check("two ranges: gap outside, second inside", in_events("npm", two, "2.0.0") is False and in_events("npm", two, "3.1.0") is True)
check("unparseable event gives None", in_events("npm", [{"introduced": "x"}], "1.0.0") is None)


def adv(eco, name, events, versions=None, withdrawn=None):
    a = {"affected": [{"package": {"ecosystem": eco, "name": name}, "ranges": [{"type": "ECOSYSTEM", "events": events}]}]}
    if versions:
        a["affected"][0]["versions"] = versions
    if withdrawn:
        a["withdrawn"] = withdrawn
    return a


check("classify fixed latest", A.classify_pair("npm", "p", adv("npm", "p", ev), "2.1.0")[0] == "FIXED_LATEST")
check("classify open latest", A.classify_pair("npm", "p", adv("npm", "p", [{"introduced": "0"}]), "2.1.0")[0] == "OPEN_LATEST")
check("classify listed in versions", A.classify_pair("npm", "p", adv("npm", "p", ev, versions=["2.1.0"]), "2.1.0")[0] == "OPEN_LATEST")
check("classify withdrawn", A.classify_pair("npm", "p", adv("npm", "p", ev, withdrawn="2025-01-01"), "1.0.0")[0] == "WITHDRAWN")
check("classify no latest unknown", A.classify_pair("npm", "p", adv("npm", "p", ev), None)[0] == "UNKNOWN")
check("classify other package unknown", A.classify_pair("npm", "q", adv("npm", "p", ev), "1.0.0")[0] == "UNKNOWN")
check("classify unparseable range unknown", A.classify_pair("npm", "p", adv("npm", "p", [{"introduced": "x"}]), "1.0.0")[0] == "UNKNOWN")
check("classify case-insensitive name", A.classify_pair("PyPI", "Foo", adv("PyPI", "foo", [{"introduced": "0"}]), "1.0")[0] == "OPEN_LATEST")
two_pkg = {"affected": adv("npm", "a", ev)["affected"] + adv("npm", "b", [{"introduced": "0"}])["affected"]}
check("classify picks the named package only", A.classify_pair("npm", "a", two_pkg, "2.5.0")[0] == "FIXED_LATEST")

# population and the whole pipeline on a fake database and a pre-filled registry cache
rows = [dict(id="GHSA-aaaa-aaaa-aaaa", ecosystems="npm", packages="npm:p|npm:q"),
        dict(id="GHSA-bbbb-bbbb-bbbb", ecosystems="PyPI", packages="PyPI:py"),
        dict(id="GHSA-cccc-cccc-cccc", ecosystems="Go", packages="Go:g"),
        dict(id="GHSA-dddd-dddd-dddd", ecosystems="npm", packages="npm:p")]
pop = A.population(rows)
check("population npm and PyPI pairs only", pop == [("GHSA-aaaa-aaaa-aaaa", "npm", "p"), ("GHSA-aaaa-aaaa-aaaa", "npm", "q"),
                                                     ("GHSA-bbbb-bbbb-bbbb", "PyPI", "py"), ("GHSA-dddd-dddd-dddd", "npm", "p")], pop)
with tempfile.TemporaryDirectory() as td:
    db = os.path.join(td, "db")
    advs = {"GHSA-aaaa-aaaa-aaaa": {"affected": adv("npm", "p", ev)["affected"] + adv("npm", "q", [{"introduced": "0"}])["affected"]},
            "GHSA-bbbb-bbbb-bbbb": adv("PyPI", "py", [{"introduced": "0"}, {"fixed": "5.0"}]),
            "GHSA-dddd-dddd-dddd": adv("npm", "p", ev, withdrawn="2026-01-01")}
    for i, a in advs.items():
        d = os.path.join(db, "advisories", "github-reviewed", "2026", "01", i)
        os.makedirs(d)
        json.dump(dict(a, id=i), open(os.path.join(d, i + ".json"), "w"))
    cache = {"npm:p": dict(latest="2.1.0", date="2026-06-01T00:00:00Z", deprecated="", inactive="", error=""),
             "npm:q": dict(latest="1.0.0", date="2020-01-01T00:00:00Z", deprecated="use r instead", inactive="", error=""),
             "PyPI:py": dict(latest="4.9", date="2025-01-01T00:00:00+00:00", deprecated="", inactive="classifier Inactive", error="")}
    csvp, cachep, outp = [os.path.join(td, n) for n in ("in.csv", "cache.json", "out.csv")]
    with open(csvp, "w", newline="") as f:
        w = csv.DictWriter(f, ["id", "ecosystems", "packages"])
        w.writeheader()
        w.writerows(rows)
    json.dump(cache, open(cachep, "w"))
    res = A.main(csvp, db, outp, cachep)
    got = {(r["advisory"], r["package"]): r["class"] for r in res}
    check("pipeline classes", got == {("GHSA-aaaa-aaaa-aaaa", "p"): "FIXED_LATEST", ("GHSA-aaaa-aaaa-aaaa", "q"): "OPEN_LATEST",
                                      ("GHSA-bbbb-bbbb-bbbb", "py"): "OPEN_LATEST", ("GHSA-dddd-dddd-dddd", "p"): "WITHDRAWN"}, got)
    o = {(r["advisory"], r["package"]): r for r in csv.DictReader(open(outp))}
    check("deprecation and inactive recorded", o[("GHSA-aaaa-aaaa-aaaa", "q")]["deprecated"] == "use r instead"
          and o[("GHSA-bbbb-bbbb-bbbb", "py")]["inactive"] == "classifier Inactive")
    text, c, exs, bar = T.tabulate(list(csv.DictReader(open(outp))))
    check("tabulate counts", c == {"FIXED_LATEST": 1, "OPEN_LATEST": 2, "WITHDRAWN": 1}, c)
    check("tabulate bar not met with 3 classed", bar is False)
    check("expectation outcomes", [ok for _, ok in exs] == [True, False, False, False], exs)

check("wilson of 0 of 0", T.wilson(0, 0) == (0.0, 0.0))
lo, hi = T.wilson(1, 10)
check("wilson interval of 1 in 10", 0.01 < lo < 0.03 and 0.4 < hi < 0.5, (lo, hi))

print("\n%d failures" % len(FAILS))
sys.exit(1 if FAILS else 0)
