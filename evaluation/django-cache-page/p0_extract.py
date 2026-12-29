"""Part P, step 0 of PLAN.md: list the repositories in the 'Projects' section of the pinned awesome-django README.
usage: python3 p0_extract.py README.md excluded_already_examined.txt out_repos.csv
Section = from the line '## Projects' up to the next line starting with '## '. Every URL in it is logged; GitHub repositories are
de-duplicated by owner/repo (case-insensitive, '.git' and trailing dots dropped, deeper paths reduced to the repository)."""
import csv
import re
import sys

GH = re.compile(r"^https://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+)")
URL = re.compile(r"https?://[^\s)>\]]+")


def section(text, heading="## Projects"):
    lines, out, on = text.splitlines(), [], False
    for ln in lines:
        if ln.strip() == heading:
            on = True
            continue
        if on and ln.startswith("## "):
            break
        if on:
            out.append(ln)
    return "\n".join(out)


def norm(s):
    return re.sub(r"[-_.]+", "-", s.lower())


def extract(text):
    gh, other, keys = [], [], set()
    for u in URL.findall(section(text)):
        m = GH.match(u)
        if not m:
            other.append(u)
            continue
        owner, repo = m.group(1), re.sub(r"\.git$", "", m.group(2)).rstrip(".")
        if not repo:
            other.append(u)
            continue
        k = (owner.lower(), repo.lower())
        if k not in keys:
            keys.add(k)
            gh.append((owner, repo))
    return gh, other


def main(readme, excluded_path, out_csv):
    gh, other = extract(open(readme, encoding="utf8").read())
    excluded = {l.strip() for l in open(excluded_path, encoding="utf8") if l.strip() and not l.startswith("#")}
    rows = [(i + 1, o, r, "already_examined" if norm(r) in excluded or norm(o + "-" + r) in excluded else "pending")
            for i, (o, r) in enumerate(gh)]
    with open(out_csv, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["idx", "owner", "repo", "status"])
        w.writerows(rows)
    print("URLs in section: %d; non-GitHub: %d; distinct GitHub repositories: %d; already_examined: %d; pending: %d" % (
        len(gh) + len(other), len(other), len(rows), sum(1 for r in rows if r[3] == "already_examined"),
        sum(1 for r in rows if r[3] == "pending")))
    for u in other:
        print("non-GitHub, skipped:", u)
    return rows, other


if __name__ == "__main__":
    main(*sys.argv[1:4])
