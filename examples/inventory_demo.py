"""Cache inventory demo: list every cache a test run touched, and where key and result disagree."""
import keyed_values as kv
kv.configure(mode="warn", overkeying=True)
kv.clear_inventory()

ORDERS = {(1, "/orders"): "alice's orders", (2, "/orders"): "bob's orders"}
PRICES = {("A", "USD"): 9.99}
DOCS = {"/help": "help page"}

# 1. a leaky cache: result depends on the user, key is the path only
user = {"id": 1}
kv.source("user", lambda: user["id"])
@kv.cached(key=lambda req: req["path"])
def orders(req):
    return ORDERS[(kv.read("user"), req["path"])]
user["id"] = 1; orders({"path": "/orders"})
user["id"] = 2; orders({"path": "/orders"})

# 2. an over-keyed cache: trace_id never matters
@kv.cached(key=lambda sku, cur, trace: (sku, cur, trace))
def price(sku, cur, trace):
    return PRICES[(sku, cur)]
price("A", "USD", "t1"); price("A", "USD", "t2")

# 3. a correct cache
@kv.cached(key=lambda path: path)
def docs(path):
    return DOCS[path]
docs("/help")

print(kv.inventory_markdown())
