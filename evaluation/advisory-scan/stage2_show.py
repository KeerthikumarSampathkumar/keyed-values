"""Stage 2 helper of PLAN.md: print the read-set candidates in fixed-size batches, exactly as the plan says I read them
(summary, first 1,500 characters of details, CWE list, package). Does not open any other page.
usage: python3 stage2_show.py ADVISORY_DB_DIR OUT_DIR BATCH_NUMBER [--size 25]"""
import argparse
import csv
import json
import os


def render(db, row, adv):
    d = json.load(open(os.path.join(db, adv["path"]), encoding="utf8"))
    return "### %s | %s | %s | cwe: %s | reason: %s\nSUMMARY: %s\nDETAILS: %s\n" % (
        adv["id"], adv["published"][:10], adv["packages"][:100], adv["cwe_ids"], row["reason"],
        (d.get("summary") or "").strip(), (d.get("details") or "").strip()[:1500].replace("\n", " "))


def batch(db, out, n, size=25):
    adv = {r["id"]: r for r in csv.DictReader(open(os.path.join(out, "advisories.csv"), encoding="utf8"))}
    rows = [r for r in csv.DictReader(open(os.path.join(out, "candidates.csv"), encoding="utf8")) if r["in_read_set"] == "True"]
    rows.sort(key=lambda r: r["id"])
    part = rows[(n - 1) * size: n * size]
    total = (len(rows) + size - 1) // size
    return "BATCH %d of %d (%d candidates)\n\n" % (n, total, len(part)) + "\n".join(render(db, r, adv[r["id"]]) for r in part)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("out")
    ap.add_argument("n", type=int)
    ap.add_argument("--size", type=int, default=25)
    a = ap.parse_args()
    print(batch(a.db, a.out, a.n, a.size))
