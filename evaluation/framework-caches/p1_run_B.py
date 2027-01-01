#!/usr/bin/env python3
"""Stage B resolution driver (declared in PLAN_ADDENDUM3.md). Same logic as p1_run.py for registry-sourced rows;
packages already decided in Stage A keep that decision and are dropped here."""
import csv, json, os, re, sys
sys.path.insert(0, "/tmp/fc_v3/kv/evaluation/framework-caches")
import p1_resolve as p1
R = "/tmp/fc_runB/results"; A = "/tmp/fc_v3/kv/evaluation/framework-caches/results"
decided = {r["id"] for r in csv.DictReader(open(f"{A}/decisions.csv"))}
cands = {}
for r in csv.DictReader(open(f"{R}/candidates_B.csv")):
    k = (r["eco"], r["name"]); cands.setdefault(k, set()).add(f"{r['source']}#{r['rank']}")
os.makedirs(f"{R}/readmes", exist_ok=True)
rows, dup = [], 0
for (eco, name), srcs in sorted(cands.items(), key=lambda kv: (kv[0][0], kv[0][1].lower())):
    if f"{eco}:{name}" in decided: dup += 1; continue
    row = {"id": f"{eco}:{name}", "eco": eco, "name": name, "source_order": 2, "sources": " | ".join(sorted(srcs)),
           "repo": "", "latest": "", "released": "", "description": "", "auto_exclusion": "", "note": ""}
    try:
        j = p1.fetch_registry(eco, name); info = p1.parse_registry(eco, j)
        row["latest"], row["released"] = info["latest"], info["released"]
        if eco == "npm":
            row["description"] = j.get("description", "") or ""
            repo = j.get("repository"); repo = repo.get("url", "") if isinstance(repo, dict) else (repo or "")
        elif eco == "pypi":
            row["description"] = j["info"].get("summary", "") or ""
            repo = next((v for k, v in (j["info"].get("project_urls") or {}).items() if "source" in k.lower() or "repo" in k.lower() or "github" in (v or "").lower()), "")
        else:
            row["description"] = j["crate"].get("description", "") or ""; repo = j["crate"].get("repository", "") or ""
        m = re.search(r"github\.com[/:]([\w.-]+/[\w.-]+?)(?:\.git)?(?:$|[/#])", repo or "")
        if m: row["repo"] = "https://github.com/" + m.group(1)
        open(f"{R}/readmes/{eco}__{name.replace('/', '__')}.md", "w").write(info.get("readme") or "")
        row["auto_exclusion"] = p1.auto_exclusion(info) or ""
    except Exception as e:
        row["auto_exclusion"] = "no_install"; row["note"] = f"registry lookup failed: {e!r}"[:200]
    rows.append(row)
with open(f"{R}/resolved_B.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(len(rows), "new packages;", dup, "already decided in stage A;", sum(1 for r in rows if r["auto_exclusion"]), "auto-excluded")
