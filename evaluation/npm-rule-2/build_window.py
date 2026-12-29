#!/usr/bin/env python3
"""Step 1 of the test run (PLAN.md section 4): the candidate list for the publication window.
usage: python3 build_window.py ADVISORY_DB_DIR ADVISORIES_CSV OUT_DIR START END
ADVISORIES_CSV comes from ../advisory-scan/stage0_snapshot.py run on the pinned database (it excludes withdrawn records).
START and END are dates (YYYY-MM-DD), both inclusive, compared with the advisory's `published` date.
Candidate = an npm advisory in the window that the scan's frozen filter picks (reason a, b or ab) or that matches the cache words.
Writes OUT_DIR/candidates.csv (id,published,packages,reason) and OUT_DIR/window_counts.txt.  Reads nothing but the advisory text."""
import csv
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "advisory-scan"))
import stage1_filter as S1  # noqa: E402  (the scan's frozen filter, imported unchanged)


def is_npm(row):
    return "npm" in (row["ecosystems"] or "").split("|")


def in_window(row, start, end):
    d = (row["published"] or "")[:10]
    return start <= d <= end


def advisory_text(db, row):
    d = json.load(open(os.path.join(db, row["path"]), encoding="utf8"))
    return (d.get("summary") or "") + "\n" + (d.get("details") or "")


def build(db, rows, start, end):
    window = [r for r in rows if is_npm(r) and in_window(r, start, end)]
    out = []
    for r in sorted(window, key=lambda x: x["id"]):
        text = advisory_text(db, r)
        reasons = []
        sc = S1.classify(text, (r["cwe_ids"] or "").split("|"))
        if sc:
            reasons.append("scan-" + sc)
        if S1.CACHE_RX.search(text.lower()):
            reasons.append("cache-word")
        if reasons:
            out.append({"id": r["id"], "published": r["published"][:10], "packages": r["packages"], "reason": "+".join(reasons)})
    return window, out


def main(db, adv_csv, out_dir, start, end):
    rows = list(csv.DictReader(open(adv_csv, encoding="utf8")))
    window, cands = build(db, rows, start, end)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "candidates.csv"), "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, ["id", "published", "packages", "reason"])
        w.writeheader()
        w.writerows(cands)
    msg = "window %s..%s: npm advisories %d, candidates %d" % (start, end, len(window), len(cands))
    open(os.path.join(out_dir, "window_counts.txt"), "w").write(msg + "\n")
    print(msg)


if __name__ == "__main__":
    main(*sys.argv[1:6])
