"""Acceptance tests for Keyed Values 0.8.0: ordinary Django views are checked by the EXISTING cachetools adapter (PLAN_v08.md, section 4, items 11 to 13).
No new library code is expected for these. Written and hashed BEFORE the 0.8.0 code exists; not edited after hashing.
Tested against Django 6.1.4 and cachetools 8.0.5 only. These tests need Django installed; nothing is skipped."""
import cachetools
import pytest
from cachetools.keys import hashkey

import django
from django.conf import settings

if not settings.configured:
    settings.configure(DEBUG=True, SECRET_KEY="x", ALLOWED_HOSTS=["*"],
                       INSTALLED_APPS=["django.contrib.auth", "django.contrib.contenttypes"],
                       DATABASES={"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"}},
                       CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}})
    django.setup()

from django.http import HttpResponse
from django.test import RequestFactory

import keyed_values as kv
from keyed_values.adapters.cachetools_cache import cached

RF = RequestFactory()
MODES = ["strict", "deferred"]


class User:
    def __init__(self, name):
        self.name = name
        self.is_authenticated = True


def make_request(user="ann", q=None, ua="x"):
    r = RF.get("/dash/", {"q": q} if q else {}, HTTP_USER_AGENT=ua)
    r.user = User(user)
    return r


@pytest.fixture(autouse=True)
def _reset():
    kv.clear_violations()
    kv.clear_pending()
    yield
    kv.configure(mode="off")
    kv.clear_violations()
    kv.clear_pending()


def observe(mode, key, view, requests):
    kv.clear_violations()
    kv.configure(mode=mode)
    f = cached(cachetools.LRUCache(10), key=key)(view)
    texts = []
    try:
        for r in requests:
            f(r)
        if mode == "deferred":
            texts += [str(v) for v in kv.flush(raise_on_violation=False).violations]
    except (kv.CoverageError, kv.ConsistencyError) as e:
        texts.append(str(e))
    texts += [str(v) for v in kv.violations()]
    return texts


def path_key(r):
    return hashkey(r.path)


def user_view(request):
    return HttpResponse("hello " + request.user.name)


def get_view(request):
    return HttpResponse("q=" + request.GET.get("q", ""))


def getitem_view(request):
    return HttpResponse("q=" + request.GET["q"])


def meta_view(request):
    return HttpResponse("ua=" + request.META.get("HTTP_USER_AGENT", ""))


def headers_view(request):
    return HttpResponse("ua=" + request.headers.get("User-Agent", ""))


def clean_view(request):
    return HttpResponse("page " + request.path)


# ---- 11 ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", MODES)
def test_11_a_view_reading_the_user_with_a_path_only_key_is_reported(mode):
    texts = observe(mode, path_key, user_view, [make_request("ann"), make_request("bob")])
    assert any("request.user.name" in t for t in texts), texts


# ---- 12 ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", MODES)
@pytest.mark.parametrize("view,needle", [(get_view, "request.GET"), (getitem_view, "request.GET"),
                                          (meta_view, "request.META"), (headers_view, "request.headers")],
                         ids=["GET.get", "GET[...]", "META.get", "headers.get"])
def test_12_reads_of_query_string_and_headers_are_reported(mode, view, needle):
    reqs = [make_request(q="a", ua="A"), make_request(q="b", ua="B")]
    texts = observe(mode, path_key, view, reqs)
    assert any(needle in t for t in texts), texts


# ---- 13 ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("mode", MODES)
def test_13_a_clean_view_gives_no_finding(mode):
    reqs = [make_request(q="a", ua="A"), make_request(q="b", ua="B")]
    assert observe(mode, path_key, clean_view, reqs) == []


@pytest.mark.parametrize("mode", MODES)
def test_13_a_key_that_covers_the_input_read_gives_no_finding(mode):
    assert observe(mode, lambda r: hashkey(r.path, r.user.name), user_view, [make_request("ann"), make_request("bob")]) == []
    reqs = [make_request(q="a"), make_request(q="b")]
    assert observe(mode, lambda r: hashkey(r.path, r.GET.get("q")), get_view, reqs) == []
