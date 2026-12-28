"""Step 1 of PLAN.md (advisory recall check): build the population P and draw the sample.
usage: python3 sample_recall.py ADVISORY_DB_DIR ADVISORIES_CSV CANDIDATES_CSV OUT_DIR
P = advisories not in candidates.csv whose lowercased summary + newline + details match the scan's cache pattern.
Writes OUT_DIR/population.csv (id), OUT_DIR/candidates.csv (the 150 sampled ids, format read by stage2_show.py) and
a copy of advisories.csv, so that the scan's stage2_show.py can print the batches unchanged."""
import csv
import json
import os
import random
import re
import shutil
import sys

CACHE_RX = re.compile(r"\bcach(e|ed|es|ing)\b|memoiz")
SEED = 20261228
N = 150


def population(db, adv_rows, candidate_ids):
    out = []
    for a in adv_rows:
        if a["id"] in candidate_ids:
            continue
        d = json.load(open(os.path.join(db, a["path"]), encoding="utf8"))
        t = ((d.get("summary") or "") + "\n" + (d.get("details") or "")).lower()
        if CACHE_RX.search(t):
            out.append(a["id"])
    return sorted(out)


def draw(pop, n=N, seed=SEED):
    pop = sorted(pop)
    return sorted(random.Random(seed).sample(pop, min(n, len(pop))))


def main(db, adv_csv, cand_csv, out):
    adv = list(csv.DictReader(open(adv_csv, encoding="utf8")))
    cand = {r["id"] for r in csv.DictReader(open(cand_csv, encoding="utf8"))}
    pop = population(db, adv, cand)
    smp = draw(pop)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "population.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id"])
        for i in pop:
            w.writerow([i])
    with open(os.path.join(out, "candidates.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "reason", "in_read_set"])
        for i in smp:
            w.writerow([i, "sample", "True"])
    shutil.copy(adv_csv, os.path.join(out, "advisories.csv"))
    print("population", len(pop), "sample", len(smp))


if __name__ == "__main__":
    main(*sys.argv[1:5])
