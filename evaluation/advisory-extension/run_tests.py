"""Acceptance tests for build_sets.py and tabulate_ext.py on MADE-UP data only (no real advisory is used).
usage: python3 -I run_tests.py"""
import csv
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_sets as bs  # noqa: E402
import tabulate_ext as te  # noqa: E402

fails = []


def check(name, cond):
    print(("ok   " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def mk_db(root, items, prefix="FAKE"):
    rows = []
    for i, (summ, det, pk, yr) in enumerate(items):
        aid = "%s-%03d" % (prefix, i)
        p = "advisories/%s.json" % aid
        os.makedirs(os.path.join(root, "advisories"), exist_ok=True)
        json.dump({"id": aid, "summary": summ, "details": det}, open(os.path.join(root, p), "w"))
        rows.append({"id": aid, "published": "%s-05-01T00:00:00Z" % yr, "year": str(yr), "ecosystems": pk.split(":")[0], "packages": pk, "path": p})
    return rows


def wcsv(path, cols, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)


# ---- build_sets
with tempfile.TemporaryDirectory() as t:
    items = [
        ("cache bug", "x", "npm:a", 2023),            # 0 candidate (scan)
        ("Cache poisoning", "x", "npm:b", 2023),      # 1 P, recall sample
        ("memoized value", "x", "PyPI:c", 2024),      # 2 P
        ("caching proxy", "x", "Go:d", 2024),         # 3 P
        ("Vary header ignored", "x", "npm:e", 2024),  # 4 Q
        ("ETag mismatch", "x", "npm:f", 2025),        # 5 Q
        ("uncached thing", "x", "npm:g", 2025),       # 6 neither (not word cache; no B word)
        ("stale data and cache", "x", "npm:h", 2025), # 7 P (cache words win over B)
        ("cdn problem", "x", "npm:i", 2025),          # 8 Q
        ("other users' data", "x", "npm:j", 2025),    # 9 Q (apostrophe form)
        ("a variable", "varying", "npm:k", 2025),     # 10 neither (vary needs word boundary: 'varying' no)
    ]
    rows = mk_db(t, items)
    ids = [r["id"] for r in rows]
    p, a_set, q, sb = bs.build(t, rows, {ids[0]}, [ids[1], ids[2], ids[3], ids[7]], [ids[1]])
    check("P is cache words and not candidate", p == sorted([ids[1], ids[2], ids[3], ids[7]]))
    check("A is P minus recall sample", a_set == sorted([ids[2], ids[3], ids[7]]))
    check("Q is B pattern, not candidate, not in P", q == sorted([ids[4], ids[5], ids[8], ids[9]]))
    check("sample is subset of Q and sorted, size min(N,|Q|)", sb == q)
    try:
        bs.build(t, rows, {ids[0]}, [ids[1], ids[2]], [ids[1]])
        check("mismatch with recall population stops", False)
    except SystemExit:
        check("mismatch with recall population stops", True)
    try:
        bs.build(t, rows, {ids[0]}, [ids[1], ids[2], ids[3], ids[7]], [ids[4]])
        check("recall sample outside P stops", False)
    except SystemExit:
        check("recall sample outside P stops", True)
    # sampling is seeded and reproducible on a larger Q
    big = mk_db(t, [("vary %d" % i, "x", "npm:p%d" % i, 2024) for i in range(400)], "BIG")
    _, _, qb, s1 = bs.build(t, big, set(), [], [])
    _, _, _, s2 = bs.build(t, big, set(), [], [])
    check("sample of 150 reproducible", s1 == s2 and len(s1) == 150 and set(s1) <= set(qb) and s1 == sorted(s1))
    # end to end file writing
    wcsv(os.path.join(t, "adv.csv"), ["id", "published", "year", "ecosystems", "packages", "path"], [[r["id"], r["published"], r["year"], r["ecosystems"], r["packages"], r["path"]] for r in rows])
    wcsv(os.path.join(t, "cand.csv"), ["id"], [[ids[0]]])
    wcsv(os.path.join(t, "pop.csv"), ["id"], [[x] for x in [ids[1], ids[2], ids[3], ids[7]]])
    wcsv(os.path.join(t, "smp.csv"), ["id"], [[ids[1]]])
    bs.main(t, os.path.join(t, "adv.csv"), os.path.join(t, "cand.csv"), os.path.join(t, "pop.csv"), os.path.join(t, "smp.csv"), os.path.join(t, "out"))
    c = list(csv.DictReader(open(os.path.join(t, "out", "census", "candidates.csv"))))
    check("census candidates file format", [x["id"] for x in c] == a_set and set(c[0]) == {"id", "reason", "in_read_set"} and c[0]["in_read_set"] == "True")
    check("broadb population file", [x["id"] for x in csv.DictReader(open(os.path.join(t, "out", "broadb", "population.csv")))] == q)

# ---- wilson
lo, hi = te.wilson(0, 150)
check("wilson 0/150 upper about 2.5%", abs(hi - 0.025) < 0.002 and lo == 0.0)
lo, hi = te.wilson(12, 150)
check("wilson 12/150 about 4.6..13.5%", abs(lo - 0.046) < 0.003 and abs(hi - 0.135) < 0.003)

# ---- tabulate
def adv_row(i, yr, pk):
    return {"id": i, "published": "%d-01-01T00:00:00Z" % yr, "year": str(yr), "ecosystems": pk.split(":")[0], "packages": pk, "path": ""}


adv, scan_l, recall_l, census_l, census_c, b_l, b_c = [], [], [], [], [], [], []
n = 0


def add(bucket, label, kind, om, note, yr, pk, cands=None):
    global n
    n += 1
    i = "T-%03d" % n
    adv.append(adv_row(i, yr, pk))
    bucket.append({"id": i, "label": label, "kind": kind, "omitted": om, "note": note})
    if cands is not None:
        cands.append({"id": i, "reason": "x", "in_read_set": "True"})
    return i


for k in range(6):
    add(scan_l, "K", "leak", "header", "", 2023 + k % 3, "npm:s%d" % k)
add(scan_l, "S", "leak", "user", "borderline: maybe", 2025, "PyPI:s9")
add(scan_l, "N", "", "", "collision:", 2024, "npm:sn")
add(recall_l, "K", "leak", "argument", "", 2024, "Go:r1")
add(recall_l, "N", "", "", "", 2024, "Go:r2")
add(census_l, "S", "leak", "user", "", 2023, "PyPI:c1", census_c)
add(census_l, "K", "poison", "header", "borderline", 2024, "npm:c2", census_c)
add(census_l, "N", "", "", "", 2024, "npm:c3", census_c)
add(census_l, "U", "", "", "", 2024, "npm:c4", census_c)
add(b_l, "N", "", "", "", 2024, "npm:b1", b_c)
add(b_l, "K", "leak", "header", "", 2024, "npm:b2", b_c)
q_ids = [r["id"] for r in b_c] + ["T-900", "T-901"]
r = te.compute(adv, scan_l, recall_l, census_c, census_l, b_c, b_l, q_ids)
check("no problems on clean data", r["problems"] == [] and not r["census_missing"] and not r["broadb_missing"] and not r["broadb_not_in_Q"])
check("E has scan+recall+census K/S only", r["E"]["ks"] == 6 + 1 + 1 + 1 + 1)
check("E excludes study B finds", r["E"]["ks"] == 10 and r["broadb"]["m_B"] == 1)
check("E no-borderline drops two", r["E_no_borderline"]["ks"] == 8)
check("census counts", r["census"]["ks"] == 2 and r["census"]["s"] == 1 and abs(r["census"]["s_share"] - 0.5) < 1e-9 and abs(r["census"]["u_share"] - 0.25) < 1e-9)
check("header most common omitted in E", r["E"]["omitted_top"][0] == ("header", 7))
check("ecosystem package counts", r["E"]["packages_by_ecosystem"]["npm"] == 7 and r["E"]["packages_by_ecosystem"]["PyPI"] == 2 and r["E"]["packages_by_ecosystem"]["Go"] == 1)
check("pypi share", abs(r["E"]["pypi_share"] - 2 / 10) < 1e-9)
check("rule 5 false on tiny data", r["E"]["rules"]["5_dataset_worth_releasing (>=40 advisories and >=20 packages)"] is False)
check("study B estimate and no-rate flag", r["broadb"]["claim_a_rate"] is False and r["broadb"]["Q"] == 4 and r["broadb"]["est_in_Q"] == round(1 * 4 / 2, 1))
check("expectations dict has 10 entries", len(r["expectations"]) == 10)
# problems detected
dup = scan_l + [dict(census_l[0])]
r2 = te.compute(adv, dup, recall_l, census_c, census_l, b_c, b_l, q_ids)
check("overlap detected", any("overlap" in p for p in r2["problems"]))
r3 = te.compute(adv, scan_l, recall_l, census_c, census_l[:-1], b_c, b_l[:-1], q_ids)
check("missing labels detected", len(r3["census_missing"]) == 1 and len(r3["broadb_missing"]) == 1)
r4 = te.compute(adv, scan_l, recall_l, census_c, census_l, b_c, b_l, ["nothing"])
check("sample outside Q detected", len(r4["broadb_not_in_Q"]) == 2)
# rule 3 and 4
many = []
adv2 = []
for y in ("2023", "2024", "2025"):
    for k in range(5):
        i = "Y%s%d" % (y, k)
        adv2.append(adv_row(i, int(y), "npm:y%s%d" % (y, k)))
        many.append({"id": i, "label": "K", "kind": "leak", "omitted": "header" if k < 3 else "user", "note": ""})
st = te.set_stats({a["id"]: a for a in adv2}, {m["id"]: m for m in many})
check("rule 3 true with 5 per year; rule 4 top3", st["rules"]["3_recurring (2023,2024,2025 each >=5)"] and st["rules"]["4_top3_omitted_inputs"] == ["header", "user"])

print("\n%d failed" % len(fails) if fails else "\nall passed")
sys.exit(1 if fails else 0)
