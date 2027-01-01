#!/usr/bin/env python3
"""Stage 1 driver (declared in PLAN_ADDENDUM2.md). Calls only functions from the committed p0/p1 scripts."""
import csv, json, os, re, subprocess, sys
sys.path.insert(0, "/tmp/fc_v2/kv/evaluation/framework-caches")
import p0_candidates as p0, p1_resolve as p1
R = "/tmp/fc_run/results"; REPOS = "/tmp/fc_run/repos"
cands = {}   # (eco,name) -> dict
def add(eco, name, source, order, repo="", note=""):
    k = (eco, name)
    if k in cands:
        cands[k]["sources"].add(source); cands[k]["source_order"] = min(cands[k]["source_order"], order)
        cands[k]["repo"] = cands[k]["repo"] or repo
    else:
        cands[k] = {"eco": eco, "name": name, "sources": {source}, "source_order": order, "repo": repo, "note": note}
unresolved = []
for r in csv.DictReader(open(f"{R}/candidates_L.csv")):
    kind, ident = p0.classify_url(r["url"])
    src = f"{r['source']}:{r['name']}"
    if kind == "github":
        d = os.path.join(REPOS, ident.replace("/", "__"))
        if not os.path.isdir(d):
            subprocess.run(["git", "clone", "-q", "--depth", "1", f"https://github.com/{ident}", d], capture_output=True)
        found = p1.detect_manifest(d) if os.path.isdir(d) else []
        if not found:   # workspace root: fall back to a crates.io link in the list entry itself
            m = re.search(r"crates\.io/crates/([\w-]+)", r["desc"])
            if m: found = [("crates", m.group(1))]
        if not found: unresolved.append((src, r["url"], "no manifest and no registry link")); continue
        for eco, name in found: add(eco, name, src, 0, f"https://github.com/{ident}")
    elif kind in ("npm", "pypi", "crates"): add(kind, ident, src, 0)
    else: unresolved.append((src, r["url"], "not a repo or registry link"))
for r in csv.DictReader(open(f"{R}/candidates_R.csv")):
    add(r["eco"], r["name"], f"{r['source']}#{r['rank']}", 1)
rows = []
for (eco, name), c in sorted(cands.items(), key=lambda kv: (kv[1]["source_order"], kv[0][1].lower())):
    row = {"id": f"{eco}:{name}", "eco": eco, "name": name, "source_order": c["source_order"],
           "sources": " | ".join(sorted(c["sources"])), "repo": c["repo"], "latest": "", "released": "",
           "description": "", "auto_exclusion": "", "note": ""}
    try:
        j = p1.fetch_registry(eco, name); info = p1.parse_registry(eco, j)
        row["latest"], row["released"] = info["latest"], info["released"]
        if eco == "npm":
            row["description"] = j.get("description", "")
            repo = j.get("repository"); repo = repo.get("url", "") if isinstance(repo, dict) else (repo or "")
        elif eco == "pypi":
            row["description"] = j["info"].get("summary", "") or ""
            repo = next((v for k, v in (j["info"].get("project_urls") or {}).items() if "source" in k.lower() or "repo" in k.lower() or "github" in (v or "").lower()), "")
        else:
            row["description"] = j["crate"].get("description", "") or ""; repo = j["crate"].get("repository", "") or ""
        m = re.search(r"github\.com[/:]([\w.-]+/[\w.-]+?)(?:\.git)?(?:$|[/#])", repo or "")
        if not row["repo"] and m: row["repo"] = "https://github.com/" + m.group(1)
        open(f"{R}/readmes/{eco}__{name.replace('/', '__')}.md", "w").write(info.get("readme") or "")
        row["auto_exclusion"] = p1.auto_exclusion(info) or ""
    except Exception as e:
        row["auto_exclusion"] = "no_install"; row["note"] = f"registry lookup failed: {e!r}"[:200]
    rows.append(row)
with open(f"{R}/resolved.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
with open(f"{R}/unresolved.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["entry", "url", "reason"]); w.writerows(unresolved)
print(len(rows), "resolved;", len(unresolved), "unresolved;", sum(1 for r in rows if r["auto_exclusion"]), "auto-excluded")
