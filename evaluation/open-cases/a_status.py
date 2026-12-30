"""Part A of PLAN.md: status of the latest stable release for each npm and PyPI (advisory, package) pair.
usage: python3 a_status.py ks_extended.csv ADVISORY_DB_DIR OUT.csv [--cache registry_cache.json]
Registry access: npm registry and PyPI JSON API only. Classes: FIXED_LATEST, OPEN_LATEST, UNKNOWN, WITHDRAWN."""
import csv
import glob
import json
import os
import sys
import urllib.parse
import urllib.request

from versions import in_events, parse

UA = {"User-Agent": "keyed-values-open-cases/1.0 (research; contact via GitHub KeerthikumarSampathkumar)"}


def population(rows):
    """One (advisory id, ecosystem, package) pair per package of an advisory whose ecosystem is exactly npm or PyPI."""
    out = []
    for r in rows:
        eco = r["ecosystems"]
        if eco not in ("npm", "PyPI"):
            continue
        for p in r["packages"].split("|"):
            if p.startswith(eco + ":"):
                out.append((r["id"], eco, p[len(eco) + 1:]))
    return out


def classify_pair(eco, pkg, advisory, latest):
    """advisory: parsed OSV JSON; latest: latest stable version string or None. Returns (class, detail)."""
    if advisory.get("withdrawn"):
        return "WITHDRAWN", ""
    if not latest:
        return "UNKNOWN", "no latest version"
    entries = [a for a in advisory.get("affected", []) if a.get("package", {}).get("ecosystem") == eco
               and a.get("package", {}).get("name", "").lower() == pkg.lower()]
    if not entries:
        return "UNKNOWN", "package not in affected list"
    unknown, listed = False, []
    for a in entries:
        for rg in a.get("ranges", []):
            res = in_events(eco, rg.get("events", []), latest)
            if res is None:
                unknown = True
            elif res:
                return "OPEN_LATEST", "inside a range"
        if latest in a.get("versions", []):
            return "OPEN_LATEST", "latest listed in versions"
        listed += a.get("versions", [])
    if unknown:
        return "UNKNOWN", "a range could not be evaluated"
    return "FIXED_LATEST", ""


def fetch_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def registry_info(eco, pkg, cache):
    key = eco + ":" + pkg
    if key in cache:
        return cache[key]
    info = {"latest": None, "date": None, "deprecated": "", "inactive": "", "error": ""}
    try:
        if eco == "npm":
            d = fetch_json("https://registry.npmjs.org/" + urllib.parse.quote(pkg, safe="@"))
            lv = d.get("dist-tags", {}).get("latest")
            info["latest"], info["date"] = lv, (d.get("time", {}) or {}).get(lv)
            info["deprecated"] = (d.get("versions", {}).get(lv, {}) or {}).get("deprecated", "")
        else:
            d = fetch_json("https://pypi.org/pypi/%s/json" % urllib.parse.quote(pkg))
            lv = d["info"]["version"]
            files = d.get("releases", {}).get(lv, [])
            if files and all(f.get("yanked") for f in files):
                info["error"] = "latest yanked"
            info["latest"] = lv
            info["date"] = (files[0].get("upload_time_iso_8601") if files else None)
            cls = d["info"].get("classifiers") or []
            info["inactive"] = "classifier Inactive" if any("7 - Inactive" in c for c in cls) else ""
            desc = ((d["info"].get("summary") or "") + " " + (d["info"].get("description") or "")[:4000]).lower()
            if any(k in desc for k in ("no longer maintained", "unmaintained", "archived", "deprecated")):
                info["inactive"] = (info["inactive"] + " description phrase").strip()
    except Exception as e:  # network, 404, parse
        info["error"] = type(e).__name__ + " " + str(e)[:80]
    cache[key] = info
    return info


def load_advisories(db, ids):
    found = {}
    for p in glob.glob(os.path.join(db, "advisories", "github-reviewed", "*", "*", "*", "*.json")):
        b = os.path.basename(p)[:-5]
        if b in ids:
            found[b] = json.load(open(p, encoding="utf8"))
    return found


def main(csv_path, db, out, cache_path=None):
    rows = list(csv.DictReader(open(csv_path, encoding="utf8")))
    pairs = population(rows)
    advs = load_advisories(db, {p[0] for p in pairs})
    cache = json.load(open(cache_path)) if cache_path and os.path.exists(cache_path) else {}
    fields = ["advisory", "ecosystem", "package", "class", "detail", "latest", "latest_date", "deprecated", "inactive", "registry_error"]
    res = []
    for aid, eco, pkg in pairs:
        adv = advs.get(aid)
        info = registry_info(eco, pkg, cache)
        if adv is None:
            cls, det = "UNKNOWN", "advisory not in pinned database"
        elif info["error"] and not info["latest"]:
            cls, det = "UNKNOWN", "registry error"
        else:
            cls, det = classify_pair(eco, pkg, adv, info["latest"])
        res.append(dict(advisory=aid, ecosystem=eco, package=pkg, **{"class": cls}, detail=det, latest=info["latest"] or "",
                        latest_date=info["date"] or "", deprecated=(info["deprecated"] or "")[:160], inactive=info["inactive"],
                        registry_error=info["error"]))
    with open(out, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fields)
        w.writeheader()
        w.writerows(res)
    if cache_path:
        json.dump(cache, open(cache_path, "w"), indent=1)
    from collections import Counter
    print(len(res), "pairs;", dict(Counter(r["class"] for r in res)))
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    cp = a[a.index("--cache") + 1] if "--cache" in a else None
    main(a[0], a[1], a[2], cp)
