"""The 21 real cache-key bugs, converted to Python against the Keyed Values library.

Each case gives `before` and `after` as (compute, key, ignore) built from small stand-ins for
the project's objects, plus two scenarios fixed before scoring:
  single: one ordinary call
  pair:   two calls that differ only in the input the bug omitted
`bypass` (after only) models fixes that stop caching in a situation instead of changing the key.
"""
import hashlib
from types import SimpleNamespace as NS

import keyed_values as kv

GH = "https://github.com/"
CASES = []


def case(**kw):
    kw.setdefault("shared", True)
    kw.setdefault("bypass", None)
    kw.setdefault("ignore", ())
    CASES.append(kw)


def sha(x):
    return hashlib.sha256(str(x).encode()).hexdigest()[:16]


def llm(prompt, **params):          # stand-in for a model call: output depends on everything sent
    return f"answer({prompt!r}, {sorted(params.items())!r})"


# ---------------------------------------------------------------------------
# LiteLLM
# ---------------------------------------------------------------------------
# litellm/caching/caching.py: semantic cache bucket = tenant scope (key/team/org) + prompt
# embedding. The answer is generated for the end user (forwarded as the `user` field).
# Prompt similarity is modelled as an exact match.
def l1_comp(req):
    return llm(req.messages[-1]["content"], user=req.end_user_id)

def l1_key_before(req):
    return (req.team_id, req.messages[-1]["content"])

def l1_key_after(req):
    return (req.team_id, req.end_user_id, req.messages[-1]["content"])

def _l1(user):
    return (NS(team_id="t1", end_user_id=user, messages=[{"role": "user", "content": "my balance?"}]),)

case(id="LITELLM-1", project="BerriAI/litellm", commit=GH + "BerriAI/litellm/commit/16db51e2cfc2",
     source="litellm/caching/caching.py, _get_semantic_cache_tenant_scope",
     before=(l1_comp, l1_key_before), after=(l1_comp, l1_key_after),
     single=[_l1("alice")], pair=[_l1("alice"), _l1("bob")],
     notes="Judgment: the answer belongs to the end user because LiteLLM forwards the end-user id.")


# get_cache_key iterated a fixed list of known params; image size/quality were not in it.
def l2_comp(kwargs):
    return llm(kwargs["prompt"], model=kwargs["model"], size=kwargs["size"], quality=kwargs["quality"])

def l2_key_before(kwargs):
    return (kwargs["model"], kwargs["prompt"])

def l2_key_after(kwargs):
    return (kwargs["model"], kwargs["prompt"], kwargs["size"], kwargs["quality"])

def _l2(size):
    return ({"model": "img-1", "prompt": "a cat", "size": size, "quality": "hd"},)

case(id="LITELLM-2", project="BerriAI/litellm", commit=GH + "BerriAI/litellm/commit/214d299cccd3",
     source="litellm/caching/caching.py, Cache.get_cache_key",
     before=(l2_comp, l2_key_before), after=(l2_comp, l2_key_after),
     single=[_l2("1024x1024")], pair=[_l2("1024x1024"), _l2("256x256")])


# extra_body was sent to the provider but not keyed by default.
def l3_comp(kwargs):
    return llm(kwargs["messages"], model=kwargs["model"], extra_body=dict(kwargs["extra_body"]))

def l3_key_before(kwargs):
    return (kwargs["model"], kwargs["messages"])

def l3_key_after(kwargs):
    eb = {k: v for k, v in kwargs["extra_body"].items() if k not in ("continuation_token", "return_token_ids")}
    return (kwargs["model"], kwargs["messages"], eb)

def _l3(thinking):
    return ({"model": "m", "messages": "hi", "extra_body": {"chat_template_kwargs": {"enable_thinking": thinking}}},)

case(id="LITELLM-3", project="BerriAI/litellm", commit=GH + "BerriAI/litellm/commit/931d756ac284",
     source="litellm/caching/caching.py, Cache.get_cache_key",
     before=(l3_comp, l3_key_before), after=(l3_comp, l3_key_after),
     single=[_l3(True)], pair=[_l3(True), _l3(False)])


# ---------------------------------------------------------------------------
# Directus: api/src/utils/get-cache-key.ts
# ---------------------------------------------------------------------------
def d1_comp(req):
    acc = req.accountability
    scope = f"share:{acc.share}" if acc.share else f"user:{acc.user}"      # permission filtering
    return f"items visible to {scope} at {req.path}?{req.sanitized_query}"

def d1_key_before(req):
    return ("v1", req.path, req.sanitized_query, req.accountability.user)

def d1_key_after(req):
    return ("v1", req.path, req.sanitized_query, req.accountability.user, req.accountability.share)

def _d1(share):
    return (NS(path="/items/docs", sanitized_query="limit=10", accountability=NS(user=None, share=share)),)

case(id="DIRECTUS-1", project="directus/directus", commit=GH + "directus/directus/commit/7ba4efb97525",
     source="api/src/utils/get-cache-key.ts, getCacheKey",
     before=(d1_comp, d1_key_before), after=(d1_comp, d1_key_after),
     single=[_d1("share-A")], pair=[_d1("share-A"), _d1("share-B")])


def d2_comp(req):
    return f"flow result for token={req.query.get('token')}"

def d2_key_before(req):
    return ("v1", req.path, req.sanitized_query)

def d2_key_after(req):
    return ("v1", req.path, req.sanitized_query, req.query if req.is_flow_trigger else None)

def _d2(tok):
    return (NS(path="/flows/trigger/abc", sanitized_query="", query={"token": tok}, is_flow_trigger=True),)

case(id="DIRECTUS-2", project="directus/directus", commit=GH + "directus/directus/commit/9b82d1284836",
     source="api/src/utils/get-cache-key.ts, getCacheKey",
     before=(d2_comp, d2_key_before), after=(d2_comp, d2_key_after),
     single=[_d2("x1")], pair=[_d2("x1"), _d2("x2")])


# ---------------------------------------------------------------------------
# django-cms
# ---------------------------------------------------------------------------
PERMS = {(1, 1): True, (1, 2): False}

def c1_comp(user, site, key):
    return PERMS.get((user.pk, site.pk), False)          # can the user change pages on this site?

def c1_key_before(user, site, key):
    return (user.pk, key)

def c1_key_after(user, site, key):
    return (user.pk, site.pk, key)

case(id="DJANGOCMS-1", project="django-cms/django-cms", commit=GH + "django-cms/django-cms/commit/450c700e3bea",
     source="cms/cache/permissions.py, get_cache_key",
     before=(c1_comp, c1_key_before), after=(c1_comp, c1_key_after),
     single=[(NS(pk=1), NS(pk=1), "change_page")],
     pair=[(NS(pk=1), NS(pk=1), "change_page"), (NS(pk=1), NS(pk=2), "change_page")])


# cms/cache/page.py: page cache key = path + language; plugins can vary on headers.
def c2_comp(req):
    device = req.headers.get("X-Device")                # a plugin renders per device
    return f"page {req.path} lang={req.language} device={device}"

def c2_key_before(req):
    return (req.path, req.language)

def c2_key_after(req):
    return (req.path, req.language, tuple(req.headers.get(h) for h in req.vary_on))

def _c2(dev):
    return (NS(path="/home", language="en", headers={"X-Device": dev}, vary_on=("X-Device",)),)

case(id="DJANGOCMS-2", project="django-cms/django-cms", commit=GH + "django-cms/django-cms/commit/8758714b865f",
     source="cms/cache/page.py, _page_cache_key",
     before=(c2_comp, c2_key_before), after=(c2_comp, c2_key_after),
     single=[_c2("mobile")], pair=[_c2("mobile"), _c2("desktop")])


# ---------------------------------------------------------------------------
# Discourse
# ---------------------------------------------------------------------------
# plugins/discourse-data-explorer: cached_result(query, params) filtered by the viewer's guardian.
def s1_comp(query, params, viewer):
    rows = f"rows of query {query.id} {params}"
    hidden = "" if viewer.admin else f" minus what user {viewer.id} cannot see"
    return rows + hidden

def s1_key_before(query, params, viewer):
    return (query.id, params)

def s1_key_after(query, params, viewer):
    scope = "admin" if viewer.admin else viewer.id
    return (query.id, params, scope)

case(id="DISCOURSE-1", project="discourse/discourse", commit=GH + "discourse/discourse/commit/71d7e3e547ef",
     source="plugins/discourse-data-explorer/lib/.../query_runner.rb, cached_result",
     before=(s1_comp, s1_key_before), after=(s1_comp, s1_key_after),
     single=[(NS(id=7), "{}", NS(admin=False, id=42))],
     pair=[(NS(id=7), "{}", NS(admin=True, id=1)), (NS(id=7), "{}", NS(admin=False, id=42))])


# app/controllers/users_controller.rb: summary_cache_key omitted the translation choice (cookie).
def auto_translate(req):
    return req.cookies.get("translate") == "1"

def s2_comp(req):
    return f"summary of {req.user_id} in {req.locale}" + (" (translated)" if auto_translate(req) else "")

def s2_key_before(req):
    return ("user_summary", req.user_id, req.viewer_id, req.locale)

def s2_key_after(req):
    return ("user_summary", req.user_id, req.viewer_id, req.locale, auto_translate(req))

def _s2(cookie):
    return (NS(user_id=5, viewer_id=0, locale="fr", cookies={"translate": cookie}),)

case(id="DISCOURSE-2", project="discourse/discourse", commit=GH + "discourse/discourse/commit/5e9779d4cd41",
     source="app/controllers/users_controller.rb, summary_cache_key",
     before=(s2_comp, s2_key_before), after=(s2_comp, s2_key_after),
     single=[_s2("1")], pair=[_s2("1"), _s2("0")])


# lib/middleware/anonymous_cache.rb: embed responses reflect the Referer.
def s3_comp(req):
    return f"<embed for {req.path} allowed from {req.headers.get('Referer')}>"

def s3_key_before(req):
    return (req.path, req.locale, req.mobile)

def s3_key_after(req):
    ref = req.headers.get("Referer") if req.path.startswith("/embed/") else None
    return (req.path, req.locale, req.mobile, sha(ref) if ref else None)

def _s3(ref):
    return (NS(path="/embed/comments", locale="en", mobile=False, headers={"Referer": ref}),)

case(id="DISCOURSE-3", project="discourse/discourse", commit=GH + "discourse/discourse/commit/db632fd44482",
     source="lib/middleware/anonymous_cache.rb, cache_key",
     before=(s3_comp, s3_key_before), after=(s3_comp, s3_key_after),
     single=[_s3("https://a.example")], pair=[_s3("https://a.example"), _s3("https://b.example")])


# ---------------------------------------------------------------------------
# Tandoor: cookbook/helper/permission_helper.py, has_group_permission (cached groups)
# ---------------------------------------------------------------------------
GROUPS = {(1, "A"): ("admin",), (1, "B"): ("guest",)}

def t1_comp(req):
    return GROUPS[(req.user.pk, req.space.pk)]          # groups in the user's active space

def t1_key_before(req):
    return "GROUP_CACHE_" + str(req.user.pk)

def t1_key_after(req):
    return f"GROUP_CACHE_{req.user.pk}_{req.space.pk}"

def _t1(space):
    return (NS(user=NS(pk=1), space=NS(pk=space)),)

case(id="TANDOOR-1", project="TandoorRecipes/recipes", commit=GH + "TandoorRecipes/recipes/commit/1285f5009aa1",
     source="cookbook/helper/permission_helper.py, has_group_permission",
     before=(t1_comp, t1_key_before), after=(t1_comp, t1_key_after),
     single=[_t1("A")], pair=[_t1("A"), _t1("B")])


# ---------------------------------------------------------------------------
# Spring AI: SemanticCacheAdvisor
# ---------------------------------------------------------------------------
def p1_comp(req):
    return llm(req.user_text, system=req.system_prompt)

def p1_key_before(req):
    return (req.user_text,)

def p1_key_after(req):
    return (req.user_text, sha(req.system_prompt))

def _p1(system):
    return (NS(user_text="what should I eat?", system_prompt=system, principal="ana"),)

case(id="SPRINGAI-1", project="spring-projects/spring-ai", commit=GH + "spring-projects/spring-ai/commit/7b30b500943b",
     source="SemanticCacheAdvisor / DefaultSemanticCache",
     before=(p1_comp, p1_key_before), after=(p1_comp, p1_key_after),
     single=[_p1("You are a chef.")], pair=[_p1("You are a chef."), _p1("You are a doctor.")],
     notes="Java re-expressed in Python.")


def p2_comp(req):
    return llm(req.user_text, system=req.system_prompt, user=req.principal)

def p2_key_before(req):
    return (req.user_text, sha(req.system_prompt))

def p2_key_after(req):
    return (req.user_text, sha(req.principal))

def _p2(who):
    return (NS(user_text="summarise my notes", system_prompt="assistant", principal=who),)

case(id="SPRINGAI-2", project="spring-projects/spring-ai", commit=GH + "spring-projects/spring-ai/commit/be5330988926",
     source="SemanticCacheAdvisor, SemanticCacheScopeResolver",
     before=(p2_comp, p2_key_before), after=(p2_comp, p2_key_after),
     single=[_p2("ana")], pair=[_p2("ana"), _p2("bo")],
     notes="Java re-expressed in Python. After the fix the system prompt is no longer keyed, so a "
           "response that depends on it would be flagged; modelled as in the commit.")


# ---------------------------------------------------------------------------
# undici: lib/util/cache.js, lib/handler/cache-handler.js
# ---------------------------------------------------------------------------
def u1_comp(opts):
    return f"response for {opts.path or '/'}?{opts.query}"

def u1_key_before(opts):
    full = opts.path or "/"
    q = opts.query if opts.path is not None and "?" not in opts.path else None   # path undefined: query dropped
    return (opts.origin, opts.method, full, q)

def u1_key_after(opts):
    full = opts.path or "/"
    return (opts.origin, opts.method, full, opts.query if "?" not in full else None)

def _u1(q):
    return (NS(origin="https://api", method="GET", path=None, query=q),)

case(id="UNDICI-1", project="nodejs/undici", commit=GH + "nodejs/undici/commit/1f57375c4a69",
     source="lib/util/cache.js, makeCacheKey",
     before=(u1_comp, u1_key_before), after=(u1_comp, u1_key_after),
     single=[_u1("page=1")], pair=[_u1("page=1"), _u1("page=2")],
     notes="JavaScript re-expressed in Python.")


def u2_comp(req):
    who = req.headers.get("authorization")              # /me redirects to the caller's profile
    return f"profile page of {who}"

def u2_key(req):
    return (req.origin, req.method, req.path)            # alias key, no credential

def u2_bypass(req):
    return req.redirected and ("authorization" in req.headers or "cookie" in req.headers)

def _u2(tok):
    return (NS(origin="https://app", method="GET", path="/me", redirected=True, headers={"authorization": tok}),)

case(id="UNDICI-2", project="nodejs/undici", commit=GH + "nodejs/undici/commit/26c42c259887",
     source="lib/handler/cache-handler.js, redirect + cache interceptors",
     before=(u2_comp, u2_key), after=(u2_comp, u2_key), bypass=u2_bypass,
     single=[_u2("Bearer A")], pair=[_u2("Bearer A"), _u2("Bearer B")],
     notes="JavaScript re-expressed. Fix: never store credential-bearing redirected responses.")


# ---------------------------------------------------------------------------
# axios-cache-interceptor: src/util/key-generator.ts (+ Vary support)
# ---------------------------------------------------------------------------
def a1_comp(config):
    # upstream answers per Authorization (it sends Vary: Authorization)
    return f"data for {config.headers.get('Authorization')} from {config.url}"

def a1_key_before(config):
    return (config.method, config.url, config.params)

def a1_key_after(config):
    vary = {h: config.headers.get(h) for h in config.vary}
    return (config.method, config.url, config.params, vary)

def _a1(tok):
    return (NS(method="get", url="/api/me", params=None, headers={"Authorization": tok}, vary=("Authorization",)),)

case(id="AXIOS-1", project="arthurfiorette/axios-cache-interceptor",
     commit=GH + "arthurfiorette/axios-cache-interceptor/commit/6e2e8dc9c294",
     source="src/util/key-generator.ts, src/interceptors/request.ts",
     before=(a1_comp, a1_key_before), after=(a1_comp, a1_key_after),
     single=[_a1("Bearer A")], pair=[_a1("Bearer A"), _a1("Bearer B")],
     notes="TypeScript re-expressed. The upstream's Vary header is modelled as the response reading that request header.")


# ---------------------------------------------------------------------------
# Nuxt: packages/nuxt/src/app/composables/fetch.ts (useFetch auto key)
# ---------------------------------------------------------------------------
def n1_comp(opts):
    return f"fetch {opts.method} {opts.url} {opts.params} with {dict(opts.headers)}"

def n1_key_before(opts):
    return ("auto", opts.method, opts.base_url, opts.url, opts.params)

def n1_key_after(opts):
    return ("auto", opts.method, opts.base_url, opts.url, opts.params, opts.headers)

def _n1(lang):
    return (NS(method="GET", base_url="", url="/api/items", params=None, headers={"Accept-Language": lang}),)

case(id="NUXT-1", project="nuxt/nuxt", commit=GH + "nuxt/nuxt/commit/3bde91439a0b",
     source="packages/nuxt/src/app/composables/fetch.ts, useFetch",
     before=(n1_comp, n1_key_before), after=(n1_comp, n1_key_after),
     single=[_n1("en")], pair=[_n1("en"), _n1("fr")],
     notes="TypeScript re-expressed.")


def n2_comp(opts):
    return f"POST {opts.url} body={opts.body!r}"

def n2_key_before(opts):
    segs = ["auto", opts.method, opts.url]
    if opts.body:
        segs.append(opts.body)
    return tuple(segs)

def n2_key_after(opts):
    segs = ["auto", opts.method, opts.url]
    if opts.body is not None:
        segs.append(opts.body)
    return tuple(segs)

def _n2(body):
    return (NS(method="POST", url="/api/count", body=body),)

case(id="NUXT-2", project="nuxt/nuxt", commit=GH + "nuxt/nuxt/commit/5d545d5443f1",
     source="packages/nuxt/src/app/composables/fetch.ts, generateOptionSegments",
     before=(n2_comp, n2_key_before), after=(n2_comp, n2_key_after),
     single=[_n2(0)], pair=[_n2(0), _n2(False)],
     notes="TypeScript re-expressed.")


# ---------------------------------------------------------------------------
# Django: django/middleware/cache.py, django/utils/cache.py
# ---------------------------------------------------------------------------
def j1_comp(req):
    kv.mark_private("response sets a new session cookie")
    return f"page {req.path} + Set-Cookie: sessionid=new"

def j1_key(req):
    return (req.path, req.headers.get("Cookie"))          # learned key: varies on Cookie

def j1_bypass(req):
    return True                                           # response sets a cookie and varies on Cookie

def _j1(cookie):
    return (NS(path="/login", headers={"Cookie": cookie}),)

case(id="DJANGO-1", project="django/django", commit=GH + "django/django/commit/6e365f8d01f2",
     source="django/middleware/cache.py, UpdateCacheMiddleware.process_response",
     before=(j1_comp, j1_key), after=(j1_comp, j1_key), bypass=j1_bypass,
     single=[_j1("theme=dark")], pair=[_j1("theme=dark"), _j1("theme=dark")],
     notes="Before: the guard applied only to cookie-less requests; a request with an unrelated cookie was cached.")


def j2_comp(req):
    v = req.headers.get("X-Mode")
    return "absent" if v is None else f"present:{v!r}"

def j2_key_before(req):
    v = req.headers.get("X-Mode")
    return (req.path, "" if v is None else v)

def j2_key_after(req):
    v = req.headers.get("X-Mode")
    return (req.path, "-," if v is None else f"{len(v)}:{v},")

def _j2(present):
    return (NS(path="/p", headers={"X-Mode": ""} if present else {}),)

case(id="DJANGO-2", project="django/django", commit=GH + "django/django/commit/c0b7e5e4e454",
     source="django/utils/cache.py, _generate_cache_key",
     before=(j2_comp, j2_key_before), after=(j2_comp, j2_key_after),
     single=[_j2(False)], pair=[_j2(False), _j2(True)])


# ---------------------------------------------------------------------------
# Strapi: RelationInputDataManager.js, useRelation query key
# ---------------------------------------------------------------------------
def r1_comp(slug, path, entity_id, default_params):
    return f"relations of {slug}.{path}#{entity_id} locale={default_params.get('locale')}"

def r1_key_before(slug, path, entity_id, default_params):
    return (slug, path, entity_id)

def r1_key_after(slug, path, entity_id, default_params):
    return (slug, path, entity_id, default_params)

case(id="STRAPI-1", project="strapi/strapi", commit=GH + "strapi/strapi/commit/0c2aa6d5bcde",
     source="packages/core/admin/.../RelationInputDataManager.js, useRelation key",
     before=(r1_comp, r1_key_before), after=(r1_comp, r1_key_after),
     single=[("api::page", "rel", 3, {"locale": "en"})],
     pair=[("api::page", "rel", 3, {"locale": "en"}), ("api::page", "rel", 3, {"locale": "fr"})],
     notes="JavaScript (React Query) re-expressed.")
