"""Stage 0c: merge extract and npm rows, de-duplicate case-insensitively, mark already seen.
usage: python3 s0_merge.py already_seen.txt candidates.csv in1.csv [in2.csv ...]
candidates.csv columns: owner, repo, key, sources, status (pending|already_seen), reason"""
import csv, sys


def main(argv=None):
    argv = argv or sys.argv[1:]
    seen = {l.strip().lower() for l in open(argv[0], encoding="utf8") if l.strip() and not l.startswith("#")}
    merged = {}
    for path in argv[2:]:
        for r in csv.DictReader(open(path, encoding="utf8")):
            key = ("%s/%s" % (r["owner"], r["repo"])).lower()
            if key not in merged:
                merged[key] = {"owner": r["owner"], "repo": r["repo"], "key": key, "sources": []}
            if r["source"] not in merged[key]["sources"]:
                merged[key]["sources"].append(r["source"])
    with open(argv[1], "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["owner", "repo", "key", "sources", "status", "reason"])
        for key in sorted(merged):
            m = merged[key]
            st, why = ("already_seen", "PLAN section 7 / ADDENDUM2") if key in seen else ("pending", "")
            w.writerow([m["owner"], m["repo"], key, ";".join(m["sources"]), st, why])
    print("candidates", len(merged), "already_seen", sum(1 for k in merged if k in seen))


if __name__ == "__main__":
    main()
