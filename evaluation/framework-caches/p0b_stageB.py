#!/usr/bin/env python3
"""Stage B sourcing (PLAN_ADDENDUM2.md section 5). Fixed queries, fixed filters, no hand picking.
  python3 p0b_stageB.py --raw RAWDIR --out candidates_B.csv"""
import argparse, csv, datetime, json, os, re, sys, urllib.parse, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
FW_PATH = os.environ.get("FC_SCRIPTS", "/tmp/fc_v2/kv/evaluation/framework-caches")
sys.path.insert(0, FW_PATH)
import p0_candidates as p0, p1_resolve as p1

NPM_B = ["response cache middleware", "http cache middleware", "nestjs cache", "hono cache", "koa cache"]
CRATES_B = ["axum cache", "actix cache", "tower cache", "rocket cache", "warp cache"]
PYPI_FRAMEWORKS = ["flask", "django", "fastapi", "starlette", "sanic", "aiohttp", "tornado", "pyramid",
                   "falcon", "bottle", "quart", "litestar"]
PYPI_TAKE = 25
READING_FOUND = [("crates", "http-cache-tower-server", "found while reading http-cache's README in stage A; not from a sourcing query")]

def filter_pypi_names(names):
    out = []
    for n in names:
        l = n.lower()
        if re.search(r"cach", l) and any(f in l for f in PYPI_FRAMEWORKS): out.append(n)
    return sorted(set(out), key=str.lower)

def order_pypi(infos, take=PYPI_TAKE):
    """infos: list of (name, released 'YYYY-MM-DD' or ''). Drop unreleased/stale, newest release first, then name."""
    keep = [(n, d) for n, d in infos if d and datetime.date.fromisoformat(d) >= p1.STALE_BEFORE]
    return sorted(keep, key=lambda x: (-datetime.date.fromisoformat(x[1]).toordinal(), x[0].lower()))[:take]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--raw", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args(); os.makedirs(a.raw, exist_ok=True); today = datetime.date.today().isoformat(); rows = []
    for q in NPM_B:
        raw = p0.get("https://registry.npmjs.org/-/v1/search?" + urllib.parse.urlencode({"text": q, "size": 25}))
        open(os.path.join(a.raw, f"B_npm_{q.replace(' ', '_')}_{today}.json"), "w").write(raw)
        for rank, (n, v, d) in enumerate(p0.parse_npm_search(json.loads(raw)), 1):
            rows.append({"source": f"npm:{q}", "rank": rank, "name": n, "eco": "npm"})
    for q in CRATES_B:
        raw = p0.get("https://crates.io/api/v1/crates?" + urllib.parse.urlencode({"q": q, "sort": "downloads", "per_page": 25}))
        open(os.path.join(a.raw, f"B_crates_{q.replace(' ', '_')}_{today}.json"), "w").write(raw)
        for rank, (n, v, d) in enumerate(p0.parse_crates_search(json.loads(raw)), 1):
            rows.append({"source": f"crates:{q}", "rank": rank, "name": n, "eco": "crates"})
    req = urllib.request.Request("https://pypi.org/simple/", headers={"Accept": "application/vnd.pypi.simple.v1+json", "User-Agent": "keyed-values-framework-caches-study"})
    names = [p["name"] for p in json.loads(urllib.request.urlopen(req, timeout=120).read().decode())["projects"]]
    matched = filter_pypi_names(names)
    open(os.path.join(a.raw, f"B_pypi_filtered_names_{today}.txt"), "w").write("\n".join(matched))
    infos = []
    for n in matched:
        try: infos.append((n, p1.parse_registry("pypi", p1.fetch_registry("pypi", n))["released"]))
        except Exception: infos.append((n, ""))
    for rank, (n, d) in enumerate(order_pypi(infos), 1):
        rows.append({"source": "pypi:name filter (newest release first)", "rank": rank, "name": n, "eco": "pypi"})
    for eco, n, why in READING_FOUND:
        rows.append({"source": "found_by_reading", "rank": 0, "name": n, "eco": eco})
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["source", "rank", "name", "eco"]); w.writeheader(); w.writerows(rows)
    print(len(rows), "stage B candidate rows;", len(matched), "PyPI names matched the filter")

if __name__ == "__main__":
    main()
