#!/usr/bin/env python3
"""Tabulate the npm rule-2 hold-out test (PLAN.md sections 7 and 8).
usage: python3 -I tabulate_npm2.py R2_DIR R1_DIR OUT_DIR
Each of R2_DIR and R1_DIR holds cases_final.csv, flags.csv and optionally judgements.csv
(case_id,right_place,names_input,reason; names_input is only read when right_place is yes).
Nothing is edited by hand; the bar is computed here."""
import csv
import os
import random
import re
import statistics
import sys
from collections import defaultdict

SEED_NOISE = 20270815
MIN_ELIGIBLE = 10


def read(p):
    with open(p, newline="", encoding="utf8") as f:
        return list(csv.DictReader(f))


def yes(v):
    return str(v).strip().lower() == "yes"


def compute(cases, flags, judg):
    elig = [c for c in cases if c["status"] == "eligible"]
    ids = {c["case_id"] for c in elig}
    nv = defaultdict(int)
    nf = defaultdict(int)
    noise = defaultdict(int)
    for f in flags:
        if f["case_id"] not in ids:
            continue
        if f["side"] == "V":
            if f["in_diff"] == "1":
                nv[(f["case_id"], f["file"])] += 1
            else:
                noise[f["case_id"]] += 1
        else:
            nf[(f["case_id"], f["file"])] += 1
    hit, strong = {}, {}
    for c in elig:
        cid = c["case_id"]
        files = [k[1] for k in nv if k[0] == cid]
        hit[cid] = bool(files)
        strong[cid] = bool(files) and any(nf.get((cid, f), 0) < nv[(cid, f)] for f in files)
    right, names = {}, {}
    if judg is not None:
        for j in judg:
            right[j["case_id"]] = yes(j["right_place"])
            names[j["case_id"]] = yes(j["right_place"]) and yes(j.get("names_input", ""))
    adv = {c["advisory"] for c in elig}
    pk = defaultdict(set)
    for c in elig:
        pk[c["advisory"]].add(c["package"])

    def advs(pred):
        return {c["advisory"] for c in elig if pred(c["case_id"])}
    res = {"cases": len(cases), "eligible_cases": len(elig), "eligible_advisories": len(adv)}
    res["hit_advisories"] = advs(lambda i: hit[i])
    res["strong_advisories"] = advs(lambda i: strong[i])
    res["right_advisories"] = advs(lambda i: hit[i] and right.get(i, False)) if judg is not None else None
    res["names_advisories"] = advs(lambda i: hit[i] and names.get(i, False)) if judg is not None else None
    res["right_packages"] = ({p for a in res["right_advisories"] for p in pk[a]} if judg is not None else None)
    pn = defaultdict(list)
    for c in elig:
        pn[c["package"]].append(noise.get(c["case_id"], 0))
    pkg_noise = {p: statistics.median(v) for p, v in pn.items()}
    res["median_noise_per_package"] = statistics.median(pkg_noise.values()) if pkg_noise else None
    res["pkg_noise"] = pkg_noise
    res["hit"] = hit
    return res


def bar(r2, r1):
    """The usability bar of PLAN.md section 8."""
    n = r2["eligible_advisories"]
    if n < MIN_ELIGIBLE:
        return {"verdict": "underpowered", "reason": "%d eligible test advisories, %d needed" % (n, MIN_ELIGIBLE)}
    if r2["right_advisories"] is None or r1["names_advisories"] is None:
        return {"verdict": "pending judgements"}
    c1 = len(r2["right_advisories"]) >= 0.4 * n and len(r2["right_packages"]) >= 4
    c2 = len(r2["right_advisories"]) > 0 and len(r2["names_advisories"]) >= 0.5 * len(r2["right_advisories"])
    m = r2["median_noise_per_package"]
    c3 = m is not None and m <= 5
    c4 = len(r2["names_advisories"]) > len(r1["names_advisories"])
    return {"verdict": "met" if (c1 and c2 and c3 and c4) else "not met", "c1_right_place_40pct_in_4_packages": c1,
            "c2_names_input_50pct_of_right": c2, "c3_median_noise_le_5": c3, "c4_beats_R1_on_naming": c4}


def noise_sample(flags, ids, n=20):
    rows = [f for f in flags if f["side"] == "V" and f["in_diff"] == "0" and f["case_id"] in ids]
    rows.sort(key=lambda f: (f["case_id"], f["file"], int(f["line"])))
    rng = random.Random(SEED_NOISE)
    return rng.sample(rows, n) if len(rows) > n else rows


def load(d):
    cases = read(os.path.join(d, "cases_final.csv"))
    flags = read(os.path.join(d, "flags.csv"))
    jp = os.path.join(d, "judgements.csv")
    return cases, flags, (read(jp) if os.path.exists(jp) else None)


def main(d2, d1, out):
    c2, f2, j2 = load(d2)
    c1, f1, j1 = load(d1)
    r2 = compute(c2, f2, j2)
    r1 = compute(c1, f1, j1)
    b = bar(r2, r1)
    only = None
    if r2["right_advisories"] is not None and r1["right_advisories"] is not None:
        only = sorted(r2["right_advisories"] - r1["right_advisories"])
    os.makedirs(out, exist_ok=True)
    ids = {c["case_id"] for c in c2 if c["status"] == "eligible"}
    with open(os.path.join(out, "noise_sample.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["case_id", "file", "function", "line", "key", "missing", "kind", "label", "note"])
        for s in noise_sample(f2, ids):
            w.writerow([s["case_id"], s["file"], s["function"], s["line"], s["key"], s["missing"], s.get("kind", ""), "", ""])
    L = ["# Tables (generated by tabulate_npm2.py; nothing edited by hand)", ""]
    ineligible = defaultdict(int)
    for c in c2:
        if c["status"] != "eligible":
            ineligible[re.sub(r"\d+/\d+", "n/m", c["reason"].split(":")[0])] += 1
    L.append("- cases: %d; eligible cases: %d; eligible advisories: %d" % (r2["cases"], r2["eligible_cases"], r2["eligible_advisories"]))
    L.append("- ineligible reasons: %s" % dict(ineligible))
    for name, r in (("R2", r2), ("R1", r1)):
        L.append("- %s: hit advisories %d; strong %d; right place %s; names the omitted input %s; right-place packages %s; median noise per package %s" % (
            name, len(r["hit_advisories"]), len(r["strong_advisories"]),
            "n/a" if r["right_advisories"] is None else len(r["right_advisories"]),
            "n/a" if r["names_advisories"] is None else len(r["names_advisories"]),
            "n/a" if r["right_packages"] is None else len(r["right_packages"]), r["median_noise_per_package"]))
    L.append("- advisories where R2 is right place and R1 is not: %s" % ("n/a" if only is None else (len(only), only)))
    L.append("- bar: %s" % b)
    open(os.path.join(out, "tables.md"), "w", encoding="utf8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main(*sys.argv[1:4])
