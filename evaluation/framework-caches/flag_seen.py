#!/usr/bin/env python3
"""Flag candidates whose GitHub repo (owner/repo) appears in earlier studies' result files (PLAN section 2).
  flag_seen.py --candidates resolved.csv --seen FILE [FILE...] --out flagged.csv   (candidates column: repo)"""
import argparse, csv, re

def seen_set(blobs):
    found = set()
    for b in blobs:
        found |= {m.lower().removesuffix(".git") for m in re.findall(r"github\.com/([\w.-]+/[\w.-]+)", b)}
    return found

def flag(rows, blobs):
    s = seen_set(blobs)
    return [dict(r, possibly_seen="yes" if r.get("repo", "").lower() in s else "no") for r in rows]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", required=True); ap.add_argument("--seen", nargs="+", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(a.candidates)))
    out = flag(rows, [open(p, errors="replace").read() for p in a.seen])
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys())); w.writeheader(); w.writerows(out)
    print(sum(r["possibly_seen"] == "yes" for r in out), "possibly seen of", len(out))
