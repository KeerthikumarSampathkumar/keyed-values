#!/usr/bin/env python3
"""Mechanical documentation search (PLAN section 4, PLAN_ADDENDUM1 section 5).
A paragraph matches an input when it contains a term for that input AND one of:
cache, key, vary, user, auth, cookie. The first line in the paragraph holding the input term is recorded.
A mechanical match is only a CANDIDATE; the reading rule in the addendum decides 'documented'."""
import json, re, sys

TERMS = {
 "query": r"query[ -]?string|query param|querystring|req\.query|\?\w+=",
 "authorization": r"authorization|bearer",
 "cookie": r"cookie",
 "x_tenant": r"\bheaders?\b",
 "accept": r"\baccept\b(?![- ]?(language|encoding))",
 "accept_language": r"accept-language|content negotiation|locale",
 "accept_encoding": r"accept-encoding|gzip|compress",
 "host": r"\bhost\b|hostname|domain",
 "x_forwarded_proto": r"x-forwarded|\bscheme\b|\bprotocol\b",
 "method_head": r"\bhead\b|http method|only (?:get|GET)",
 "body_post": r"request body|post body|\bpayload\b|\bpost requests?\b",
 "path_case": r"case[- ]sensitiv|lower-?case",
 "trailing_slash": r"trailing slash",
 "vary_honoured": r"\bvary\b",
}
CO = re.compile(r"cache|key|vary|user|auth|cookie", re.I)

def check(text, probe):
    term = re.compile(TERMS[probe], re.I)
    hits = []
    for para in re.split(r"\n\s*\n", text):
        if CO.search(para) and term.search(para):
            line = next((l for l in para.splitlines() if term.search(l)), para.splitlines()[0])
            hits.append(line.strip()[:300])
    return hits

if __name__ == "__main__":
    text = open(sys.argv[1], encoding="utf-8", errors="replace").read()
    print(json.dumps({p: check(text, p)[:3] for p in TERMS}, indent=1))
