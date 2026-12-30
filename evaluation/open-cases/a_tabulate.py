"""Tabulate Part A and score the Part A expectations of PLAN.md section 6 and the usability bar of section 8.
usage: python3 a_tabulate.py status.csv OUT.md"""
import csv
import math
import sys
from collections import Counter

LISTED = {"GHSA-p297-fm68-3q8c", "GHSA-q6f4-qqrg-jv6x", "GHSA-42cr-w2gr-m54q", "GHSA-prfw-69r3-wqxf", "GHSA-m7hp-ffpv-6jhv", "GHSA-rrr2-jcr8-7q3x"}


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    a = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - a) / d, (c + a) / d)


def tabulate(rows):
    c = Counter(r["class"] for r in rows)
    n = len(rows)
    classed = n - c["UNKNOWN"] - c["WITHDRAWN"]
    open_rows = [r for r in rows if r["class"] == "OPEN_LATEST"]
    listed_open = {r["advisory"] for r in open_rows if r["advisory"] in LISTED}
    lo, hi = wilson(c["OPEN_LATEST"], classed)
    ex = [
        ("At least one OPEN_LATEST pair", c["OPEN_LATEST"] >= 1),
        ("At least 3 OPEN_LATEST pairs", c["OPEN_LATEST"] >= 3),
        ("At least 10 UNKNOWN pairs", c["UNKNOWN"] >= 10),
        ("At least 4 of the six listed advisories OPEN_LATEST", len(listed_open) >= 4),
    ]
    bar = classed >= 60 and (c["UNKNOWN"] / n <= 0.4 if n else False)
    md = ["# Part A status\n", "pairs: %d; classes: %s\n" % (n, dict(c)),
          "classed (not UNKNOWN or WITHDRAWN): %d; OPEN_LATEST among classed: %d (Wilson 95%% %.1f%%-%.1f%%; pairs in one package are not independent)\n" % (
              classed, c["OPEN_LATEST"], 100 * lo, 100 * hi),
          "listed no-fixed-event advisories that are OPEN_LATEST: %d of 6 (%s)\n" % (len(listed_open), ", ".join(sorted(listed_open)) or "none"),
          "\n| Expectation | Outcome |\n|---|---|\n"]
    md += ["| %s | %s |\n" % (t, "hit" if ok else "miss") for t, ok in ex]
    md.append("\nUsability bar (>= 60 classed and UNKNOWN <= 40%%): %s\n" % ("met" if bar else "not met"))
    md.append("\n## OPEN_LATEST pairs\n\n| advisory | package | latest | latest date | deprecated | inactive |\n|---|---|---|---|---|---|\n")
    for r in sorted(open_rows, key=lambda r: (r["package"], r["advisory"])):
        md.append("| %s | %s:%s | %s | %s | %s | %s |\n" % (r["advisory"], r["ecosystem"], r["package"], r["latest"], r["latest_date"][:10],
                                                           r["deprecated"][:60], r["inactive"]))
    return "".join(md), dict(c), ex, bar


def main(status, out):
    rows = list(csv.DictReader(open(status, encoding="utf8")))
    text, c, ex, bar = tabulate(rows)
    open(out, "w", encoding="utf8").write(text)
    print(text)


if __name__ == "__main__":
    main(*sys.argv[1:3])
