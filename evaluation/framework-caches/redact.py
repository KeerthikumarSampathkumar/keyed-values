#!/usr/bin/env python3
"""Make the PUBLIC copy of a results folder: security-type packages are replaced by IDs (F01...).
  redact.py --results DIR --map private_map.csv --out PUBDIR      (map columns: id,package)
The map file stays private. Fails (exit 1) if any mapped name is still found in the public copy."""
import argparse, csv, os, re, shutil, sys

def names_for(pkg):
    s = {pkg, pkg.replace("/", "_"), pkg.replace("@", "").replace("/", "-")}
    return sorted((x for x in s if x), key=len, reverse=True)

def redact_text(text, mapping):
    for pid, pkg in mapping:
        for n in names_for(pkg):
            text = re.sub(re.escape(n), pid, text, flags=re.I)
    return text

def run(results, mapping, out):
    if os.path.exists(out): shutil.rmtree(out)
    os.makedirs(out)
    bare = {n.lower(): pid for pid, pkg in mapping for n in names_for(pkg)}
    for root, dirs, files in os.walk(results):
        rel = os.path.relpath(root, results)
        if any(part.lower() in bare for part in rel.split(os.sep)): dirs[:] = []; continue   # app folders of mapped packages
        os.makedirs(os.path.join(out, rel), exist_ok=True)
        for f in files:
            stem = f.split(".")[0].lower()
            if stem in bare and (f.endswith(".applog.txt") or f.endswith(".md") or f.endswith(".py") or f.endswith(".js")):
                continue                                                                      # logs and sources of mapped packages are not published
            src = os.path.join(root, f)
            newname = redact_text(f, mapping)
            try: text = open(src, encoding="utf-8").read()
            except UnicodeDecodeError: raise SystemExit(f"binary file in results, handle by hand: {src}")
            open(os.path.join(out, rel, newname), "w", encoding="utf-8").write(redact_text(text, mapping))
    bad = []
    for root, _, files in os.walk(out):
        for f in files:
            blob = (os.path.join(root, f) + "\n" + open(os.path.join(root, f), encoding="utf-8").read()).lower()
            for pid, pkg in mapping:
                for n in names_for(pkg):
                    if n.lower() in blob: bad.append((os.path.join(root, f), n))
    if bad: raise SystemExit("name still present after redaction: " + str(bad[:5]))
    return True

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True); ap.add_argument("--map", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    mapping = [(r["id"], r["package"]) for r in csv.DictReader(open(a.map))]
    run(a.results, mapping, a.out); print("redacted copy written to", a.out, "for", len(mapping), "packages")
