# Shared made-up echo builder for Python apps (contract: PLAN_ADDENDUM1.md section 3)
import itertools, json
_n = itertools.count(1)
def build(method, path, query, headers, body):
    n = next(_n)
    h = lambda k: headers.get(k, "") or ""
    inputs = {"Authorization": h("authorization"), "Cookie": h("cookie"), "X-Tenant": h("x-tenant"), "Accept": h("accept"),
              "Accept-Language": h("accept-language"), "Accept-Encoding": h("accept-encoding"), "Host": h("host"),
              "X-Forwarded-Proto": h("x-forwarded-proto"), "path": path, "query": query, "method": method, "body": body}
    return n, {"hit_id": n, "inputs": inputs}
