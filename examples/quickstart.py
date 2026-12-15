"""Keyed Values quick start: run with   python examples/quickstart.py

An online shop caches each customer's order page. The developer keyed the cache on the page
address only, forgetting the customer. Keyed Values notices on the first call and shows two
customers who would get the same cached page."""
from types import SimpleNamespace as Request

import keyed_values as kv

ORDERS = {1: ["book", "lamp"], 2: ["phone"]}

kv.configure(mode="warn")          # report problems instead of stopping (use "strict" in tests)


@kv.cached(key=lambda req: req.path)            # BUG: the key leaves out the customer
def order_page(req):
    return f"Orders: {', '.join(ORDERS.get(req.user.id, []))}"


@kv.cached(key=lambda req: (req.path, req.user.id))   # FIXED: the key includes the customer
def order_page_fixed(req):
    return f"Orders: {', '.join(ORDERS.get(req.user.id, []))}"


alice = Request(path="/orders", user=Request(id=1))

print("Buggy version:")
order_page(alice)
for problem in kv.violations():
    print("  PROBLEM:", problem)

kv.clear_violations()
print("Fixed version:")
order_page_fixed(alice)
print("  problems found:", len(kv.violations()))
