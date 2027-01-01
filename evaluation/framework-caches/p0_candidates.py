#!/usr/bin/env python3
"""Stage 0: build the candidate list (PLAN section 3).
  lists:    python3 p0_candidates.py lists --dir CLONES --out candidates_L.csv
  registry: python3 p0_candidates.py registry --raw RAWDIR --out candidates_R.csv
Pure parsing functions are tested on made-up input in run_tests.py."""
import argparse, csv, datetime, json, os, re, subprocess, sys, urllib.parse, urllib.request

LISTS = {"awesome-django": "https://github.com/wsvincent/awesome-django",
         "awesome-flask": "https://github.com/humiaozuzu/awesome-flask",
         "awesome-fastapi": "https://github.com/mjhea0/awesome-fastapi",
         "awesome-nodejs": "https://github.com/sindresorhus/awesome-nodejs",
         "awesome-rust": "https://github.com/rust-unofficial/awesome-rust"}
NPM_QUERIES = [f"{f} cache middleware" for f in ["express", "koa", "fastify", "hapi"]]
CRATES_QUERY = "cache middleware"
ENTRY = re.compile(r"^\s*[-*+]\s+\[([^\]]+)\]\((https?://[^)\s]+)\)\s*(?:[-\u2013\u2014:]\s*)?(.*)$")
HEAD = re.compile(r"^(#{1,6})\s+(.*)$")
CACH = re.compile(r"cach", re.I)          # matches cache, caching, cached (addendum 2)

def extract_entries(md, source):
    stack, rows = [], []
    for line in md.splitlines():
        h = HEAD.match(line)
        if h:
            lvl = len(h.group(1)); stack = [x for x in stack if x[0] < lvl] + [(lvl, h.group(2).strip())]
            continue
        m = ENTRY.match(line)
        if not m: continue
        name, url, desc = m.groups()
        sections = " > ".join(t for _, t in stack)
        if CACH.search(desc) or CACH.search(sections):
            rows.append({"source": source, "section": sections, "name": name.strip(), "url": url, "desc": desc.strip()})
    return rows

def classify_url(url):
    u = urllib.parse.urlparse(url); p = [x for x in u.path.split("/") if x]
    h = u.netloc.lower().removeprefix("www.")
    if h == "github.com" and len(p) >= 2: return "github", f"{p[0]}/{p[1]}".removesuffix(".git")
    if h == "npmjs.com" and len(p) >= 2 and p[0] == "package": return "npm", "/".join(p[1:])
    if h == "pypi.org" and len(p) >= 2 and p[0] == "project": return "pypi", p[1]
    if h == "crates.io" and len(p) >= 2 and p[0] == "crates": return "crates", p[1]
    if h == "docs.rs" and p: return "crates", p[0]
    return "other", url

def parse_npm_search(j):
    return [(o["package"]["name"], o["package"].get("version", ""), o["package"].get("date", "")) for o in j.get("objects", [])]

def parse_crates_search(j):
    return [(c["name"], c.get("max_version", ""), c.get("updated_at", "")) for c in j.get("crates", [])]

def get(url, ua="keyed-values-framework-caches-study (research; contact via github KeerthikumarSampathkumar)"):
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    return urllib.request.urlopen(req, timeout=30).read().decode()

def cmd_lists(a):
    rows, log = [], []
    for name, url in LISTS.items():
        d = os.path.join(a.dir, name)
        if not os.path.isdir(d): subprocess.check_call(["git", "clone", "-q", "--depth", "1", url, d])
        sha = subprocess.check_output(["git", "-C", d, "rev-parse", "HEAD"], text=True).strip()
        md = open(os.path.join(d, "README.md"), encoding="utf-8", errors="replace").read()
        got = extract_entries(md, name); log.append((name, sha, len(got)))
        rows += got
    write(a.out, rows, ["source", "section", "name", "url", "desc"])
    for l in log: print("LIST", *l)

def cmd_registry(a):
    os.makedirs(a.raw, exist_ok=True); rows = []
    today = datetime.date.today().isoformat()
    for q in NPM_QUERIES:
        raw = get("https://registry.npmjs.org/-/v1/search?" + urllib.parse.urlencode({"text": q, "size": 25}))
        open(os.path.join(a.raw, f"npm_{q.replace(' ', '_')}_{today}.json"), "w").write(raw)
        for rank, (n, v, d) in enumerate(parse_npm_search(json.loads(raw)), 1):
            rows.append({"source": f"npm:{q}", "rank": rank, "name": n, "version": v, "date": d, "eco": "npm"})
    raw = get("https://crates.io/api/v1/crates?" + urllib.parse.urlencode({"q": CRATES_QUERY, "sort": "downloads", "per_page": 25}))
    open(os.path.join(a.raw, f"crates_{today}.json"), "w").write(raw)
    for rank, (n, v, d) in enumerate(parse_crates_search(json.loads(raw)), 1):
        rows.append({"source": f"crates:{CRATES_QUERY}", "rank": rank, "name": n, "version": v, "date": d, "eco": "crates"})
    write(a.out, rows, ["source", "rank", "name", "version", "date", "eco"])

def write(path, rows, cols):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="c", required=True)
    l = sp.add_parser("lists"); l.add_argument("--dir", required=True); l.add_argument("--out", required=True)
    r = sp.add_parser("registry"); r.add_argument("--raw", required=True); r.add_argument("--out", required=True)
    a = ap.parse_args()
    {"lists": cmd_lists, "registry": cmd_registry}[a.c](a)
