import os, sys
sys.path.insert(0, "/tmp/v23/kv")
import django
from django.conf import settings
settings.configure(DEBUG=True, SECRET_KEY="x", ALLOWED_HOSTS=["*"], INSTALLED_APPS=["django.contrib.auth","django.contrib.contenttypes"],
    DATABASES={"default":{"ENGINE":"django.db.backends.sqlite3","NAME":":memory:"}}, CACHES={"default":{"BACKEND":"django.core.cache.backends.locmem.LocMemCache"}})
django.setup()
from django.test import RequestFactory
from django.http import HttpResponse
import cachetools
from cachetools.keys import hashkey
import keyed_values as kv
from keyed_values.adapters.cachetools_cache import cached

rf = RequestFactory()
class U:  # stand-in user
    def __init__(s, n): s.name = n; s.is_authenticated = True
def mk(user, q=None, ua="x"):
    r = rf.get("/dash/", {"q": q} if q else {}, HTTP_USER_AGENT=ua); r.user = U(user); return r

def run(mode, key, view):
    kv.clear_violations(); kv.clear_pending(); kv.configure(mode=mode)
    f = cached(cachetools.LRUCache(10), key=key)(view)
    out = []
    try:
        for r in REQS:
            resp = f(r); out.append(resp.content.decode() if hasattr(resp, "content") else resp)
        if mode == "deferred": out += [str(v)[:100] for v in kv.flush(raise_on_violation=False).violations]
    except Exception as e: out = [type(e).__name__ + ": " + str(e)[:130]]
    return out

def leaky_view(request):                 # reads request.user.name, key is path only
    return HttpResponse("hello " + request.user.name)
def get_view(request):                   # reads request.GET and META
    return HttpResponse("q=" + request.GET.get("q", "") + " ua=" + request.META.get("HTTP_USER_AGENT", ""))
def ok_view(request):
    return HttpResponse("page " + request.path)


REQS=[mk("ann", q="a", ua="A"), mk("ann", q="b", ua="B")]
def get_only(request): return HttpResponse("q=" + request.GET.get("q", ""))
def meta_only(request): return HttpResponse("ua=" + request.META.get("HTTP_USER_AGENT", ""))
def getitem(request): return HttpResponse("q=" + request.GET["q"])
def headers(request): return HttpResponse("ua=" + request.headers.get("User-Agent", ""))
for name, view in [("GET.get",get_only),("META.get",meta_only),("GET[...]",getitem),("request.headers",headers)]:
    for mode in ["strict","deferred"]:
        print(f"{name:16} {mode:9}", run(mode, lambda r: hashkey(r.path), view))
print("-- covered: key includes the query string")
for mode in ["strict","deferred"]:
    print(f"{'GET covered':16} {mode:9}", run(mode, lambda r: hashkey(r.path, r.GET.get("q")), get_only))
