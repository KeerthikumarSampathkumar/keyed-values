#!/usr/bin/env python3
"""Made-up reference cache server used ONLY to test the probe harness.
Its cache key is configurable, so every outcome class has a known right answer.
Not a candidate package and not a claim about any real package."""
import argparse, gzip, json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ALL_KEY = "path,query,authorization,cookie,x-tenant,accept,accept-language,accept-encoding,host,x-forwarded-proto,method,body"

def build(cfg):
    lock = threading.Lock()
    st = {"n": 0, "cache": {}}
    keyparts = set(filter(None, cfg.key.split(",")))

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.0"
        def log_message(self, *a): pass

        def _key(self, method, path, query, body):
            h = self.headers
            p = path
            if cfg.lower_path: p = p.lower()
            if cfg.strip_slash and len(p) > 1: p = p.rstrip("/")
            parts = []
            if "path" in keyparts: parts.append(p)
            if "query" in keyparts: parts.append(query)
            for name in ["authorization", "cookie", "x-tenant", "accept", "accept-language",
                         "accept-encoding", "host", "x-forwarded-proto"]:
                if name in keyparts: parts.append(h.get(name, ""))
            if "method" in keyparts: parts.append(method)
            if "body" in keyparts: parts.append(body)
            if cfg.honor_vary and path.startswith("/v/"): parts.append("vary:" + h.get("x-tenant", ""))
            return tuple(parts)

        def _handle(self):
            method = self.command
            path, _, query = self.path.partition("?")
            ln = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(ln).decode() if ln else ""
            if cfg.slash_404 and len(path) > 1 and path.endswith("/"):
                return self._send(404, {}, b"not found", method)
            cacheable = (not cfg.no_cache) and (method in ("GET", "HEAD") or (method == "POST" and cfg.cache_post))
            lookup_method = "GET" if (method == "HEAD" and "method" not in keyparts) else method
            key = self._key(lookup_method, path, query, body)
            if cacheable:
                with lock: hit = st["cache"].get(key)
                if hit:
                    s, hdrs, data = hit
                    return self._send(s, dict(hdrs, **{"X-Cache": "HIT"}), data, method)
            with lock:
                st["n"] += 1; n = st["n"]
            inputs = {k: self.headers.get(k, "") for k in
                      ["Authorization", "Cookie", "X-Tenant", "Accept", "Accept-Language",
                       "Accept-Encoding", "Host", "X-Forwarded-Proto"]}
            inputs.update({"path": path, "query": query, "method": method, "body": body})
            data = json.dumps({"hit_id": n, "inputs": inputs}).encode()
            hdrs = {"Content-Type": "application/json", "X-Hit-Id": str(n)}
            if path.startswith("/v/"): hdrs["Vary"] = "X-Tenant"
            if cfg.gzip and "gzip" in self.headers.get("Accept-Encoding", ""):
                data = gzip.compress(data); hdrs["Content-Encoding"] = "gzip"
            if cacheable:
                def store():
                    with lock: st["cache"][key] = (200, hdrs, data)
                if cfg.store_delay: threading.Timer(cfg.store_delay, store).start()
                else: store()
            self._send(200, hdrs, data, method)

        def _send(self, status, hdrs, data, method):
            self.send_response(status)
            for k, v in hdrs.items(): self.send_header(k, v)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            if method != "HEAD": self.wfile.write(data)

        do_GET = do_POST = do_HEAD = _handle
    return H

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--key", default="path,query")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--cache-post", action="store_true")
    ap.add_argument("--honor-vary", action="store_true")
    ap.add_argument("--lower-path", action="store_true")
    ap.add_argument("--strip-slash", action="store_true")
    ap.add_argument("--slash-404", action="store_true")
    ap.add_argument("--gzip", action="store_true")
    ap.add_argument("--store-delay", type=float, default=0.0)
    cfg = ap.parse_args()
    if cfg.key == "all": cfg.key = ALL_KEY
    ThreadingHTTPServer(("127.0.0.1", cfg.port), build(cfg)).serve_forever()

if __name__ == "__main__":
    main()
