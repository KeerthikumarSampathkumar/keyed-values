"""Stage 3 of PLAN.md: list cache call sites in candidate repositories, with a PROVISIONAL class (a hand read decides).
usage: python3 stage3_sites.py clones_dir screen.csv out_sites.csv"""
import ast
import csv
import os
import re
import sys

from stage2_screen import non_test_py_files

CALLER = re.compile(r"request|\breq\b|user|tenant|account|session|config|\bcfg\b|context|\bctx\b|\borg\b|organi[sz]ation|\bteam\b|client|\bauth\b|identity|principal", re.I)
FIELDS = ["owner", "repo", "path", "line", "lib", "receiver", "decorator", "func", "params", "caller_like", "args_to_ignore",
          "key_kw", "route_near", "provisional_class", "parse"]


def _receiver(func):
    if isinstance(func, ast.Attribute):
        try:
            return ast.unparse(func.value)
        except Exception:
            return "?"
    return ""


def _is_route(dec):
    return isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute) and dec.func.attr == "route"


def _literal_names(node):
    if isinstance(node, (ast.List, ast.Tuple)) and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in node.elts):
        return [e.value for e in node.elts]
    return None


def classify_decorator(dec, text):
    """Return (lib, name, receiver) for a decorator call we care about, else None."""
    if not isinstance(dec, ast.Call):
        return None
    f = dec.func
    if isinstance(f, ast.Attribute):
        if f.attr == "memoize":
            return ("flask_caching?", "memoize", _receiver(f))
        if f.attr == "cached":
            return ("cachetools" if _receiver(f) == "cachetools" else "flask_caching?", "cached", _receiver(f))
        if f.attr == "cachedmethod":
            return ("cachetools", "cachedmethod", _receiver(f))
        return None
    if isinstance(f, ast.Name) and f.id in ("cached", "cachedmethod"):
        if "cachetools" in text:
            return ("cachetools", f.id, "")
        if "aiocache" in text:
            return ("aiocache", f.id, "")
    return None


def provisional(lib, name, args_to_ignore, key_kw, route_near):
    if lib == "aiocache":
        return "unsupported_lib"
    if lib == "cachetools":
        return "ct_custom_key" if "key" in key_kw else "ct_default"
    if name == "memoize":
        if args_to_ignore == "<nonliteral>":
            return "memoize_args_to_ignore"
        if args_to_ignore and any(a not in ("self", "cls") for a in args_to_ignore):
            return "memoize_args_to_ignore"
        return "memoize_default"
    if name == "cached":
        return "view_cached" if route_near else "other_cached"
    return "unknown"


def sites_in_source(text):
    """Yield dict rows for decorated functions in `text`; raises SyntaxError etc. if it cannot be parsed."""
    tree = ast.parse(text)
    rows = []
    for node in ast.walk(tree):
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        a = node.args
        params = [x.arg for x in a.posonlyargs + a.args + a.kwonlyargs] + ([a.vararg.arg] if a.vararg else []) + ([a.kwarg.arg] if a.kwarg else [])
        ann = []
        for x in a.posonlyargs + a.args + a.kwonlyargs:
            if x.annotation is not None:
                try:
                    ann.append(ast.unparse(x.annotation))
                except Exception:
                    pass
        caller = sorted({p for p in params if p not in ("self", "cls") and CALLER.search(p)} | {t for t in ann if CALLER.search(t)})
        for dec in node.decorator_list:
            c = classify_decorator(dec, text)
            if not c:
                continue
            lib, name, recv = c
            atti = None
            key_kw = []
            for kw in dec.keywords:
                if kw.arg == "args_to_ignore":
                    atti = _literal_names(kw.value) or "<nonliteral>"
                if kw.arg in ("key", "key_prefix", "make_cache_key"):
                    key_kw.append(kw.arg)
            route_near = any(_is_route(d) and 0 <= dec.lineno - d.end_lineno <= 5 for d in node.decorator_list if d is not dec and d.lineno < dec.lineno)
            rows.append(dict(line=dec.lineno, lib=lib, receiver=recv, decorator=name, func=node.name, params=" ".join(params),
                             caller_like=" ".join(caller), args_to_ignore=(" ".join(atti) if isinstance(atti, list) else (atti or "")),
                             key_kw=" ".join(key_kw), route_near=route_near, parse="ast",
                             provisional_class=provisional(lib, name, atti, key_kw, route_near)))
    return rows


def sites_unparsed(text):
    rows = []
    for i, line in enumerate(text.splitlines(), 1):
        if re.search(r"\.memoize\(|\.cached\(|cachedmethod\(|\bcached\(", line):
            rows.append(dict(line=i, lib="?", receiver="", decorator=line.strip()[:60], func="", params="", caller_like="", args_to_ignore="",
                             key_kw="", route_near="", parse="regex_fallback", provisional_class="unparsed"))
    return rows


def main(clones, screen, out):
    allrows = []
    for r in csv.DictReader(open(screen, encoding="utf8")):
        if r["candidate"] != "True":
            continue
        root = os.path.join(clones, "%s__%s" % (r["owner"], r["repo"]))
        for path in sorted(non_test_py_files(root)):
            text = open(path, encoding="utf8", errors="ignore").read()
            if not re.search(r"memoize|cached|cachedmethod", text):
                continue
            try:
                found = sites_in_source(text)
            except (SyntaxError, ValueError, RecursionError):
                found = sites_unparsed(text)
            for s in found:
                s.update(owner=r["owner"], repo=r["repo"], path=os.path.relpath(path, root))
                allrows.append(s)
    with open(out, "w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, FIELDS)
        w.writeheader()
        w.writerows(allrows)
    from collections import Counter
    print("sites: %d; by provisional class: %s" % (len(allrows), dict(Counter(s["provisional_class"] for s in allrows))))
    print("projects with a view_cached site:", len({(s["owner"], s["repo"]) for s in allrows if s["provisional_class"] == "view_cached"}))
    return allrows


if __name__ == "__main__":
    main(*sys.argv[1:4])
