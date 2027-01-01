#!/usr/bin/env python3
"""Acceptance tests on MADE-UP data only. No real candidate package is touched.
Run: python3 run_tests.py | tee TESTS_OUTPUT.txt"""
import json, os, socket, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import probe, doc_check, redact, flag_seen, p0_candidates as p0, p1_resolve as p1

FAIL = []
def check(name, cond, info=""):
    print(("PASS " if cond else "FAIL ") + name + (f"  {info}" if info and not cond else ""))
    if not cond: FAIL.append(name)

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def scenario(flags):
    port = free_port()
    pr = subprocess.Popen([sys.executable, os.path.join(HERE, "refapp.py"), "--port", str(port)] + flags,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for _ in range(40):
            try: socket.create_connection(("127.0.0.1", port), 0.2).close(); break
            except OSError: time.sleep(0.1)
        return {r["probe"]: r for r in probe.run_all("127.0.0.1", port)}
    finally: pr.kill()

def expect(label, flags, table, default=None, extra=None):
    res = scenario(flags)
    for name in probe.PROBE_NAMES:
        want = table.get(name, default)
        check(f"{label}: {name} -> {want}", res[name]["outcome"] == want, res[name]["outcome"] + " " + res[name]["detail"])
    for k, v in (extra or {}).items():
        check(f"{label}: {k} == {v}", res[k[0]][k[1]] == v, str(res[k[0]][k[1]]))

URL_ONLY = {"query": "separate", "path_case": "separate", "trailing_slash": "separate", "body_post": "not cached"}
expect("S1 url-only", ["--key", "path,query"], URL_ONLY, default="shared")
expect("S2 full key", ["--key", "all", "--cache-post", "--honor-vary"], {}, default="separate")
expect("S3 no cache", ["--no-cache"], {}, default="not cached")
expect("S4 normalised path", ["--key", "path,query", "--lower-path", "--strip-slash"],
       dict(URL_ONLY, path_case="shared", trailing_slash="shared"), default="shared")
expect("S5 gzip stored", ["--key", "path,query", "--gzip"], URL_ONLY, default="shared",
       extra={("accept_encoding", "gzip_to_identity"): True})
expect("S6 vary honoured only", ["--key", "path,query", "--honor-vary"],
       dict(URL_ONLY, vary_honoured="separate"), default="shared")
expect("S7 slash 404", ["--key", "path,query", "--slash-404"], dict(URL_ONLY, trailing_slash="error"), default="shared")
expect("S8 delayed store", ["--key", "path,query", "--store-delay", "0.15"], URL_ONLY, default="shared")
expect("S9 cache POST, body in key", ["--key", "path,query,body", "--cache-post"],
       dict(URL_ONLY, body_post="separate"), default="shared")
res = scenario(["--key", "path,query"])
check("transcript has 3 requests for a classified probe", len(res["authorization"]["transcript"]) == 3)
check("transcript records the Authorization sent", "Bearer tokenB" in json.dumps(res["authorization"]["transcript"]))
check("non-gzip scenario has gzip_to_identity False", res["accept_encoding"]["gzip_to_identity"] is False)

# unreachable app -> error, not crash
port = free_port()
r = probe.run_probe("query", "127.0.0.1", port, "x1")
check("unreachable app -> error", r["outcome"] == "error", r["outcome"])

# doc_check on made-up text
txt = ("Responses are cached by URL.\n\nThe cache key does not include the Authorization header, so do not cache per-user data.\n\n"
       "Install with npm.\n\nSet a cookie to identify the user.\n")
check("doc_check authorization match", len(doc_check.check(txt, "authorization")) == 1)
check("doc_check authorization line recorded", "Authorization" in doc_check.check(txt, "authorization")[0])
check("doc_check cookie match", len(doc_check.check(txt, "cookie")) == 1)
check("doc_check no trailing slash match", doc_check.check(txt, "trailing_slash") == [])
check("doc_check needs co-word", doc_check.check("Use the host option.", "host") == [])
check("doc_check accept-language not matched by accept", doc_check.check("Cache varies by Accept-Language.", "accept") == [])

# p0 extraction on made-up markdown
md = """# Awesome Things
## Caching
- [fastcache](https://github.com/acme/fastcache) - A fast thing.
- [other](https://example.com/other) - Something.
## Auth
- [authlib](https://github.com/acme/authlib) - Login helpers with cache support.
- [logins](https://github.com/acme/logins) - Login helpers.
### Deeper
- [deep](https://github.com/acme/deep): Deep stuff.
# Second top
- [late](https://github.com/acme/late) - nothing here
"""
rows = p0.extract_entries(md, "made-up")
names = [r["name"] for r in rows]
check("p0 keeps entries under a Caching heading", {"fastcache", "other"} <= set(names), str(names))
check("p0 keeps entry whose description says cache", "authlib" in names)
check("p0 drops unrelated entries", "logins" not in names and "late" not in names, str(names))
check("p0 keeps nested entry under Caching? (no: Deeper is under Auth)", "deep" not in names)
check("p0 records section path", rows[0]["section"] == "Awesome Things > Caching")
check("classify github", p0.classify_url("https://github.com/acme/x.git") == ("github", "acme/x"))
check("classify npm scoped", p0.classify_url("https://www.npmjs.com/package/@a/b") == ("npm", "@a/b"))
check("classify pypi", p0.classify_url("https://pypi.org/project/flask-x/") == ("pypi", "flask-x"))
check("classify crates and docs.rs", p0.classify_url("https://docs.rs/tower-x/latest/") == ("crates", "tower-x"))
check("classify other", p0.classify_url("https://example.com/a")[0] == "other")
check("parse npm search order kept",
      p0.parse_npm_search({"objects": [{"package": {"name": "b", "version": "1", "date": "d"}}, {"package": {"name": "a"}}]})[0][0] == "b")
check("parse crates search", p0.parse_crates_search({"crates": [{"name": "c", "max_version": "0.1.0", "updated_at": "2026-01-01"}]})[0][0] == "c")

# p1 on made-up manifests and registry json
with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "package.json"), "w").write('{"name": "made-up-js"}')
    open(os.path.join(d, "pyproject.toml"), "w").write('[project]\nname = "made-up-py"\n')
    open(os.path.join(d, "Cargo.toml"), "w").write('[package]\nname = "made-up-rs"\n')
    check("manifest detection", sorted(p1.detect_manifest(d)) == [("crates", "made-up-rs"), ("npm", "made-up-js"), ("pypi", "made-up-py")])
with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "package.json"), "w").write('{"name": "x", "private": true}')
    check("private npm package skipped", p1.detect_manifest(d) == [])
npm = {"dist-tags": {"latest": "2.0.0"}, "time": {"2.0.0": "2020-06-01T00:00:00Z"}, "readme": "hi"}
check("registry parse npm", p1.parse_registry("npm", npm)["released"] == "2020-06-01")
check("stale rule applies before 2021-01-01", p1.auto_exclusion(p1.parse_registry("npm", npm)) == "stale")
check("stale rule passes 2021-01-01", p1.auto_exclusion({"released": "2021-01-01"}) is None)
pypi = {"info": {"version": "1.0", "description": "d"}, "releases": {"1.0": [{"upload_time": "2024-03-04T00:00:00"}]}}
check("registry parse pypi", p1.parse_registry("pypi", pypi)["released"] == "2024-03-04")
check("registry parse crates", p1.parse_registry("crates", {"crate": {"max_version": "1.2.3", "updated_at": "2025-05-05T00:00:00Z"}})["latest"] == "1.2.3")
good = {"id": "a", "decision": "keep", "reason": "ok", "note": "read README"}
check("decisions valid", p1.validate_decisions([good]) == [])
check("decisions: keep with non-ok reason rejected", p1.validate_decisions([dict(good, reason="stale")]) != [])
check("decisions: exclude needs a reason code", p1.validate_decisions([dict(good, decision="exclude", reason="made_up")]) != [])
check("decisions: note required", p1.validate_decisions([dict(good, note="")]) != [])
kept = [{"source_order": 1, "name": "b%02d" % i} for i in range(30)] + [{"source_order": 0, "name": "a%02d" % i} for i in range(30)]
cap = p1.apply_cap(kept)
check("cap is 40", len(cap) == 40)
check("cap takes all L before any R", all(r["source_order"] == 0 for r in cap[:30]) and cap[30]["source_order"] == 1)

# redact on made-up results
with tempfile.TemporaryDirectory() as d:
    res = os.path.join(d, "results"); os.makedirs(os.path.join(res, "probes")); os.makedirs(os.path.join(res, "apps", "secret-cache-pkg"))
    open(os.path.join(res, "apps", "secret-cache-pkg", "app.js"), "w").write("require('secret-cache-pkg')")
    open(os.path.join(res, "probes", "outcomes.csv"), "w").write("package,probe,outcome\nsecret-cache-pkg,cookie,shared\nplain-pkg,cookie,separate\n")
    open(os.path.join(res, "probes", "secret-cache-pkg.json"), "w").write('{"package": "Secret-Cache-Pkg", "results": []}')
    open(os.path.join(res, "probes", "secret-cache-pkg.applog.txt"), "w").write("listening secret-cache-pkg")
    open(os.path.join(res, "probes", "plain-pkg.json"), "w").write('{"package": "plain-pkg"}')
    open(os.path.join(res, "README_matches.md"), "w").write("secret-cache-pkg says: cache by URL\n")
    pub = os.path.join(d, "public")
    redact.run(res, [("F01", "secret-cache-pkg")], pub)
    allfiles = [os.path.join(r, f) for r, _, fs in os.walk(pub) for f in fs]
    blob = "\n".join(allfiles) + "\n".join(open(f).read() for f in allfiles)
    check("redact: name gone from paths and content", "secret-cache-pkg" not in blob.lower())
    check("redact: ID present in outcomes", "F01,cookie,shared" in open(os.path.join(pub, "probes", "outcomes.csv")).read())
    check("redact: other package untouched", "plain-pkg,cookie,separate" in open(os.path.join(pub, "probes", "outcomes.csv")).read())
    check("redact: probe json renamed to ID", os.path.exists(os.path.join(pub, "probes", "F01.json")))
    check("redact: applog and app folder of mapped package not published",
          not os.path.exists(os.path.join(pub, "apps", "secret-cache-pkg")) and not any(f.endswith("applog.txt") and "F01" in f for f in allfiles))
    check("redact: unrelated package log kept", os.path.exists(os.path.join(pub, "probes", "plain-pkg.json")))
    # a name hidden where redaction cannot reach (binary) must stop the run
    open(os.path.join(res, "probes", "blob.bin"), "wb").write(b"\xff\xfe secret-cache-pkg")
    try: redact.run(res, [("F01", "secret-cache-pkg")], pub); stopped = False
    except SystemExit: stopped = True
    check("redact: binary file stops the run", stopped)
# flag_seen on made-up text
rows = [{"repo": "Acme/FastCache"}, {"repo": "acme/other"}]
fl = flag_seen.flag(rows, ["see https://github.com/acme/fastcache.git and more"])
check("flag_seen flags a repo found in earlier results", fl[0]["possibly_seen"] == "yes" and fl[1]["possibly_seen"] == "no")
print("\nFAILED:" if FAIL else "\nALL PASSED", FAIL if FAIL else "")
sys.exit(1 if FAIL else 0)
