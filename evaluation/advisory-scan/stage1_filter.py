"""Stage 1 of PLAN.md: the frozen filter, and the choice of which candidates are read.
usage: python3 stage1_filter.py ADVISORY_DB_DIR advisories.csv OUT_DIR"""
import csv
import json
import os
import random
import re
import sys

CACHE_PATTERN = r"\bcach(e|ed|es|ing)\b|memoiz"
SCOPE_PATTERN = (r"cache[ -_]?key|key (does not|doesn't|did not|didn't|omit|omits|omitted|ignore|ignores|ignored|lack|lacks|lacked|missing|without)"
                 r"|(does not|doesn't|did not|didn't|fail|fails|failed|failing) to (include|vary|account|consider|differentiate)"
                 r"|\bvary\b|shared cache|cache poison|cache deception|(other|another|different) (user|users|tenant|tenants|account|accounts|role|roles)"
                 r"|cross[- ](tenant|user|account)|collid|collision|served (from|out of) (the )?cache|(another|other|different) (user|tenant)'s")
CACHE_RX = re.compile(CACHE_PATTERN)
SCOPE_RX = re.compile(SCOPE_PATTERN)
CAP = 400
SEED = 20261225


def classify(text, cwe_ids):
    """Return '' (not a candidate), 'a', 'b' or 'ab'."""
    t = text.lower()
    a = "CWE-524" in cwe_ids
    b = bool(CACHE_RX.search(t) and SCOPE_RX.search(t))
    return ("a" if a else "") + ("b" if b else "")


def choose_read_set(rows, cap=CAP, seed=SEED):
    """rows: list of (id, reason). All 'a' are read; 'b'-only are sampled (seeded shuffle of id-sorted list) to fill cap."""
    rows = sorted(rows)
    a_ids = [i for i, r in rows if "a" in r]
    b_only = [i for i, r in rows if r == "b"]
    if len(rows) <= cap:
        return set(i for i, _ in rows)
    rnd = random.Random(seed)
    rnd.shuffle(b_only)
    room = max(0, cap - len(a_ids))
    return set(a_ids) | set(b_only[:room])


def main(db, adv_csv, out):
    os.makedirs(out, exist_ok=True)
    cands = []
    n = 0
    for r in csv.DictReader(open(adv_csv, encoding="utf8")):
        n += 1
        d = json.load(open(os.path.join(db, r["path"]), encoding="utf8"))
        text = (d.get("summary") or "") + "\n" + (d.get("details") or "")
        reason = classify(text, r["cwe_ids"].split("|"))
        if reason:
            cands.append((r["id"], reason))
    read = choose_read_set(cands)
    with open(os.path.join(out, "candidates.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["id", "reason", "in_read_set"])
        for i, r in sorted(cands):
            w.writerow([i, r, i in read])
    from collections import Counter
    c = Counter(r for _, r in cands)
    print("advisories %d; candidates %d (a only %d, b only %d, both %d); to read %d" % (n, len(cands), c["a"], c["b"], c["ab"], len(read)))
    return cands, read


if __name__ == "__main__":
    main(*sys.argv[1:4])
