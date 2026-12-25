"""Stage 0 of PLAN.md: extract the repositories named in the pinned README, apply the advance exclusion.
usage: python3 stage0_extract.py README.md excluded_already_examined.txt out_repos.csv"""
import csv
import re
import sys

RX = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")


def norm(s):
    return re.sub(r"[-_.]+", "-", s.lower())


def extract(text):
    out, keys = [], set()
    for owner, repo in RX.findall(text):
        repo = re.sub(r"\.git$", "", repo).rstrip(".")
        if not repo:
            continue
        k = (owner.lower(), repo.lower())
        if k in keys:
            continue
        keys.add(k)
        out.append((owner, repo))
    return out


def load_excluded(path):
    out = set()
    for line in open(path, encoding="utf8"):
        line = line.strip()
        if line and not line.startswith("#"):
            out.add(line)
    return out


def status(owner, repo, excluded):
    return "already_examined" if norm(repo) in excluded or norm(owner + "-" + repo) in excluded else "pending"


def main(readme, excluded_path, out_csv):
    repos = extract(open(readme, encoding="utf8").read())
    excluded = load_excluded(excluded_path)
    rows = [(i + 1, o, r, status(o, r, excluded)) for i, (o, r) in enumerate(repos)]
    with open(out_csv, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["idx", "owner", "repo", "status"])
        w.writerows(rows)
    print("distinct repositories: %d; already_examined: %d; pending: %d" % (
        len(rows), sum(1 for r in rows if r[3] == "already_examined"), sum(1 for r in rows if r[3] == "pending")))
    return rows


if __name__ == "__main__":
    main(*sys.argv[1:4])
