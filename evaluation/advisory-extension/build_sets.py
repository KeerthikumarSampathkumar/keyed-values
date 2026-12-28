"""Step 1 of PLAN.md (advisory extension): build the census set A and the Study B population Q and sample.
usage: python3 build_sets.py ADVISORY_DB_DIR ADVISORIES_CSV SCAN_CANDIDATES_CSV RECALL_POPULATION_CSV RECALL_SAMPLE_CSV OUT_DIR
Recomputes P (cache words, not a scan candidate) and stops if it differs from RECALL_POPULATION_CSV.
A = P minus the recall sample ids.  Q = not a scan candidate, not in P, matches pattern B.
Writes OUT_DIR/census/{candidates.csv,advisories.csv} and OUT_DIR/broadb/{population.csv,candidates.csv,advisories.csv};
candidates.csv has the columns id,reason,in_read_set that the scan's stage2_show.py reads."""
import csv
import json
import os
import random
import re
import shutil
import sys

CACHE_RX = re.compile(r"\bcach(e|ed|es|ing)\b|memoiz")
B_RX = re.compile(r"\bvary\b|\betag|\bcdn\b|content delivery|deduplicat|\bstale\b|session (store|storage)|\bkeyed\b|same key|another tenant|other tenants|cross-tenant|other users'|different users|\bttl\b|\blru\b")
SEED_B = 20261229
N_B = 150


def text(db, a):
    d = json.load(open(os.path.join(db, a["path"]), encoding="utf8"))
    return ((d.get("summary") or "") + "\n" + (d.get("details") or "")).lower()


def build(db, adv_rows, cand_ids, recall_pop_ids, recall_sample_ids):
    p, q = [], []
    for a in adv_rows:
        i = a["id"]
        if i in cand_ids:
            continue
        t = text(db, a)
        if CACHE_RX.search(t):
            p.append(i)
        elif B_RX.search(t):
            q.append(i)
    p, q = sorted(p), sorted(q)
    if set(p) != set(recall_pop_ids):
        raise SystemExit("P differs from the recall population: %d vs %d" % (len(p), len(recall_pop_ids)))
    bad = set(recall_sample_ids) - set(p)
    if bad:
        raise SystemExit("recall sample ids not in P: %s" % sorted(bad)[:3])
    a_set = sorted(set(p) - set(recall_sample_ids))
    sample_b = sorted(random.Random(SEED_B).sample(q, min(N_B, len(q))))
    return p, a_set, q, sample_b


def write_cands(path, ids, reason):
    with open(path, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["id", "reason", "in_read_set"])
        for i in ids:
            w.writerow([i, reason, "True"])


def col(path, name="id"):
    return [r[name] for r in csv.DictReader(open(path, encoding="utf8"))]


def main(db, adv_csv, cand_csv, pop_csv, smp_csv, out):
    adv = list(csv.DictReader(open(adv_csv, encoding="utf8")))
    p, a_set, q, sample_b = build(db, adv, set(col(cand_csv)), col(pop_csv), col(smp_csv))
    for sub in ("census", "broadb"):
        os.makedirs(os.path.join(out, sub), exist_ok=True)
        shutil.copy(adv_csv, os.path.join(out, sub, "advisories.csv"))
    write_cands(os.path.join(out, "census", "candidates.csv"), a_set, "census")
    write_cands(os.path.join(out, "broadb", "candidates.csv"), sample_b, "sample_b")
    with open(os.path.join(out, "broadb", "population.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id"])
        for i in q:
            w.writerow([i])
    print("P", len(p), "A", len(a_set), "Q", len(q), "sample_b", len(sample_b))


if __name__ == "__main__":
    main(*sys.argv[1:7])
