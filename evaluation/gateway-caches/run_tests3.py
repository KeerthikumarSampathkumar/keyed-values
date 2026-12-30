"""Tests for s2_brief.py on made-up data. usage: python3 run_tests3.py"""
import csv, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s2_brief  # noqa: E402
P = F = 0


def check(n, c):
    global P, F
    if c:
        P += 1
    else:
        F += 1
        print("FAIL:", n)


tmp = tempfile.mkdtemp()
try:
    names = ["Zed/last", "alpha/first", "Beta/second"] + ["x/p%02d" % i for i in range(30)]
    scr = os.path.join(tmp, "screen.csv")
    with open(scr, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["owner", "repo", "commit", "licence", "hint_files", "verdict", "reason"])
        for n in names:
            o, r = n.split("/")
            w.writerow([o, r, "abcdef1234567890", "MIT", "src/c.py", "yes", ""])
        w.writerow(["no", "pe", "1", "MIT", "", "no", "no_cache_hint"])
    clones = os.path.join(tmp, "clones")
    for n in names:
        o, r = n.split("/")
        d = os.path.join(clones, "%s__%s" % (o, r), "src")
        os.makedirs(d)
        body = "\n".join("# line %d" % i for i in range(40)) + "\n"
        body += "def cache_key(model, messages):\n    return sha256(model + str(messages))\n"
        open(os.path.join(d, "c.py"), "w").write(body)
    rows, total = s2_brief.batch_rows(scr, 25, 1)
    check("total counts only qualifying", total == 33)
    check("batch 1 size", len(rows) == 25)
    check("sorted case-insensitive: alpha first", rows[0]["owner"] == "alpha" and rows[1]["owner"] == "Beta")
    rows2, _ = s2_brief.batch_rows(scr, 25, 2)
    check("batch 2 has the rest", len(rows2) == 8)
    check("excluded row never listed", all(r["owner"] != "no" for r in rows + rows2))
    check("batches do not overlap", not ({(r["owner"], r["repo"]) for r in rows} & {(r["owner"], r["repo"]) for r in rows2}))
    out = os.path.join(tmp, "b2.md")
    s2_brief.main([scr, clones, "2", out])
    t = open(out).read()
    check("brief names projects", "## x/p29" in t or "## Zed/last" in t)
    check("brief shows the key line", "def cache_key(model, messages):" in t)
    check("brief shows context after", "return sha256(model + str(messages))" in t)
    check("brief omits far-away lines", "# line 3\n" not in t)
    ex = s2_brief.excerpts(os.path.join(tmp, "nonexistent"))
    check("missing file gives empty", ex == [])
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("PASS %d FAIL %d" % (P, F))
sys.exit(1 if F else 0)
