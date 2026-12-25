"""Stage 2 of PLAN.md: screen cloned repositories for Flask-Caching / cachetools in non-test source.
usage: python3 stage2_screen.py clones_dir clone_log.csv out_screen.csv"""
import csv
import fnmatch
import os
import sys

EXCLUDED_DIRS = {"tests", "test", "testing", "docs", "examples", "migrations", "node_modules", "venv", ".venv", ".git", "site-packages"}
EXCLUDED_FILES = ["*_test.py", "test_*.py", "conftest.py"]


def non_test_py_files(root):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in EXCLUDED_DIRS]
        for fn in filenames:
            if fn.endswith(".py") and not any(fnmatch.fnmatch(fn, p) for p in EXCLUDED_FILES):
                yield os.path.join(dirpath, fn)


def screen_repo(root):
    fc, ct, lru, n = [], [], 0, 0
    for path in non_test_py_files(root):
        n += 1
        try:
            text = open(path, encoding="utf8", errors="ignore").read()
        except OSError:
            continue
        rel = os.path.relpath(path, root)
        if "flask_caching" in text or "Flask-Caching" in text:
            fc.append(rel)
        if "cachetools" in text:
            ct.append(rel)
        lru += text.count("lru_cache")
    return dict(files_scanned=n, fc_files=len(fc), ct_files=len(ct), lru_cache_uses=lru,
                candidate=bool(fc or ct), fc_examples=" ".join(sorted(fc)[:5]), ct_examples=" ".join(sorted(ct)[:5]))


def main(clones, log, out):
    rows = []
    for r in csv.DictReader(open(log, encoding="utf8")):
        if r["status"] != "ok":
            continue
        res = screen_repo(os.path.join(clones, "%s__%s" % (r["owner"], r["repo"])))
        rows.append(dict(owner=r["owner"], repo=r["repo"], **res))
    fields = ["owner", "repo", "files_scanned", "fc_files", "ct_files", "lru_cache_uses", "candidate", "fc_examples", "ct_examples"]
    with open(out, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)
    print("screened: %d; candidates: %d" % (len(rows), sum(1 for r in rows if r["candidate"])))
    return rows


if __name__ == "__main__":
    main(*sys.argv[1:4])
