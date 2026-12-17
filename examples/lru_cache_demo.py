"""lru_cache adapter demo: the same decorator you already use, now checked.

Run: PYTHONPATH=. python examples/lru_cache_demo.py
"""
import keyed_values as kv
from keyed_values.adapters import lru_cache

kv.configure(mode="warn", overkeying=True)

# --- 1. A hidden-state leak -------------------------------------------------
# The answer depends on the question AND the current user, but the user is not an
# argument - it is read from request context. lru_cache keys on the argument only,
# so two users asking the same question would share one cached answer.
CURRENT_USER = {"id": "alice"}
kv.source("user", lambda: CURRENT_USER["id"])
DOCS = {("alice", "my balance?"): "alice: $100", ("bob", "my balance?"): "bob: $5"}

@lru_cache(maxsize=256)
def assistant(question):
    user = kv.read("user")               # hidden input, not in the key
    return DOCS[(user, question)]

CURRENT_USER["id"] = "alice"; assistant("my balance?")
CURRENT_USER["id"] = "bob";   assistant("my balance?")

# --- 2. A useless argument (over-keying), with a measured saving ------------
PRICES = {("A1", "USD"): 9.99, ("A1", "EUR"): 8.99}
shop = kv.Cache(name="price")

@kv.cached(key=lambda sku, currency, trace_id: (sku, currency, trace_id), cache=shop)
def price(sku, currency, trace_id):      # trace_id never changes the price
    return PRICES[(sku, currency)]

for t in ("t-1", "t-2", "t-3", "t-4"):   # same product+currency, different trace ids
    price("A1", "USD", t)

print("LEAKS (correctness):")
for v in kv.violations():
    print("  -", str(v).split(". ")[0] + ".")
print()
print("OVER-KEYING (cost):")
for o in kv.over_keys():
    print("  -", o.path, "never changes the result")
print()
entries, distinct, waste = shop.efficiency()
print(f"CACHE EFFICIENCY (price cache): {entries} entries holding {distinct} distinct value "
      f"-> {waste:.0%} redundant.")
print(f"Dropping the over-keyed input collapses {entries} entries to {distinct}, "
      f"a {waste:.0%} cut, turning repeat calls into hits.")
