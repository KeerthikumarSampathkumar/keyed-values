"""Acceptance tests for the recall-check scripts, on made-up data only. usage: python3 run_tests.py"""
import csv
import json
import os
import tempfile

import sample_recall as S
import tabulate_recall as T

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def mk(db, i, summary, details):
    p = "advisories/%s.json" % i
    os.makedirs(os.path.join(db, "advisories"), exist_ok=True)
    json.dump({"summary": summary, "details": details}, open(os.path.join(db, p), "w"))
    return {"id": i, "path": p}


with tempfile.TemporaryDirectory() as td:
    db = os.path.join(td, "db")
    rows = [mk(db, "A1", "Cached thing", "stored in the cache"), mk(db, "A2", "no mention", "nothing here"),
            mk(db, "A3", "Candidate", "cache key omits user"), mk(db, "A4", "Memoized", "memoization used"),
            mk(db, "A5", "CACHING", "x"), mk(db, "A6", "cacheable?", "the word cachexyz does not count")]
    pop = S.population(db, rows, {"A3"})
    check("population excludes candidates and non-cache", pop == ["A1", "A4", "A5"])
    check("population is sorted", pop == sorted(pop))
    check("no 'cachexyz' false match", "A6" not in pop)
    big = ["I%03d" % k for k in range(856)]
    s1, s2 = S.draw(big), S.draw(list(reversed(big)))
    check("sample size 150", len(s1) == 150)
    check("sample deterministic and independent of input order", s1 == s2)
    check("sample sorted and unique", s1 == sorted(set(s1)))
    check("small population gives whole population", S.draw(["x", "y"]) == ["x", "y"])
    # end-to-end writer
    adv_csv = os.path.join(td, "advisories.csv")
    with open(adv_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "path"])
        w.writeheader()
        w.writerows(rows)
    cand_csv = os.path.join(td, "cand.csv")
    open(cand_csv, "w").write("id,reason,in_read_set\nA3,b,True\n")
    out = os.path.join(td, "out")
    S.main(db, adv_csv, cand_csv, out)
    check("writes population, candidates, advisories",
          all(os.path.exists(os.path.join(out, f)) for f in ("population.csv", "candidates.csv", "advisories.csv")))
    got = list(csv.DictReader(open(os.path.join(out, "candidates.csv"))))
    check("candidates format for stage2", got and set(got[0]) == {"id", "reason", "in_read_set"} and got[0]["in_read_set"] == "True")

lo, hi = T.wilson(0, 150)
check("wilson 0/150 lower is 0", abs(lo) < 1e-12)
check("wilson 0/150 upper is about 0.025", abs(hi - 0.02497) < 1e-4)
lo, hi = T.wilson(15, 150)
check("wilson 15/150 around 0.0615 to 0.1587", abs(lo - 0.0615) < 2e-3 and abs(hi - 0.1587) < 2e-3)
check("recall 122 and 0 missed is 1", T.recall(122, 0) == 1.0)
check("recall 122 and 122 missed is 0.5", abs(T.recall(122, 122) - 0.5) < 1e-12)
check("rule 1 at 0.70", T.rule(0.70).startswith("1"))
check("rule 2 at 0.69", T.rule(0.69).startswith("2"))
check("rule 2 at 0.50", T.rule(0.50).startswith("2"))
check("rule 3 below 0.50", T.rule(0.49).startswith("3"))
ids = ["s%d" % k for k in range(150)]
labels = {i: {"label": "N", "kind": "", "omitted": ""} for i in ids}
for i in ids[:15]:
    labels[i] = {"label": "K", "kind": "leak", "omitted": "header"}
labels[ids[20]] = {"label": "U", "kind": "", "omitted": ""}
r = T.tabulate(856, ids, labels, 122)
check("m is 15", r["m_KS"] == 15)
check("estimated missed 85.6", abs(r["est_missed"] - 85.6) < 0.05)
check("recall point 0.588", abs(r["recall_point"] - 0.588) < 1e-3)
check("rule 2 chosen", r["rule"].startswith("2"))
check("omitted counted", r["omitted"] == {"header": 15})
check("u share", abs(r["u_share"] - 1 / 150) < 1e-3)
r0 = T.tabulate(856, ids, {i: {"label": "N", "kind": "", "omitted": ""} for i in ids}, 122)
check("m=0 gives recall 1 and rule 1", r0["recall_point"] == 1.0 and r0["rule"].startswith("1"))
print("FAILED: %s" % fails if fails else "ALL PASSED")
raise SystemExit(1 if fails else 0)
