"""Part P, step 2 of PLAN.md: screen cloned repositories for per-view or per-site caching in non-test Python source.
usage: python3 p2_screen.py clones_dir clone_log.csv out_screen.csv"""
import csv
import os
import sys

from p2_screen_base import non_test_py_files

TOKENS = ["cache_page", "UpdateCacheMiddleware", "FetchFromCacheMiddleware", "CacheMiddleware", "cache_control("]


def screen_repo(root):
    counts, files, n = {t: 0 for t in TOKENS}, {t: [] for t in TOKENS}, 0
    for path in non_test_py_files(root):
        n += 1
        try:
            text = open(path, encoding="utf8", errors="ignore").read()
        except OSError:
            continue
        for t in TOKENS:
            c = text.count(t)
            if c:
                counts[t] += c
                files[t].append(os.path.relpath(path, root))
    cand = any(counts.values())
    return dict(files_scanned=n, candidate=cand, **{("n_" + t.strip("(")): counts[t] for t in TOKENS},
                examples=" ".join(sorted({f for t in TOKENS for f in files[t]})[:6]))


def main(clones, log, out):
    rows = []
    for r in csv.DictReader(open(log, encoding="utf8")):
        if r["status"] != "ok":
            continue
        res = screen_repo(os.path.join(clones, "%s__%s" % (r["owner"], r["repo"])))
        rows.append(dict(owner=r["owner"], repo=r["repo"], **res))
    fields = ["owner", "repo", "files_scanned", "candidate"] + ["n_" + t.strip("(") for t in TOKENS] + ["examples"]
    with open(out, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)
    print("screened: %d; candidates: %d" % (len(rows), sum(1 for r in rows if r["candidate"])))
    return rows


if __name__ == "__main__":
    main(*sys.argv[1:4])
