"""Part M of PLAN.md: for each request input a Django view can read, do two callers who differ only in that input share one cached response?
Runs in the Python environment it is started from (that environment's Django is the one tested).
usage: python3 mechanism.py --all            -> JSON list on stdout (one entry per read x variant)
       python3 mechanism.py --one NAME VARIANT  (VARIANT: plain | declared)
Outcome per read: 'not cached' (a control pair of IDENTICAL requests ran the view twice), 'shared' (the pair that differs in one input ran
the view once), 'separate' (ran it twice)."""
import json
import os
import subprocess
import sys

# name: (view source, decorator for the declared variant, settings dict, prep, request pair)
# request spec: client index, method, path, extra (WSGI environ keys), cookies
def _g(path="/v/", extra=None, cookies=None, client=0, method="get"):
    return dict(client=client, method=method, path=path, extra=extra or {}, cookies=cookies or {})

CASES = {
    "auth_headers": dict(
        view="return HttpResponse(str(request.headers.get('Authorization', 'anon')))",
        declared="vary_on_headers('Authorization')", prep=None,
        pair=[_g(extra={"HTTP_AUTHORIZATION": "Bearer A"}), _g(extra={"HTTP_AUTHORIZATION": "Bearer B"}, client=1)]),
    "auth_meta": dict(
        view="return HttpResponse(str(request.META.get('HTTP_AUTHORIZATION', 'anon')))",
        declared="vary_on_headers('Authorization')", prep=None,
        pair=[_g(extra={"HTTP_AUTHORIZATION": "Bearer A"}), _g(extra={"HTTP_AUTHORIZATION": "Bearer B"}, client=1)]),
    "tenant_headers": dict(
        view="return HttpResponse(str(request.headers.get('X-Tenant', 'none')))",
        declared="vary_on_headers('X-Tenant')", prep=None,
        pair=[_g(extra={"HTTP_X_TENANT": "acme"}), _g(extra={"HTTP_X_TENANT": "globex"}, client=1)]),
    "tenant_meta": dict(
        view="return HttpResponse(str(request.META.get('HTTP_X_TENANT', 'none')))",
        declared="vary_on_headers('X-Tenant')", prep=None,
        pair=[_g(extra={"HTTP_X_TENANT": "acme"}), _g(extra={"HTTP_X_TENANT": "globex"}, client=1)]),
    "accept_headers": dict(
        view="return HttpResponse(str(request.headers.get('Accept', 'none')))",
        declared="vary_on_headers('Accept')", prep=None,
        pair=[_g(extra={"HTTP_ACCEPT": "application/json"}), _g(extra={"HTTP_ACCEPT": "text/html"}, client=1)]),
    "cookie_direct": dict(
        view="return HttpResponse(str(request.COOKIES.get('theme', 'none')))",
        declared="vary_on_cookie", prep=None,
        pair=[_g(cookies={"theme": "dark"}), _g(cookies={"theme": "light"}, client=1)]),
    "session_direct": dict(
        view="return HttpResponse(str(request.session.get('k', 'none')))",
        declared="vary_on_cookie", prep="sessions",
        pair=[_g(), _g(client=1)]),
    "user_session": dict(
        view="return HttpResponse(str(request.user))",
        declared="vary_on_cookie", prep="users",
        pair=[_g(), _g(client=1)]),
    "user_drf_token": dict(
        view=None, declared="vary_on_headers('Authorization')", prep="tokens", drf=True,
        pair=[_g(extra={"HTTP_AUTHORIZATION": "Token {tokenA}"}), _g(extra={"HTTP_AUTHORIZATION": "Token {tokenB}"}, client=1)]),
    "language": dict(
        view="from django.utils.translation import get_language\n    return HttpResponse(str(get_language()))",
        declared="vary_on_headers('Accept-Language')", prep=None, locale=True,
        pair=[_g(extra={"HTTP_ACCEPT_LANGUAGE": "en"}), _g(extra={"HTTP_ACCEPT_LANGUAGE": "fr"}, client=1)]),
    "get_q": dict(
        view="return HttpResponse(str(request.GET.get('q', '')))",
        declared="vary_on_headers('Accept')", prep=None,
        pair=[_g(path="/v/?q=1"), _g(path="/v/?q=2", client=1)]),
    "host": dict(
        view="return HttpResponse(str(request.get_host()))",
        declared="vary_on_headers('Host')", prep=None,
        pair=[_g(extra={"HTTP_HOST": "a.example.com"}), _g(extra={"HTTP_HOST": "b.example.com"}, client=1)]),
    "method_head_get": dict(
        view="return HttpResponse(str(request.method))",
        declared="vary_on_headers('Accept')", prep=None,
        pair=[_g(method="head"), _g(method="get", client=1)]),
    "post": dict(
        view="return HttpResponse(str(request.POST.get('p', 'none')))",
        declared="vary_on_headers('Accept')", prep=None,
        pair=[_g(method="post"), _g(method="post", client=1)]),
}


def classify(control_calls, pair_calls):
    """control_calls: view runs for two IDENTICAL requests; pair_calls: view runs for the two that differ in one input."""
    if control_calls >= 2:
        return "not cached"
    return "shared" if pair_calls <= 1 else "separate"


def run_one(name, variant):
    spec = CASES[name]
    from django.conf import settings
    mw = []
    apps = ["django.contrib.auth", "django.contrib.contenttypes", "django.contrib.sessions"]
    if spec.get("drf"):
        apps += ["rest_framework", "rest_framework.authtoken"]
    if spec["prep"] in ("sessions", "users"):
        mw += ["django.contrib.sessions.middleware.SessionMiddleware"]
        if spec["prep"] == "users":
            mw += ["django.contrib.auth.middleware.AuthenticationMiddleware"]
    if spec.get("locale"):
        mw += ["django.middleware.locale.LocaleMiddleware"]
    settings.configure(
        DEBUG=False, SECRET_KEY="x", ROOT_URLCONF="mechanism_urls", ALLOWED_HOSTS=["*"], INSTALLED_APPS=apps, MIDDLEWARE=mw,
        CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
        DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}}, USE_TZ=True,
        USE_I18N=True, LANGUAGE_CODE="en", LANGUAGES=[("en", "English"), ("fr", "French")], CACHE_MIDDLEWARE_SECONDS=60)
    import django
    django.setup()
    import types
    from django.core.management import call_command
    from django.http import HttpResponse
    from django.test import Client
    from django.urls import path
    from django.views.decorators.cache import cache_page
    from django.views.decorators.vary import vary_on_cookie, vary_on_headers
    call_command("migrate", verbosity=0)
    calls = []
    ns = {"HttpResponse": HttpResponse, "calls": calls, "__name__": "mechanism_views"}
    if spec.get("drf"):
        src = ("from rest_framework.decorators import api_view, authentication_classes, permission_classes\n"
               "from rest_framework.authentication import TokenAuthentication\n"
               "from rest_framework.response import Response\n"
               "@api_view(['GET'])\n@authentication_classes([TokenAuthentication])\n@permission_classes([])\n"
               "def view(request):\n    calls.append(1)\n    return Response(str(request.user))\n")
    else:
        src = "def view(request):\n    calls.append(1)\n    " + spec["view"] + "\n"
    exec(src, ns)
    view = ns["view"]
    if variant == "declared":
        view = eval(spec["declared"], {"vary_on_headers": vary_on_headers, "vary_on_cookie": vary_on_cookie})(view) \
            if spec["declared"].startswith("vary_on_headers") else vary_on_cookie(view)
    mod = types.ModuleType("mechanism_urls")
    mod.urlpatterns = [path("v/", cache_page(60)(view))]
    sys.modules["mechanism_urls"] = mod
    from django.core.cache import cache
    ctx = {}
    clients_for = lambda: [Client(), Client()]

    def prepare(clients):
        if spec["prep"] == "users":
            from django.contrib.auth.models import User
            for i, nm in enumerate(["alice", "bob"]):
                u = User.objects.get_or_create(username=nm)[0]
                clients[i].force_login(u)
        elif spec["prep"] == "sessions":
            for i, val in enumerate(["A", "B"]):
                s = clients[i].session
                s["k"] = val
                s.save()
                clients[i].cookies[settings.SESSION_COOKIE_NAME] = s.session_key
        elif spec["prep"] == "tokens":
            from django.contrib.auth.models import User
            from rest_framework.authtoken.models import Token
            for nm, key in (("alice", "tokenA"), ("bob", "tokenB")):
                u = User.objects.get_or_create(username=nm)[0]
                ctx[key] = Token.objects.get_or_create(user=u)[0].key

    def send(clients, rs):
        c = clients[rs["client"]]
        for k, v in rs["cookies"].items():
            c.cookies[k] = v
        extra = {k: v.format(**ctx) for k, v in rs["extra"].items()}
        r = getattr(c, rs["method"])(rs["path"], **extra)
        return r

    def trial(reqs):
        cache.clear()
        calls.clear()
        clients = clients_for()
        prepare(clients)
        out = [send(clients, rs) for rs in reqs]
        return len(calls), out

    first = spec["pair"][0]
    control = [first, dict(first, client=0)]
    control_calls, _ = trial(control)
    pair_calls, resp = trial(spec["pair"])
    bodies = [r.content.decode() if r.content else "" for r in resp]
    return dict(read=name, variant=variant, outcome=classify(control_calls, pair_calls), control_view_runs=control_calls,
                pair_view_runs=pair_calls, bodies=bodies, vary=[r.headers.get("Vary") for r in resp],
                django=django.get_version())


def main(argv):
    if argv[:1] == ["--one"]:
        print(json.dumps(run_one(argv[1], argv[2])))
        return
    if argv[:1] == ["--all"]:
        out = []
        for name in CASES:
            for variant in ("plain", "declared"):
                p = subprocess.run([sys.executable, os.path.abspath(__file__), "--one", name, variant], capture_output=True, text=True,
                                   cwd=os.path.dirname(os.path.abspath(__file__)))
                if p.returncode != 0:
                    out.append(dict(read=name, variant=variant, outcome="error", error=p.stderr.strip().splitlines()[-1:] or ["?"]))
                else:
                    out.append(json.loads(p.stdout.strip().splitlines()[-1]))
        print(json.dumps(out, indent=1))
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
