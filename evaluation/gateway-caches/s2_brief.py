"""Stage 2 helper: write a reading brief for one batch of qualifying projects. The brief is an aid; classes are decided by reading the code.
usage: python3 s2_brief.py screen_all.csv clones_dir batch_number out.md [--size 25]
Batches: qualifying rows (verdict yes) sorted by owner then repo, case-insensitive, taken in blocks of --size, numbered from 1."""
import argparse, csv, os, re

CACHE = re.compile(r"(semantic[_ -]?cache|response[_ -]?cache|llm[_ -]?cache|prompt[_ -]?cache|cache[_ -]?key|cachekey|cache[_ -]?hit|cached[_ -]?response)", re.I)
KEYISH = re.compile(r"(hash|sha\d*|md5|digest|fingerprint|key|namespace|tenant|user|org)", re.I)
MAX_LINES_PER_FILE = 60
CONTEXT = 3


def batch_rows(screen_path, size, number):
    rows = [r for r in csv.DictReader(open(screen_path, encoding="utf8")) if r["verdict"] == "yes"]
    rows.sort(key=lambda r: (r["owner"].lower(), r["repo"].lower()))
    return rows[size * (number - 1): size * number], len(rows)


def excerpts(path):
    try:
        lines = open(path, encoding="utf8", errors="strict").read().split("\n")
    except (UnicodeDecodeError, OSError):
        return []
    keep = set()
    for i, line in enumerate(lines):
        if CACHE.search(line):
            keep.update(range(max(0, i - CONTEXT), min(len(lines), i + CONTEXT + 1)))
    out, prev = [], None
    for i in sorted(keep):
        if prev is not None and i != prev + 1:
            out.append("   ...")
        out.append("%5d  %s" % (i + 1, lines[i][:200]))
        prev = i
        if len(out) >= MAX_LINES_PER_FILE:
            out.append("   [truncated]")
            break
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("screen")
    ap.add_argument("clones")
    ap.add_argument("batch", type=int)
    ap.add_argument("out")
    ap.add_argument("--size", type=int, default=25)
    a = ap.parse_args(argv)
    rows, total = batch_rows(a.screen, a.size, a.batch)
    with open(a.out, "w", encoding="utf8") as f:
        f.write("# Reading brief, batch %d (%d projects of %d qualifying)\n\n" % (a.batch, len(rows), total))
        for r in rows:
            d = os.path.join(a.clones, "%s__%s" % (r["owner"], r["repo"]))
            f.write("## %s/%s\n\ncommit %s, licence %s, hint files: %s\n\n" % (r["owner"], r["repo"], r["commit"][:10], r["licence"], r["hint_files"] or "-"))
            for rel in [x for x in r["hint_files"].split(";") if x]:
                f.write("### %s\n```\n%s\n```\n\n" % (rel, "\n".join(excerpts(os.path.join(d, rel))) or "(no cache-term lines)"))
    print("batch", a.batch, "projects", len(rows), "of", total)


if __name__ == "__main__":
    main()
