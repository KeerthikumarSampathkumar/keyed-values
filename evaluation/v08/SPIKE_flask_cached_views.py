import sys, contextlib; sys.path.insert(0,"/tmp/v23/kv")
import flask
from flask import Flask, request, g
from flask_caching import Cache
import keyed_values as kv
app=Flask(__name__); cache=Cache(app, config={"CACHE_TYPE":"SimpleCache"})

@contextlib.contextmanager
def ambient(tracked):
    ctx = flask.globals.request_ctx._get_current_object()
    old = ctx.request; ctx.request = tracked
    try: yield
    finally: ctx.request = old

def kv_view_cache(**opts):
    def deco(view):
        real = cache.cached(**opts)(view)
        def key(req):
            with ambient(req): return real.make_cache_key()
        def inner(req):
            with ambient(req): return view()
        checked = kv.cached(key=key)(inner)
        def wrapper():
            return checked(request._get_current_object())
        wrapper.__name__ = view.__name__
        return wrapper
    return deco

def leaky():  return "q=" + request.args.get("q", "") + " ua=" + request.headers.get("User-Agent", "")
def covered(): return "q=" + request.args.get("q", "")
def clean():  return "page " + request.path

def check(view, key_query=False, mode="deferred"):
    kv.clear_violations(); kv.clear_pending(); kv.configure(mode=mode)
    opts = {"timeout": 60, "query_string": key_query}
    f = kv_view_cache(**opts)(view); out=[]
    try:
        for q, ua in [("a","A"),("b","B")]:
            with app.test_request_context("/p?q="+q, headers={"User-Agent": ua}):
                out.append(f())
        if mode=="deferred": out += [str(v)[:95] for v in kv.flush(raise_on_violation=False).violations]
    except Exception as e: out=[type(e).__name__+": "+str(e)[:150]]
    return out
for name, v, qs in [("leaky view, key=path", leaky, False), ("q covered by query_string=True", covered, True), ("clean view", clean, False)]:
    for mode in ["strict","deferred"]:
        print(f"{name:32} {mode:9}", check(v, qs, mode))
