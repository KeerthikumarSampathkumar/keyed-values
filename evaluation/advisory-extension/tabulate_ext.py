"""Steps 4 to 6 of PLAN.md (advisory extension): tables, expectations and decision rules from the labels. Labels are never changed here.
usage: python3 tabulate_ext.py ADVISORIES_CSV SCAN_LABELS RECALL_LABELS CENSUS_DIR BROADB_DIR OUT_DIR
CENSUS_DIR and BROADB_DIR each hold candidates.csv (ids to read) and labels.csv (id,label,kind,omitted,note);
BROADB_DIR also holds population.csv (Q). Writes OUT_DIR/tables_ext.md and OUT_DIR/ks_extended.csv."""
import csv
import math
import os
import sys
from collections import Counter, defaultdict

Z = 1.96
SCAN_KS, SCAN_S = 122, 21


def load(p):
    return list(csv.DictReader(open(p, encoding="utf8")))


def wilson(m, n, z=Z):
    if n == 0:
        return (0.0, 1.0)
    p = m / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, (c - h) / d), min(1.0, (c + h) / d))


def is_ks(r):
    return r["label"] in ("K", "S")


def is_border(r):
    return "borderline" in (r.get("note") or "").lower()


def set_stats(adv_by_id, L, borderline_out=False):
    ids = [i for i, r in L.items() if is_ks(r) and not (borderline_out and is_border(r))]
    by_year = Counter(adv_by_id[i]["year"] for i in ids)
    pk_by_eco, allpk = defaultdict(set), set()
    for i in ids:
        for pk in adv_by_id[i]["packages"].split("|"):
            if pk:
                pk_by_eco[pk.split(":", 1)[0]].add(pk)
                allpk.add(pk)
    n = len(allpk)
    omitted = Counter(L[i]["omitted"] for i in ids if L[i]["omitted"]).most_common()
    eco = {e: len(s) for e, s in sorted(pk_by_eco.items(), key=lambda x: (-len(x[1]), x[0]))}
    pypi = len(pk_by_eco.get("PyPI", ()))
    return {
        "ks": len(ids), "packages": n, "by_year": dict(sorted(by_year.items())),
        "packages_by_ecosystem": eco, "pypi_share": (pypi / n) if n else 0.0,
        "omitted_top": omitted, "kind": dict(Counter(L[i]["kind"] for i in ids if L[i]["kind"])),
        "s_count": sum(1 for i in ids if L[i]["label"] == "S"),
        "rules": {
            "1_python_relevant (PyPI >= 30% of packages)": (pypi / n >= 0.30) if n else False,
            "2_static_rule_ecosystems (>=10 packages)": [e for e, k in eco.items() if k >= 10],
            "3_recurring (2023,2024,2025 each >=5)": all(by_year.get(y, 0) >= 5 for y in ("2023", "2024", "2025")),
            "4_top3_omitted_inputs": [k for k, _ in omitted[:3]],
            "5_dataset_worth_releasing (>=40 advisories and >=20 packages)": len(ids) >= 40 and n >= 20,
        },
    }


def compute(adv, scan_l, recall_l, census_c, census_l, b_c, b_l, q_ids):
    A = {r["id"]: r for r in adv}
    S = {r["id"]: r for r in scan_l}
    R = {r["id"]: r for r in recall_l}
    C = {r["id"]: r for r in census_l}
    B = {r["id"]: r for r in b_l}
    c_ids = {r["id"] for r in census_c}
    b_ids = {r["id"] for r in b_c}
    res = {"problems": []}
    for name, a, b in (("scan/recall", S, R), ("scan/census", S, C), ("recall/census", R, C), ("scan/broadb", S, B), ("recall/broadb", R, B), ("census/broadb", C, B)):
        if set(a) & set(b):
            res["problems"].append("overlap " + name)
    res["census_missing"] = sorted(c_ids - set(C))
    res["census_extra"] = sorted(set(C) - c_ids)
    res["broadb_missing"] = sorted(b_ids - set(B))
    res["broadb_extra"] = sorted(set(B) - b_ids)
    res["broadb_not_in_Q"] = sorted(b_ids - set(q_ids))
    for nm, d in (("scan", S), ("recall", R), ("census", C), ("broadb", B)):
        miss = sorted(i for i in d if i not in A)
        if miss:
            res["problems"].append("%s ids not in advisories.csv: %s" % (nm, miss[:3]))
    E = {}
    E.update(S), E.update(R), E.update(C)
    res["E_size_labels"] = len(E)
    res["E"] = set_stats(A, E)
    res["E_no_borderline"] = set_stats(A, E, True)
    res["scan_only"] = set_stats(A, S)
    cks = [r for r in C.values() if is_ks(r)]
    res["census"] = {
        "read": len(C), "labels": dict(Counter(r["label"] for r in C.values())), "ks": len(cks),
        "s": sum(1 for r in cks if r["label"] == "S"),
        "s_share": (sum(1 for r in cks if r["label"] == "S") / len(cks)) if cks else 0.0,
        "u_share": (sum(1 for r in C.values() if r["label"] == "U") / len(C)) if C else 0.0,
        "borderline": sum(1 for r in C.values() if is_border(r)),
    }
    n = len(B)
    m = sum(1 for r in B.values() if is_ks(r))
    lo, hi = wilson(m, n)
    q = len(q_ids)
    res["broadb"] = {
        "sample": n, "Q": q, "m_B": m, "labels": dict(Counter(r["label"] for r in B.values())),
        "share_ci95": (round(lo, 4), round(hi, 4)),
        "est_in_Q": round(m * q / n, 1) if n else 0.0,
        "est_in_Q_ci95": (round(lo * q, 1), round(hi * q, 1)),
        "claim_a_rate": m >= 3,
        "u_share": (sum(1 for r in B.values() if r["label"] == "U") / n) if n else 0.0,
        "omitted": dict(Counter(r["omitted"] for r in B.values() if is_ks(r))),
    }
    e, cn, bb = res["E"], res["census"], res["broadb"]
    nonpypi5 = [k for k, v in e["packages_by_ecosystem"].items() if k != "PyPI" and v >= 5]
    top_h = e["omitted_top"][0][0] == "header" if e["omitted_top"] else False
    res["expectations"] = {
        "census K/S in 38..80": 38 <= cn["ks"] <= 80,
        "E >= 170 advisories": e["ks"] >= 170,
        "header most common omitted input in E": top_h,
        "PyPI share of packages in E <= 25%": e["pypi_share"] <= 0.25,
        ">=3 non-PyPI ecosystems with >=5 packages in E": len(nonpypi5) >= 3,
        "S share of census finds > scan's 21/122": cn["s_share"] > SCAN_S / SCAN_KS,
        "Study B finds >= 1 K/S": bb["m_B"] >= 1,
        "m_B <= 3": bb["m_B"] <= 3,
        "U <= 10% in both studies": cn["u_share"] <= 0.10 and bb["u_share"] <= 0.10,
        "rule 3 holds on E without borderline": res["E_no_borderline"]["rules"]["3_recurring (2023,2024,2025 each >=5)"],
    }
    res["nonpypi_ecosystems_5plus"] = nonpypi5
    return res


def main(adv_csv, scan_lab, recall_lab, census_dir, broadb_dir, out):
    adv = load(adv_csv)
    r = compute(adv, load(scan_lab), load(recall_lab), load(os.path.join(census_dir, "candidates.csv")),
                load(os.path.join(census_dir, "labels.csv")), load(os.path.join(broadb_dir, "candidates.csv")),
                load(os.path.join(broadb_dir, "labels.csv")), [x["id"] for x in load(os.path.join(broadb_dir, "population.csv"))])
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "tables_ext.md"), "w", encoding="utf8") as f:
        f.write("# Tables (generated by tabulate_ext.py; labels not changed)\n\n")
        for k, v in r.items():
            if isinstance(v, dict) and k in ("E", "E_no_borderline", "scan_only"):
                f.write("\n## %s\n\n" % k)
                for k2, v2 in v.items():
                    if k2 != "rules":
                        f.write("- **%s**: %s\n" % (k2, v2))
                f.write("\nRules:\n\n")
                for k2, v2 in v["rules"].items():
                    f.write("- %s: **%s**\n" % (k2, v2))
            elif isinstance(v, dict):
                f.write("\n## %s\n\n" % k)
                for k2, v2 in v.items():
                    f.write("- **%s**: %s\n" % (k2, v2))
            else:
                f.write("- **%s**: %s\n" % (k, v))
    A = {x["id"]: x for x in adv}
    rows = []
    for tag, path in (("scan", scan_lab), ("recall", recall_lab), ("census", os.path.join(census_dir, "labels.csv"))):
        for x in load(path):
            if is_ks(x):
                rows.append((x["id"], tag, A[x["id"]]["published"][:10], A[x["id"]]["ecosystems"], A[x["id"]]["packages"], x["label"], x["kind"], x["omitted"], x["note"]))
    with open(os.path.join(out, "ks_extended.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["id", "source", "published", "ecosystems", "packages", "label", "kind", "omitted", "note"])
        for row in sorted(rows):
            w.writerow(row)
    print(open(os.path.join(out, "tables_ext.md"), encoding="utf8").read())
    return r


if __name__ == "__main__":
    main(*sys.argv[1:7])
