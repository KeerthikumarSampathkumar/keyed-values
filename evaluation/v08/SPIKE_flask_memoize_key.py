import sys; sys.path.insert(0,"/tmp/v23/kv")
from flask import Flask
from flask_caching import Cache
import keyed_values as kv
app=Flask(__name__); cache=Cache(app, config={"CACHE_TYPE":"SimpleCache"})
calls=[]
@cache.memoize(timeout=60)
def f(a, b=0):
    calls.append((a,b)); return a*10+b
with app.app_context():
    k1=f.make_cache_key(f.uncached, 1, b=1); k2=f.make_cache_key(f.uncached, 1, b=2); k3=f.make_cache_key(f.uncached, 1, b=1)
    print("keys:", k1, k2, k3, "stable:", k1==k3, "differs by b:", k1!=k2)
    print("calls so far (key building must not call f):", calls)
    n_before=len(getattr(cache.cache,"_cache",{}))
    f.make_cache_key(f.uncached, 7, b=7)
    print("cache entries before/after building a key:", n_before, len(getattr(cache.cache,"_cache",{})))
    print(f(1,b=1), f(1,b=1), "calls:", calls)
    try: print("outside context:", end=" "); 
    except: pass
try:
    f.make_cache_key(f.uncached, 1, b=1)
except Exception as e: print("outside app context ->", type(e).__name__, str(e)[:80])
