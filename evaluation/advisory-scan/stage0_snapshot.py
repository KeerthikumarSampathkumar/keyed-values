"""Stage 0 of PLAN.md: enumerate reviewed advisories from the pinned snapshot; write mechanical fields and denominators.
usage: python3 stage0_snapshot.py ADVISORY_DB_DIR OUT_DIR [--expect-commit SHA] [--since 2022-01-01]"""
import argparse
import csv
import json
import os
import subprocess
import sys
from collections import defaultdict

PINNED = "df91aad44a430352511d51e3ffd36889f47f3d86"
FIELDS = ["id", "published", "year", "ecosystems", "packages", "cwe_ids", "severity", "has_fixed_version", "path"]


def head_commit(db):
    return subprocess.run(["git", "-C", db, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def read_record(path):
    d = json.load(open(path, encoding="utf8"))
    aff = d.get("affected") or []
    pk = []
    fixed = False
    for a in aff:
        p = a.get("package") or {}
        if p.get("name"):
            key = "%s:%s" % (p.get("ecosystem", "?"), p["name"])
            if key not in pk:
                pk.append(key)
        for r in a.get("ranges") or []:
            for e in r.get("events") or []:
                if "fixed" in e:
                    fixed = True
    eco = []
    for k in pk:
        e = k.split(":", 1)[0]
        if e not in eco:
            eco.append(e)
    ds = d.get("database_specific") or {}
    return dict(id=d.get("id", ""), published=d.get("published", ""), year=(d.get("published", "") or "")[:4],
                ecosystems="|".join(eco), packages="|".join(pk), cwe_ids="|".join(ds.get("cwe_ids") or []),
                severity=ds.get("severity", ""), has_fixed_version=fixed, withdrawn=bool(d.get("withdrawn")))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("db")
    ap.add_argument("out")
    ap.add_argument("--expect-commit", default=PINNED)
    ap.add_argument("--since", default="2022-01-01")
    a = ap.parse_args(argv)
    got = head_commit(a.db)
    if got != a.expect_commit:
        sys.exit("REFUSING TO RUN: snapshot is %s, plan pins %s" % (got, a.expect_commit))
    os.makedirs(a.out, exist_ok=True)
    root = os.path.join(a.db, "advisories", "github-reviewed")
    rows, withdrawn, before = [], 0, 0
    for dirpath, _, files in os.walk(root):
        for fn in files:
            if not fn.endswith(".json"):
                continue
            p = os.path.join(dirpath, fn)
            r = read_record(p)
            if r["published"][:10] < a.since:
                before += 1
                continue
            if r.pop("withdrawn"):
                withdrawn += 1
                continue
            r.pop("withdrawn", None)
            r["path"] = os.path.relpath(p, a.db)
            rows.append(r)
    rows.sort(key=lambda r: r["id"])
    with open(os.path.join(a.out, "advisories.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, FIELDS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    den = defaultdict(lambda: [0, set()])
    for r in rows:
        for e in (r["ecosystems"].split("|") if r["ecosystems"] else ["(none)"]):
            k = (e, r["year"])
            den[k][0] += 1
            for pk in r["packages"].split("|"):
                if pk.startswith(e + ":"):
                    den[k][1].add(pk)
    with open(os.path.join(a.out, "denominators.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["ecosystem", "year", "advisories", "distinct_packages"])
        for (e, y), (n, s) in sorted(den.items()):
            w.writerow([e, y, n, len(s)])
    print("commit %s; population %d; withdrawn excluded %d; published before %s (not used) %d" % (got, len(rows), withdrawn, a.since, before))
    return rows


if __name__ == "__main__":
    main()
