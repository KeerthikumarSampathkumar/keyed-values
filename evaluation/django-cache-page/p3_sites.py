"""Part P, step 3 of PLAN.md: list every caching site in candidate repositories (a hand read then classifies each view).
usage: python3 p3_sites.py clones_dir screen.csv out_sites.csv
kind: decorator (cache_page / cache_control on a def or class), call (cache_page(...)(view) or cache_control(...) elsewhere),
middleware (a line naming a cache middleware), other. 'func' is the decorated function or the name the call wraps, if visible."""
import ast
import csv
import os
import re
import sys

from p2_screen_base import non_test_py_files

NAMES = ("cache_page", "cache_control")
MW = re.compile(r"UpdateCacheMiddleware|FetchFromCacheMiddleware|CacheMiddleware")
FIELDS = ["owner", "repo", "path", "line", "kind", "name", "func", "text"]


def _name(node):
    f = node.func if isinstance(node, ast.Call) else node
    if isinstance(f, ast.Name):
        return f.id
    if isinstance(f, ast.Attribute):
        return f.attr
    return ""


def _inner_name(call):
    """For cache_page(60)(view): the name of 'view'."""
    if isinstance(call.func, ast.Call) and _name(call.func) in NAMES and call.args:
        a = call.args[0]
        return a.id if isinstance(a, ast.Name) else ast.unparse(a)[:60]
    return ""


def sites_in_file(text):
    out = []
    try:
        tree = ast.parse(text)
    except SyntaxError:
        tree = None
    used, lines_done = set(), set()   # ids of call nodes already reported; lines reported by the tree
    if tree is not None:
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                for d in node.decorator_list:
                    n = _name(d)
                    inner = d.args[0] if (isinstance(d, ast.Call) and n == "method_decorator" and d.args) else None
                    if n in NAMES or (inner is not None and _name(inner) in NAMES):
                        out.append(("decorator", _name(inner) if inner is not None and n not in NAMES else n, node.name, d.lineno))
                        used.add(id(d))
                        if inner is not None:
                            used.add(id(inner))
                        lines_done.add((d.lineno, "d"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and id(node) not in used:
                if _inner_name(node):                       # cache_page(...)(view) form
                    out.append(("call", _name(node.func), _inner_name(node), node.lineno))
                    used.add(id(node.func))
                    lines_done.add((node.lineno, _name(node.func)))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and id(node) not in used and _name(node) in NAMES:
                out.append(("call", _name(node), "", node.lineno))
                lines_done.add((node.lineno, _name(node)))
    lines = text.splitlines()
    for i, ln in enumerate(lines, 1):
        for m in sorted(set(MW.findall(ln))):
            out.append(("middleware", m, "", i))
        if not MW.search(ln) and not ln.lstrip().startswith(("import ", "from ")):
            for nm in NAMES:
                if (nm in ln and (nm != "cache_control" or "cache_control(" in ln)
                        and (i, nm) not in lines_done and not (i, "d") in lines_done):
                    out.append(("other", nm, "", i))
    return out, lines


def main(clones, screen, out):
    rows = []
    for r in csv.DictReader(open(screen, encoding="utf8")):
        if r["candidate"] != "True":
            continue
        root = os.path.join(clones, "%s__%s" % (r["owner"], r["repo"]))
        for path in non_test_py_files(root):
            try:
                text = open(path, encoding="utf8", errors="ignore").read()
            except OSError:
                continue
            if not any(t in text for t in ("cache_page", "CacheMiddleware", "cache_control(", "UpdateCache", "FetchFromCache")):
                continue
            sites, lines = sites_in_file(text)
            for kind, name, func, ln in sorted(sites, key=lambda s: s[3]):
                rows.append(dict(owner=r["owner"], repo=r["repo"], path=os.path.relpath(path, root), line=ln, kind=kind, name=name,
                                 func=func, text=lines[ln - 1].strip()[:160]))
    with open(out, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(rows)
    print("sites: %d in %d repositories" % (len(rows), len({(r["owner"], r["repo"]) for r in rows})))
    return rows


if __name__ == "__main__":
    main(*sys.argv[1:4])
