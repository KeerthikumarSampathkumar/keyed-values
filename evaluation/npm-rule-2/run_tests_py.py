#!/usr/bin/env python3
"""Acceptance tests for build_window.py and tabulate_npm2.py on made-up data only.  usage: python3 -I run_tests_py.py"""
import csv
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_window as BW  # noqa: E402
import tabulate_npm2 as TB  # noqa: E402

passed = failed = 0


def t(name):
    def deco(fn):
        global passed, failed
        try:
            fn()
            passed += 1
        except AssertionError as e:
            failed += 1
            print("FAIL", name, e)
        return fn
    return deco


def mk_db(d, recs):
    rows = []
    for r in recs:
        p = os.path.join("advisories", "github-reviewed", r["id"] + ".json")
        os.makedirs(os.path.join(d, os.path.dirname(p)), exist_ok=True)
        json.dump({"id": r["id"], "summary": r.get("summary", ""), "details": r.get("details", "")}, open(os.path.join(d, p), "w"))
        rows.append({"id": r["id"], "published": r["published"], "ecosystems": r["eco"], "packages": r.get("pk", "npm:x"),
                     "cwe_ids": r.get("cwe", ""), "path": p})
    return rows


@t("window bounds are inclusive and npm only")
def _():
    with tempfile.TemporaryDirectory() as d:
        rows = mk_db(d, [
            {"id": "A1", "published": "2027-02-01T00:00:00Z", "eco": "npm", "details": "The cache key does not include the host."},
            {"id": "A2", "published": "2027-07-31T23:59:59Z", "eco": "npm", "details": "A cache stores the user's data."},
            {"id": "A3", "published": "2027-08-01T00:00:00Z", "eco": "npm", "details": "a cache"},
            {"id": "A4", "published": "2027-01-31T10:00:00Z", "eco": "npm", "details": "a cache"},
            {"id": "A5", "published": "2027-03-01T00:00:00Z", "eco": "PyPI", "details": "a cache"},
            {"id": "A6", "published": "2027-03-01T00:00:00Z", "eco": "npm|PyPI", "details": "a cache"},
        ])
        window, cands = BW.build(d, rows, "2027-02-01", "2027-07-31")
        assert [r["id"] for r in window] == ["A1", "A2", "A6"], [r["id"] for r in window]
        assert [c["id"] for c in cands] == ["A1", "A2", "A6"]


@t("advisories without cache words and without a scan reason are not candidates")
def _():
    with tempfile.TemporaryDirectory() as d:
        rows = mk_db(d, [{"id": "B1", "published": "2027-03-01T00:00:00Z", "eco": "npm", "details": "SQL injection in the login form."}])
        window, cands = BW.build(d, rows, "2027-02-01", "2027-07-31")
        assert len(window) == 1 and cands == []


@t("CWE-524 alone makes a candidate with scan reason a")
def _():
    with tempfile.TemporaryDirectory() as d:
        rows = mk_db(d, [{"id": "B2", "published": "2027-03-01T00:00:00Z", "eco": "npm", "details": "Sensitive data in storage.", "cwe": "CWE-524"}])
        _, cands = BW.build(d, rows, "2027-02-01", "2027-07-31")
        assert cands[0]["reason"] == "scan-a"


@t("reasons combine")
def _():
    with tempfile.TemporaryDirectory() as d:
        rows = mk_db(d, [{"id": "B3", "published": "2027-03-01T00:00:00Z", "eco": "npm", "details": "The cache key omits the tenant."}])
        _, cands = BW.build(d, rows, "2027-02-01", "2027-07-31")
        assert cands[0]["reason"] == "scan-b+cache-word", cands


# ---- tabulation ----
def mkcases(n, pk_per=1):
    out = []
    for i in range(n):
        out.append({"case_id": "ADV%d|pkg%d|1" % (i, i // pk_per), "advisory": "ADV%d" % i, "package": "pkg%d" % (i // pk_per),
                    "status": "eligible", "reason": ""})
    return out


def flag(cid, side="V", in_diff="1", file="a.js"):
    return {"case_id": cid, "side": side, "file": file, "in_diff": in_diff, "function": "f", "line": "1", "key": "k", "missing": "m"}


def jud(cid, right, names="no"):
    return {"case_id": cid, "right_place": right, "names_input": names, "reason": "x"}


@t("underpowered below 10 eligible advisories")
def _():
    c = mkcases(9)
    r = TB.compute(c, [flag(x["case_id"]) for x in c], [jud(x["case_id"], "yes", "yes") for x in c])
    b = TB.bar(r, r)
    assert b["verdict"] == "underpowered", b


@t("bar met exactly at the thresholds")
def _():
    c = mkcases(10)  # 10 advisories in 10 packages
    f2 = [flag(x["case_id"]) for x in c[:4]]
    j2 = [jud(x["case_id"], "yes", "yes" if i < 2 else "no") for i, x in enumerate(c[:4])]  # right 4 (40%), names 2 of 4 (50%)
    r2 = TB.compute(c, f2, j2)
    f1 = [flag(x["case_id"]) for x in c[:4]]
    j1 = [jud(x["case_id"], "yes", "yes" if i < 1 else "no") for i, x in enumerate(c[:4])]  # names 1
    r1 = TB.compute(c, f1, j1)
    b = TB.bar(r2, r1)
    assert b["verdict"] == "met", b


@t("bar not met when right place is just under 40%")
def _():
    c = mkcases(10)
    f2 = [flag(x["case_id"]) for x in c[:3]]
    j2 = [jud(x["case_id"], "yes", "yes") for x in c[:3]]
    r2 = TB.compute(c, f2, j2)
    r1 = TB.compute(c, [], [])
    b = TB.bar(r2, r1)
    assert b["verdict"] == "not met" and not b["c1_right_place_40pct_in_4_packages"], b


@t("bar needs 4 packages for right-place hits")
def _():
    c = mkcases(10, pk_per=5)  # two packages only
    f2 = [flag(x["case_id"]) for x in c[:5]]
    j2 = [jud(x["case_id"], "yes", "yes") for x in c[:5]]
    r2 = TB.compute(c, f2, j2)
    r1 = TB.compute(c, [], [])
    b = TB.bar(r2, r1)
    assert b["verdict"] == "not met" and not b["c1_right_place_40pct_in_4_packages"], b


@t("R2 must beat R1 on naming, a tie fails")
def _():
    c = mkcases(10)
    f = [flag(x["case_id"]) for x in c[:4]]
    j = [jud(x["case_id"], "yes", "yes") for x in c[:4]]
    r2 = TB.compute(c, f, j)
    r1 = TB.compute(c, f, j)
    b = TB.bar(r2, r1)
    assert b["verdict"] == "not met" and not b["c4_beats_R1_on_naming"], b


@t("median noise above 5 fails")
def _():
    c = mkcases(10)
    f = [flag(x["case_id"]) for x in c[:4]]
    f += [flag(x["case_id"], in_diff="0", file="n%d.js" % k) for x in c for k in range(6)]
    j = [jud(x["case_id"], "yes", "yes") for x in c[:4]]
    r2 = TB.compute(c, f, j)
    r1 = TB.compute(c, [], [])
    b = TB.bar(r2, r1)
    assert r2["median_noise_per_package"] == 6 and not b["c3_median_noise_le_5"], b


@t("a hit needs a flag in a changed file of the vulnerable version")
def _():
    c = mkcases(2)
    f = [flag(c[0]["case_id"], side="F"), flag(c[1]["case_id"], in_diff="0")]
    r = TB.compute(c, f, [])
    assert r["hit_advisories"] == set()
    assert r["median_noise_per_package"] == 0.5


@t("strong means fewer flags in the fixed version")
def _():
    c = mkcases(2)
    f = [flag(c[0]["case_id"]), flag(c[0]["case_id"], side="F"), flag(c[1]["case_id"]), flag(c[1]["case_id"], side="F"), flag(c[1]["case_id"], side="F")]
    r = TB.compute(c, f, [])
    assert r["hit_advisories"] == {"ADV0", "ADV1"} and r["strong_advisories"] == set()
    f = [flag(c[0]["case_id"])]
    assert TB.compute(c, f, [])["strong_advisories"] == {"ADV0"}


@t("ineligible cases are ignored")
def _():
    c = mkcases(3)
    c[2]["status"] = "ineligible"
    r = TB.compute(c, [flag(c[2]["case_id"])], [])
    assert r["eligible_advisories"] == 2 and r["hit_advisories"] == set()


@t("names_input is ignored unless right place is yes")
def _():
    c = mkcases(2)
    f = [flag(x["case_id"]) for x in c]
    r = TB.compute(c, f, [jud(c[0]["case_id"], "no", "yes"), jud(c[1]["case_id"], "yes", "yes")])
    assert r["names_advisories"] == {"ADV1"}


@t("noise sample is seeded and capped at 20")
def _():
    c = mkcases(5)
    fl = [flag(x["case_id"], in_diff="0", file="n%d.js" % k) for x in c for k in range(10)]
    ids = {x["case_id"] for x in c}
    s1 = TB.noise_sample(fl, ids)
    s2 = TB.noise_sample(list(reversed(fl)), ids)
    assert len(s1) == 20 and s1 == s2


print("%d passed, %d failed" % (passed, failed))
sys.exit(1 if failed else 0)
