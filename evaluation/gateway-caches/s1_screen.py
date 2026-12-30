"""Stage 1a: mechanical screen of cloned candidates (PLAN section 3 item 4, as amended by ADDENDUM2).
usage: python3 s1_screen.py candidates.csv clone_log.csv clones_dir snapshot_date out_screen.csv out_sample.csv
Reasons: clone_failed, too_large, too_old, licence_not_recognised, archived_banner, duplicate_head, no_cache_hint."""
import csv, datetime, os, random, re, sys

SRC_EXT = {".py", ".ts", ".tsx", ".js", ".mjs", ".cjs", ".go", ".rs", ".java", ".kt", ".cs", ".ex", ".exs", ".gleam",
           ".zig", ".c", ".cc", ".cpp", ".h", ".hpp", ".rb", ".php", ".swift", ".scala", ".blood", ".jl", ".lua"}
SKIP_DIRS = {".git", "node_modules", "vendor", "test", "tests", "__tests__", "spec", "specs", "testdata", "fixtures",
             "docs", "doc", "examples", "example", "dist", "build", "target", ".venv", "venv"}
CACHE = re.compile(r"(semantic[_ -]?cache|response[_ -]?cache|llm[_ -]?cache|prompt[_ -]?cache|cache[_ -]?key|cachekey|cache[_ -]?hit|cached[_ -]?response)", re.I)
MODEL = re.compile(r"(completion|chat|openai|anthropic|embedding|llm|prompt|messages)", re.I)
ARCHIVED = re.compile(r"(\barchived\b|no longer maintained|\bunmaintained\b|read-only|has been moved)", re.I)
LICENCES = [("MIT", r"permission is hereby granted, free of charge"), ("Apache-2.0", r"apache license"),
            ("BSD", r"redistribution and use in source and binary forms"), ("ISC", r"permission to use, copy, modify, and/or distribute"),
            ("AGPL", r"gnu affero general public license"), ("LGPL", r"gnu lesser general public license"),
            ("GPL", r"gnu general public license"), ("MPL-2.0", r"mozilla public license"),
            ("EPL", r"eclipse public license"), ("Unlicense", r"this is free and unencumbered software")]
MAX_FILE = 1_000_000


def licence_of(dest):
    for f in sorted(os.listdir(dest)):
        if re.match(r"(LICEN[CS]E|COPYING)", f, re.I) and os.path.isfile(os.path.join(dest, f)):
            text = open(os.path.join(dest, f), encoding="utf8", errors="ignore").read(20000).lower()
            for name, pat in LICENCES:
                if re.search(pat, text):
                    return name
    return ""


def archived_banner(dest):
    for f in sorted(os.listdir(dest)):
        if re.match(r"readme", f, re.I) and os.path.isfile(os.path.join(dest, f)):
            head = "\n".join(open(os.path.join(dest, f), encoding="utf8", errors="ignore").read().split("\n")[:40])
            m = ARCHIVED.search(head)
            return m.group(0) if m else ""
    return ""


def walk_files(dest, any_text):
    for root, dirs, files in os.walk(dest):
        dirs[:] = [d for d in dirs if d.lower() not in SKIP_DIRS]
        for f in files:
            low = f.lower()
            if "test" in low or "spec" in low:
                continue
            p = os.path.join(root, f)
            try:
                if os.path.getsize(p) > MAX_FILE:
                    continue
            except OSError:
                continue
            if any_text or os.path.splitext(low)[1] in SRC_EXT:
                yield p


def cache_hints(dest):
    def scan(any_text):
        hits = []
        for p in walk_files(dest, any_text):
            try:
                t = open(p, encoding="utf8", errors="strict").read()
            except (UnicodeDecodeError, OSError):
                continue
            if CACHE.search(t) and MODEL.search(t):
                hits.append(os.path.relpath(p, dest))
        return hits
    known = list(walk_files(dest, False))
    return scan(False) if known else scan(True)


def main(argv=None):
    argv = argv or sys.argv[1:]
    cand_path, log_path, clones, snap, out, out_sample = argv
    snap_d = datetime.date.fromisoformat(snap)
    log = {(r["owner"], r["repo"]): r for r in csv.DictReader(open(log_path, encoding="utf8"))}
    rows, heads = [], {}
    for c in csv.DictReader(open(cand_path, encoding="utf8")):
        if c["status"] != "pending":
            continue
        k = (c["owner"], c["repo"])
        L = log.get(k)
        row = dict(owner=c["owner"], repo=c["repo"], clone_status=(L or {}).get("status", "not_cloned"), commit="", commit_date="",
                   age_days="", licence="", archived_banner="", cache_hint="", hint_files="", verdict="no", reason="")
        if not L or L["status"] != "ok":
            row["reason"] = "too_large" if L and L["status"] == "too_large" else "clone_failed"
            rows.append(row)
            continue
        dest = os.path.join(clones, "%s__%s" % k)
        row["commit"], row["commit_date"] = L["commit"], L["commit_date"]
        row["age_days"] = (snap_d - datetime.date.fromisoformat(L["commit_date"][:10])).days
        row["licence"] = licence_of(dest)
        row["archived_banner"] = archived_banner(dest)
        if row["age_days"] > 730:
            row["reason"] = "too_old"
        elif not row["licence"]:
            row["reason"] = "licence_not_recognised"
        elif row["archived_banner"]:
            row["reason"] = "archived_banner"
        elif L["commit"] in heads:
            row["reason"] = "duplicate_head"
        else:
            heads[L["commit"]] = k
            hints = cache_hints(dest)
            row["cache_hint"] = "yes" if hints else "no"
            row["hint_files"] = ";".join(hints[:5])
            if hints:
                row["verdict"] = "yes"
            else:
                row["reason"] = "no_cache_hint"
        rows.append(row)
    fields = list(rows[0].keys()) if rows else ["owner"]
    with open(out, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(rows)
    nohint = sorted((r["owner"], r["repo"]) for r in rows if r["reason"] == "no_cache_hint")
    pick = random.Random(20261230).sample(nohint, min(10, len(nohint)))
    with open(out_sample, "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["owner", "repo", "read_by_hand_result"])
        for o, r in sorted(pick):
            w.writerow([o, r, ""])
    print("screened", len(rows), "qualifying", sum(1 for r in rows if r["verdict"] == "yes"), "no_hint_sample", len(pick))


if __name__ == "__main__":
    main()
