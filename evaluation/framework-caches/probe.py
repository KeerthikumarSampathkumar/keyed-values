#!/usr/bin/env python3
"""Probe harness. Sends three requests per probe to a running app and classifies the outcome.
App contract (PLAN_ADDENDUM1.md section 3): GET/HEAD/POST /p/<id> and GET /v/<id>; every response
carries header X-Hit-Id = a counter that increases each time the handler itself runs;
/v/<id> also sets 'Vary: X-Tenant'."""
import argparse, csv, gzip, http.client, json, os, sys, time, zlib

PROBE_NAMES = ["query", "authorization", "cookie", "x_tenant", "accept", "accept_language",
               "accept_encoding", "host", "x_forwarded_proto", "method_head", "body_post",
               "path_case", "trailing_slash", "vary_honoured"]

def base_headers(hostport):
    return {"Host": hostport, "Accept": "application/json", "Accept-Language": "en",
            "Accept-Encoding": "identity", "Connection": "close"}

def spec(method, path, hostport, extra=None, body=None):
    h = base_headers(hostport)
    h.update(extra or {})
    return {"method": method, "path": path, "headers": h, "body": body}

def build_probe(name, rid, hostport):
    """Return (A_spec, B_spec) for the probe. A is sent twice, then B."""
    p = f"/p/{name}-{rid}"
    s = lambda extra=None, path=p, m="GET", body=None: spec(m, path, hostport, extra, body)
    if name == "query":             return s(path=p + "?v=1"), s(path=p + "?v=2")
    if name == "authorization":     return s({"Authorization": "Bearer tokenA"}), s({"Authorization": "Bearer tokenB"})
    if name == "cookie":            return s({"Cookie": "session=alice"}), s({"Cookie": "session=bob"})
    if name == "x_tenant":          return s({"X-Tenant": "tenant-a"}), s({"X-Tenant": "tenant-b"})
    if name == "accept":            return s({"Accept": "application/json"}), s({"Accept": "text/html"})
    if name == "accept_language":   return s({"Accept-Language": "en"}), s({"Accept-Language": "fr"})
    if name == "accept_encoding":   return s({"Accept-Encoding": "gzip"}), s({"Accept-Encoding": "identity"})
    if name == "host":              return s({"Host": "a.example"}), s({"Host": "b.example"})
    if name == "x_forwarded_proto": return s({"X-Forwarded-Proto": "http"}), s({"X-Forwarded-Proto": "https"})
    if name == "method_head":       return s(), s(m="HEAD")
    if name == "body_post":
        return s(m="POST", body=b"field=one"), s(m="POST", body=b"field=two")
    if name == "path_case":         return s(path=f"/p/Case-{rid}"), s(path=f"/p/case-{rid}")
    if name == "trailing_slash":    return s(path=f"/p/slash-{rid}"), s(path=f"/p/slash-{rid}/")
    if name == "vary_honoured":
        v = f"/v/vary-{rid}"
        return s({"X-Tenant": "tenant-a"}, path=v), s({"X-Tenant": "tenant-b"}, path=v)
    raise ValueError(name)

def send(host, port, sp, timeout=10):
    c = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        c.putrequest(sp["method"], sp["path"], skip_host=True, skip_accept_encoding=True)
        for k, v in sp["headers"].items(): c.putheader(k, v)
        if sp["body"] is not None:
            c.putheader("Content-Length", str(len(sp["body"])))
            c.putheader("Content-Type", "application/x-www-form-urlencoded")
        c.endheaders(sp["body"] if sp["body"] is not None else None)
        r = c.getresponse()
        raw = r.read()
        hdrs = {k.lower(): v for k, v in r.getheaders()}
    except Exception as e:
        return {"status": 0, "error": repr(e), "headers": {}, "body": "", "hit_id": None}
    finally:
        c.close()
    body = raw
    if hdrs.get("content-encoding", "").lower() == "gzip":
        try: body = gzip.decompress(raw)
        except Exception: body = raw
    text = body.decode("utf-8", "replace")
    hit = hdrs.get("x-hit-id")
    if hit is None:
        try: hit = str(json.loads(text).get("hit_id"))
        except Exception: hit = None
    return {"status": r.status, "headers": hdrs, "body": text, "hit_id": hit}

KEEP = ["content-type", "content-encoding", "vary", "cache-control", "age", "etag", "x-cache",
        "x-hit-id", "x-cache-status", "x-apicache-bypass", "x-cache-lookup", "location"]

def brief(sp, r):
    return {"request": {"method": sp["method"], "path": sp["path"],
                        "headers": {k: v for k, v in sp["headers"].items()
                                    if k not in ("Connection",)}, "body": (sp["body"] or b"").decode()},
            "response": {"status": r["status"], "hit_id": r["hit_id"],
                         "headers": {k: v for k, v in r["headers"].items() if k in KEEP},
                         "body": r["body"][:300], "error": r.get("error")}}

def run_probe(name, host, port, rid, sleep=0.05, retry_sleep=0.3):
    hostport = f"{host}:{port}"
    a, b = build_probe(name, rid, hostport)
    tr = []
    def go(sp):
        r = send(host, port, sp); tr.append(brief(sp, r)); return r
    r1 = go(a); time.sleep(sleep); r2 = go(a)
    res = {"probe": name, "outcome": None, "detail": "", "gzip_to_identity": False,
           "vary_header_seen": "", "transcript": tr}
    bad = lambda r: r["status"] == 0 or r["status"] >= 300 or r["hit_id"] is None
    if bad(r1) or bad(r2):
        res["outcome"] = "error"
        res["detail"] = f"A statuses {r1['status']},{r2['status']} hit ids {r1['hit_id']},{r2['hit_id']}"
        return res
    base_id = None
    if r1["hit_id"] == r2["hit_id"]:
        base_id = r1["hit_id"]
    else:
        time.sleep(retry_sleep); r3 = go(a)
        if not bad(r3) and r3["hit_id"] in (r1["hit_id"], r2["hit_id"]):
            base_id = r3["hit_id"]
    if base_id is None:
        res["outcome"] = "not cached"; res["detail"] = "identical requests got different handler runs"
        return res
    rb = go(b)
    if bad(rb):
        res["outcome"] = "error"; res["detail"] = f"B status {rb['status']} hit id {rb['hit_id']}"
        return res
    res["outcome"] = "shared" if rb["hit_id"] == base_id else "separate"
    res["vary_header_seen"] = r1["headers"].get("vary", "")
    if name == "accept_encoding" and rb["headers"].get("content-encoding", "").lower() == "gzip":
        res["gzip_to_identity"] = True
    return res

def run_all(host, port, names=None, rid_prefix=None):
    rid_prefix = rid_prefix or str(int(time.time()))[-6:]
    out = []
    for i, n in enumerate(names or PROBE_NAMES):
        out.append(run_probe(n, host, port, f"{rid_prefix}{i}"))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--package", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    res = run_all(a.host, a.port)
    with open(os.path.join(a.out, f"{a.package}.json"), "w") as f:
        json.dump({"package": a.package, "results": res}, f, indent=1)
    for r in res: print(a.package, r["probe"], r["outcome"], r["detail"])

if __name__ == "__main__":
    main()
