#!/usr/bin/env python3
"""Stage 1 helpers: find the registry package behind a repo, read registry metadata, apply the
mechanical exclusions, validate hand decisions, apply the cap (PLAN section 3)."""
import datetime, json, os, re, sys, tomllib, urllib.request

REASONS = {"ok", "store_only", "orm_query_cache", "client_http_cache", "cdn_config", "no_install",
           "stale", "no_quickstart", "not_http_response_cache", "key_not_computed_by_package",
           "django_cache_page", "duplicate", "other_logged"}
STALE_BEFORE = datetime.date(2021, 1, 1)

def detect_manifest(d):
    out = []
    pj = os.path.join(d, "package.json")
    if os.path.exists(pj):
        j = json.load(open(pj))
        if j.get("name") and not j.get("private"): out.append(("npm", j["name"]))
    pp = os.path.join(d, "pyproject.toml")
    if os.path.exists(pp):
        t = tomllib.load(open(pp, "rb"))
        n = t.get("project", {}).get("name") or t.get("tool", {}).get("poetry", {}).get("name")
        if n: out.append(("pypi", n))
    elif os.path.exists(os.path.join(d, "setup.py")):
        m = re.search(r"name\s*=\s*['\"]([^'\"]+)['\"]", open(os.path.join(d, "setup.py"), errors="replace").read())
        if m: out.append(("pypi", m.group(1)))
    ct = os.path.join(d, "Cargo.toml")
    if os.path.exists(ct):
        t = tomllib.load(open(ct, "rb"))
        if "package" in t and "name" in t["package"]: out.append(("crates", t["package"]["name"]))
    return out

def parse_registry(eco, j):
    """Return dict(latest, released (date), readme)."""
    if eco == "npm":
        v = j["dist-tags"]["latest"]; return {"latest": v, "released": j["time"][v][:10], "readme": j.get("readme", "")}
    if eco == "pypi":
        v = j["info"]["version"]; up = j["releases"][v][0]["upload_time"][:10] if j["releases"].get(v) else ""
        return {"latest": v, "released": up, "readme": j["info"].get("description", "")}
    if eco == "crates":
        c = j["crate"]; return {"latest": c["max_version"], "released": c["updated_at"][:10], "readme": ""}
    raise ValueError(eco)

def registry_url(eco, name):
    return {"npm": f"https://registry.npmjs.org/{name.replace('/', '%2F')}",
            "pypi": f"https://pypi.org/pypi/{name}/json",
            "crates": f"https://crates.io/api/v1/crates/{name}"}[eco]

def fetch_registry(eco, name):
    req = urllib.request.Request(registry_url(eco, name), headers={"User-Agent": "keyed-values-framework-caches-study"})
    return json.loads(urllib.request.urlopen(req, timeout=30).read().decode())

def auto_exclusion(info):
    if not info.get("released"): return "no_install"
    return "stale" if datetime.date.fromisoformat(info["released"]) < STALE_BEFORE else None

def validate_decisions(rows):
    errs = []
    for r in rows:
        if r["decision"] not in ("keep", "exclude"): errs.append((r["id"], "decision"))
        if r["reason"] not in REASONS: errs.append((r["id"], "reason"))
        if (r["decision"] == "keep") != (r["reason"] == "ok"): errs.append((r["id"], "keep/ok mismatch"))
        if not r.get("note", "").strip(): errs.append((r["id"], "note missing"))
    return errs

def apply_cap(kept, cap=40):
    """kept: dicts with 'source_order' (L=0, R=1) and 'name'. First `cap` by (source_order, name)."""
    return sorted(kept, key=lambda r: (r["source_order"], r["name"].lower()))[:cap]
