"""Stage 1 clone (copy of the Django-study clone script; only this first line was edited, the code is unchanged): shallow-clone each pending repository; log commit, date, licence file names, size, outcome.
usage: python3 stage1_clone.py repos.csv clones_dir clone_log.csv [--base URL] [--workers N] [--timeout S] [--max-mb MB]
Resumes: repositories already in the log are skipped."""
import argparse
import csv
import os
import re
import shutil
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor

FIELDS = ["owner", "repo", "status", "commit", "commit_date", "license_files", "size_mb", "note"]
LOCK = threading.Lock()


def dir_mb(path):
    total = 0
    for root, _, files in os.walk(path):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return total / (1024 * 1024)


def clone_one(owner, repo, clones, base, timeout, max_mb):
    dest = os.path.join(clones, "%s__%s" % (owner, repo))
    row = dict(owner=owner, repo=repo, status="", commit="", commit_date="", license_files="", size_mb="", note="")
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    shutil.rmtree(dest, ignore_errors=True)
    try:
        p = subprocess.run(["git", "clone", "--depth", "1", "--quiet", "%s%s/%s.git" % (base, owner, repo), dest],
                           capture_output=True, text=True, timeout=timeout, env=env)
    except subprocess.TimeoutExpired:
        shutil.rmtree(dest, ignore_errors=True)
        row.update(status="clone_failed", note="timeout")
        return row
    if p.returncode != 0:
        shutil.rmtree(dest, ignore_errors=True)
        row.update(status="clone_failed", note=(p.stderr.strip().splitlines() or ["error"])[-1][:120])
        return row
    mb = dir_mb(dest)
    row["size_mb"] = "%.1f" % mb
    if mb > max_mb:
        shutil.rmtree(dest, ignore_errors=True)
        row.update(status="too_large")
        return row
    row["commit"] = subprocess.run(["git", "-C", dest, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    row["commit_date"] = subprocess.run(["git", "-C", dest, "log", "-1", "--format=%cI"], capture_output=True, text=True).stdout.strip()
    row["license_files"] = " ".join(sorted(f for f in os.listdir(dest) if re.match(r"(LICEN[CS]E|COPYING)", f, re.I)))
    row["status"] = "ok"
    return row


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("repos")
    ap.add_argument("clones")
    ap.add_argument("log")
    ap.add_argument("--base", default="https://github.com/")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--max-mb", type=float, default=600)
    a = ap.parse_args(argv)
    os.makedirs(a.clones, exist_ok=True)
    done = set()
    if os.path.exists(a.log):
        done = {(r["owner"], r["repo"]) for r in csv.DictReader(open(a.log, encoding="utf8"))}
    else:
        with open(a.log, "w", newline="", encoding="utf8") as f:
            csv.DictWriter(f, FIELDS).writeheader()
    todo = [(r["owner"], r["repo"]) for r in csv.DictReader(open(a.repos, encoding="utf8"))
            if r["status"] == "pending" and (r["owner"], r["repo"]) not in done]

    def work(item):
        row = clone_one(item[0], item[1], a.clones, a.base, a.timeout, a.max_mb)
        with LOCK:
            with open(a.log, "a", newline="", encoding="utf8") as f:
                csv.DictWriter(f, FIELDS).writerow(row)
        return row

    with ThreadPoolExecutor(a.workers) as ex:
        rows = list(ex.map(work, todo))
    from collections import Counter
    print("cloned this run:", dict(Counter(r["status"] for r in rows)))
    return rows


if __name__ == "__main__":
    main()
