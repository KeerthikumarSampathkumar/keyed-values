"""Acceptance tests for stage 0 and stage 1a scripts, on made-up data only. usage: python3 run_tests.py"""
import csv, http.server, json, os, shutil, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import s0_extract, s0_npm, s0_merge, s1_screen  # noqa: E402

PASS = FAIL = 0


def check(name, cond):
    global PASS, FAIL
    if cond:
        PASS += 1
    else:
        FAIL += 1
        print("FAIL:", name)


def run(*a, cwd=None):
    return subprocess.run(a, capture_output=True, text=True, cwd=cwd, env=dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t"))


def mkrepo(path, files, date="2026-11-01T12:00:00"):
    os.makedirs(path)
    run("git", "init", "-q", cwd=path)
    for name, text in files.items():
        p = os.path.join(path, name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w", encoding="utf8").write(text)
    run("git", "add", "-A", cwd=path)
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t", GIT_AUTHOR_DATE=date + "+00:00", GIT_COMMITTER_DATE=date + "+00:00")
    subprocess.run(["git", "commit", "-q", "-m", "x"], cwd=path, env=env, capture_output=True)
    return run("git", "rev-parse", "HEAD", cwd=path).stdout.strip()


MIT = "MIT License\n\nPermission is hereby granted, free of charge, to any person obtaining a copy"
tmp = tempfile.mkdtemp()
try:
    # ---- heading normalisation and section parsing
    check("heading emoji", s0_extract.norm_heading("## \U0001F525 Top gateways (by stars)") == "top gateways (by stars)")
    check("heading dash suffix", s0_extract.norm_heading("### \U0001F4BE Prompt caching through a gateway \u2014 the money question") == "prompt caching through a gateway")
    check("heading keeps inner hyphen", s0_extract.norm_heading("## Self-hosted open source") == "self-hosted open source")
    check("heading ampersand", s0_extract.norm_heading("## \U0001F3E2 Enterprise & compliance") == "enterprise & compliance")
    md = ["# Title", "## A", "- [x](https://github.com/o1/r1) and https://github.com/o2/r2.git.", "### A sub", "https://github.com/o3/r3/issues/4",
          "## B", "https://github.com/o4/r4", "```", "## Not a heading", "```", "https://github.com/orgs/foo/bar https://github.com/sponsors/x", "## C", "https://github.com/o5/r5"]
    sec = s0_extract.section_texts(md, "A")
    check("section found once", len(sec) == 1)
    urls = s0_extract.urls_in(sec[0])
    check("urls in A incl. sub", urls == [("o1", "r1"), ("o2", "r2"), ("o3", "r3")])
    check("section stops at next same-level heading", "o4" not in sec[0])
    secb = s0_extract.section_texts(md, "B")[0]
    check("code fence heading ignored", len(s0_extract.section_texts(md, "Not a heading")) == 0)
    check("skip owners orgs/sponsors", s0_extract.urls_in(secb) == [("o4", "r4")])
    check("missing section returns empty", s0_extract.section_texts(md, "Z") == [])

    # ---- extract against a fake list repo
    lists = os.path.join(tmp, "lists")
    head = mkrepo(os.path.join(lists, "fake"), {"README.md": "# L\n## Alpha\nhttps://github.com/a/one https://github.com/b/two\n## Beta\nhttps://github.com/c/three\n"})
    cfg = [{"id": "LX", "dir": "fake", "commit": head, "readme": "README.md", "sections": ["Alpha"]}]
    json.dump(cfg, open(os.path.join(tmp, "cfg.json"), "w"))
    out0 = os.path.join(tmp, "ex.csv")
    s0_extract.main([os.path.join(tmp, "cfg.json"), lists, out0])
    rows = list(csv.DictReader(open(out0)))
    check("extract two repos", [(r["owner"], r["repo"]) for r in rows] == [("a", "one"), ("b", "two")])
    check("extract source label", rows[0]["source"] == "LX:Alpha")
    cfg[0]["commit"] = "0" * 40
    json.dump(cfg, open(os.path.join(tmp, "cfg_bad.json"), "w"))
    p = run(sys.executable, os.path.join(HERE, "s0_extract.py"), os.path.join(tmp, "cfg_bad.json"), lists, os.path.join(tmp, "x.csv"))
    check("wrong commit errors", p.returncode != 0 and "pinned" in (p.stderr + p.stdout))
    cfg[0]["commit"] = head
    cfg[0]["sections"] = ["Nope"]
    json.dump(cfg, open(os.path.join(tmp, "cfg_nosec.json"), "w"))
    p = run(sys.executable, os.path.join(HERE, "s0_extract.py"), os.path.join(tmp, "cfg_nosec.json"), lists, os.path.join(tmp, "x.csv"))
    check("missing section errors", p.returncode != 0 and "section not found" in (p.stderr + p.stdout))

    # ---- npm paging against a local fake registry
    pages = {0: {"total": 3, "objects": [{"package": {"links": {"repository": "https://github.com/Npm/One"}}}, {"package": {"links": {"repository": "https://gitlab.com/x/y"}}}]},
             2: {"total": 3, "objects": [{"package": {"links": {"repository": "git+https://github.com/Npm/Three.git"}}}]}}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            import urllib.parse
            q = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)
            start = int(q.get("from", ["0"])[0])
            body = json.dumps(pages.get(start, {"total": 3, "objects": []})).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    outn = os.path.join(tmp, "npm.csv")
    s0_npm.main([os.path.join(tmp, "raw"), outn, "--registry", "http://127.0.0.1:%d/-/v1/search" % srv.server_port, "--size", "2"])
    srv.shutdown()
    nrows = list(csv.DictReader(open(outn)))
    check("npm: github only, both pages, 4 queries", len(nrows) == 8)
    check("npm: .git stripped", ("Npm", "Three") in {(r["owner"], r["repo"]) for r in nrows})
    check("npm: raw pages saved", len(os.listdir(os.path.join(tmp, "raw"))) == 8)

    # ---- merge
    seen = os.path.join(tmp, "seen.txt")
    open(seen, "w").write("# comment\nnpm/one\n")
    outm = os.path.join(tmp, "cand.csv")
    s0_merge.main([seen, outm, out0, outn])
    m = {r["key"]: r for r in csv.DictReader(open(outm))}
    check("merge dedups case-insensitively", len(m) == 4)
    check("merge marks already seen", m["npm/one"]["status"] == "already_seen" and m["npm/three"]["status"] == "pending")
    check("merge joins sources", m["npm/three"]["sources"].count("npm:") == 2 or "npm:keywords:ai-gateway" in m["npm/three"]["sources"])

    # ---- screen
    clones = os.path.join(tmp, "clones")
    os.makedirs(clones)
    good = "def cache_key(messages, model):\n    return hash((model, str(messages)))  # chat completion\n"
    r_good = mkrepo(os.path.join(clones, "o__good"), {"LICENSE": MIT, "README.md": "# good\n", "src/cache.py": good})
    r_old = mkrepo(os.path.join(clones, "o__old"), {"LICENSE": MIT, "src/cache.py": good}, date="2023-01-01T00:00:00")
    r_nolic = mkrepo(os.path.join(clones, "o__nolic"), {"src/cache.py": good})
    r_arch = mkrepo(os.path.join(clones, "o__arch"), {"LICENSE": MIT, "README.md": "# x\nThis project is archived.\n", "src/cache.py": good})
    r_dup = mkrepo(os.path.join(clones, "o__dup"), {"LICENSE": MIT, "README.md": "# good\n", "src/cache.py": good})
    r_nohint = mkrepo(os.path.join(clones, "o__nohint"), {"LICENSE": MIT, "src/app.py": "print('hi')\n"})
    r_testonly = mkrepo(os.path.join(clones, "o__testonly"), {"LICENSE": MIT, "tests/test_cache.py": good, "src/app.py": "x = 1\n"})
    r_blood = mkrepo(os.path.join(clones, "o__blood"), {"LICENSE": MIT, "main.blood": "fn cache_key(prompt) { chat }\n"})
    r_unknown = mkrepo(os.path.join(clones, "o__unknownlang"), {"LICENSE": MIT, "src/main.xyz": "response cache key for chat completion\n"})
    names = ["good", "old", "nolic", "arch", "dup", "nohint", "testonly", "blood", "unknownlang"]
    heads = [r_good, r_old, r_nolic, r_arch, r_dup, r_nohint, r_testonly, r_blood, r_unknown]
    cpath = os.path.join(tmp, "cands.csv")
    with open(cpath, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["owner", "repo", "key", "sources", "status", "reason"])
        for n in names + ["failed"]:
            w.writerow(["o", n, "o/" + n, "", "pending", ""])
        w.writerow(["o", "seen", "o/seen", "", "already_seen", ""])
    lpath = os.path.join(tmp, "log.csv")
    with open(lpath, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(s1_screen_fields := ["owner", "repo", "status", "commit", "commit_date", "license_files", "size_mb", "note"])
        for n, h in zip(names, heads):
            d = run("git", "log", "-1", "--format=%cI", cwd=os.path.join(clones, "o__" + n)).stdout.strip()
            w.writerow(["o", n, "ok", h, d, "LICENSE", "0.1", ""])
        w.writerow(["o", "failed", "clone_failed", "", "", "", "", "x"])
    outs, outsample = os.path.join(tmp, "screen.csv"), os.path.join(tmp, "sample.csv")
    s1_screen.main([cpath, lpath, clones, "2026-12-30", outs, outsample])
    sc = {r["repo"]: r for r in csv.DictReader(open(outs))}
    check("good qualifies", sc["good"]["verdict"] == "yes" and sc["good"]["licence"] == "MIT")
    check("old excluded", sc["old"]["reason"] == "too_old")
    check("no licence excluded", sc["nolic"]["reason"] == "licence_not_recognised")
    check("archived banner excluded", sc["arch"]["reason"] == "archived_banner")
    check("dup head excluded", sc["dup"]["reason"] == "duplicate_head" or sc["good"]["reason"] == "duplicate_head")
    check("no hint excluded", sc["nohint"]["reason"] == "no_cache_hint")
    check("test-only cache not counted", sc["testonly"]["reason"] == "no_cache_hint")
    check("unknown extension falls back to all text", sc["unknownlang"]["verdict"] == "yes")
    check("blood extension scanned", sc["blood"]["verdict"] == "yes")
    check("clone failure reported", sc["failed"]["reason"] == "clone_failed")
    check("already seen not screened", "seen" not in sc)
    samp = list(csv.DictReader(open(outsample)))
    check("sample draws from no-hint only", {r["repo"] for r in samp} <= {"nohint", "testonly"} and len(samp) == 2)
    # licence recogniser
    for name, text in [("Apache-2.0", "Apache License\nVersion 2.0"), ("GPL", "GNU GENERAL PUBLIC LICENSE Version 3"), ("AGPL", "GNU AFFERO GENERAL PUBLIC LICENSE")]:
        d = os.path.join(tmp, "lic_" + name)
        os.makedirs(d)
        open(os.path.join(d, "LICENSE"), "w").write(text)
        check("licence " + name, s1_screen.licence_of(d) == name)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("PASS %d FAIL %d" % (PASS, FAIL))
sys.exit(1 if FAIL else 0)
