"""The 14 held-out cache-key bugs (see HELDOUT_METHOD.md), converted after Keyed Values 0.2
was frozen. Same structure as cases.py: before/after as (compute, key), `bypass` for fixes that
stop caching in a situation, and two scenarios (single, pair) fixed before scoring."""
from types import SimpleNamespace as NS

import keyed_values as kv   # swapped for the 0.1 module by the scorer

GH = "https://github.com/"
CASES = []


def case(**kw):
    kw.setdefault("shared", True)
    kw.setdefault("bypass", None)
    kw.setdefault("ignore", ())
    CASES.append(kw)


# HO-01 Discourse 024e5bcf2: lib/middleware/anonymous_cache.rb. The key's XHR partition used an
# exact, case-insensitive comparison; Rails renders XHR for any value containing the substring.
def ho1_render(req):
    v = req.headers.get("X-Requested-With")
    is_xhr = v is not None and "xmlhttprequest" in v.lower()            # ActionDispatch xhr?
    return f"{'JSON' if is_xhr else 'HTML'} body for {req.path}"

def ho1_key_before(req):
    v = req.headers.get("X-Requested-With")
    return (req.path, "t" if v is not None and v.lower() == "xmlhttprequest" else "f")

def ho1_key_after(req):
    v = req.headers.get("X-Requested-With")
    return (req.path, "t" if v is not None and "xmlhttprequest" in v.lower() else "f")

def _ho1(h):
    return (NS(path="/latest", headers={} if h is None else {"X-Requested-With": h}),)

case(id="HO-01", commit=GH + "discourse/discourse/commit/024e5bcf2", project="discourse/discourse",
     before=(ho1_render, ho1_key_before), after=(ho1_render, ho1_key_after),
     single=[_ho1("not-XMLHttpRequest")], pair=[_ho1(None), _ho1("not-XMLHttpRequest")])


# HO-02 Discourse 6735ce7e2: app/controllers/application_controller.rb. The username header was
# added to every response, including publicly cacheable asset responses.
def ho2_before(req):
    body = f"asset {req.path}"
    if req.current_user is not None:
        body += f"\nX-Discourse-Username: {req.current_user.username}"
    return body

def ho2_after(req):
    return f"asset {req.path}"          # header only on private / no-store responses (not cached)

def ho2_key(req):
    return (req.path,)

def _ho2(name):
    return (NS(path="/assets/app.js", current_user=NS(username=name)),)

case(id="HO-02", commit=GH + "discourse/discourse/commit/6735ce7e2", project="discourse/discourse",
     before=(ho2_before, ho2_key), after=(ho2_after, ho2_key),
     single=[_ho2("ana")], pair=[_ho2("ana"), _ho2("bo")])


# HO-03 Directus 92640bd6: api/src/permissions/lib/fetch-permissions.ts. Permissions were cached
# after dynamic variables ($CURRENT_USER.*, $NOW ...) were filled in; the key held only policies,
# action, collections and user/role/roles/app.
DYN = {"department": "sales"}

def _dyn():
    return dict(DYN)

def ho3_before(ctx):
    dyn = kv.read("dynamic_values")
    return f"rows where department = {dyn['department']} (policies {ctx.policies}, {ctx.action})"

def ho3_after(ctx):
    return f"rows where department = $CURRENT_USER.department (policies {ctx.policies}, {ctx.action})"

def ho3_key(ctx):
    return (ctx.policies, ctx.action, ctx.user, ctx.role)

case(id="HO-03", commit=GH + "directus/directus/commit/92640bd6", project="directus/directus",
     before=(ho3_before, ho3_key), after=(ho3_after, ho3_key),
     single=[(NS(policies="p1", action="read", user="u1", role="r1"),)],
     pair=[(NS(policies="p1", action="read", user="u1", role="r1"),), "SET department=support",
           (NS(policies="p1", action="read", user="u1", role="r1"),)],
     sources={"dynamic_values": _dyn},
     notes="The dynamic values are an ambient source; the pair changes the user's department between calls.")


# HO-04 Directus 6ea2891b: api/src/services/graphql/index.ts, getSchema cache key lacked scope.
def ho4_schema(svc):
    return f"{svc.scope} {svc.type} schema for role {svc.role}"

def ho4_key_before(svc):
    return f"{svc.type}_{svc.role}_{svc.user}"

def ho4_key_after(svc):
    return f"{svc.scope}_{svc.type}_{svc.role}_{svc.user}"

def _ho4(scope):
    return (NS(scope=scope, type="schema", role="r1", user="u1"),)

case(id="HO-04", commit=GH + "directus/directus/commit/6ea2891b", project="directus/directus",
     before=(ho4_schema, ho4_key_before), after=(ho4_schema, ho4_key_after),
     single=[_ho4("items")], pair=[_ho4("items"), _ho4("system")])


# HO-05 Directus 84cb5028: api/src/controllers/assets.ts. format=auto picks the image format from
# Accept, but responses did not Vary on Accept (shared caches keyed by URL only).
def ho5_asset(req):
    accept = req.headers.get("Accept") or ""
    fmt = "avif" if "image/avif" in accept else "webp" if "image/webp" in accept else "jpg"
    return f"{req.path} as {fmt}"

def ho5_key_before(req):
    return (req.path,)

def ho5_key_after(req):
    return (req.path, req.headers.get("Accept"))

def _ho5(acc):
    return (NS(path="/assets/1?format=auto", headers={"Accept": acc}),)

case(id="HO-05", commit=GH + "directus/directus/commit/84cb5028", project="directus/directus",
     before=(ho5_asset, ho5_key_before), after=(ho5_asset, ho5_key_after),
     single=[_ho5("image/avif,image/webp")], pair=[_ho5("image/avif,image/webp"), _ho5("image/jpeg")])


# HO-06 Django 8acd00072: django/core/cache/utils.py make_template_fragment_key joined vary_on
# arguments with ':' (no length), so ["a:b"] and ["a", "b"] collided.
def ho6_fragment(name, vary_on):
    return f"<{name}> for " + " | ".join(str(a) for a in vary_on)

def ho6_key_before(name, vary_on):
    return (name, "".join(f"{a}:" for a in vary_on))

def ho6_key_after(name, vary_on):
    return (name, "".join(f"{len(str(a))}:{a}," for a in vary_on))

case(id="HO-06", commit=GH + "django/django/commit/8acd00072", project="django/django",
     before=(ho6_fragment, ho6_key_before), after=(ho6_fragment, ho6_key_after),
     single=[("sidebar", ["a:b"])], pair=[("sidebar", ["a:b"]), ("sidebar", ["a", "b"])])


# HO-07 Django 65acb3cc2: django/utils/cache.py _generate_cache_key concatenated vary header
# values with no delimiter, so A="ab",B="" and A="a",B="b" collided.
def ho7_view(req):
    return f"A={req.headers.get('A')!r} B={req.headers.get('B')!r}"

def ho7_key_before(req):
    parts = ""
    for h in ("A", "B"):
        v = req.headers.get(h)
        if v is not None:
            parts += v
    return (req.path, parts)

def ho7_key_after(req):
    parts = ""
    for h in ("A", "B"):
        v = req.headers.get(h)
        if v is None:
            v = ""
        parts += f"{len(v)}:{v},"
    return (req.path, parts)

def _ho7(a, b):
    return (NS(path="/p", headers={"A": a, "B": b}),)

case(id="HO-07", commit=GH + "django/django/commit/65acb3cc2", project="django/django",
     before=(ho7_view, ho7_key_before), after=(ho7_view, ho7_key_after),
     single=[_ho7("ab", "c")], pair=[_ho7("ab", "c"), _ho7("a", "bc")],
     notes="The fixed version still maps a missing header and an empty one alike; Django fixed that "
           "later as CVE-2026-113593 (case DJANGO-2 of the original set).")


# HO-08 Django 42aa0b336: has_vary_header did not strip whitespace, so 'Vary: Cookie ' was not
# recognised and the guard against caching cookie-setting responses (CVE-2026-48588) was skipped.
def ho8_view(req):
    kv.mark_private("response sets a session cookie")
    return f"page {req.path}\nSet-Cookie: sessionid=new\nVary: Cookie "

def ho8_key(req):
    return (req.path,)

def ho8_bypass(req):
    return True                    # whitespace-stripped Vary check now recognises Cookie

case(id="HO-08", commit=GH + "django/django/commit/42aa0b336", project="django/django",
     before=(ho8_view, ho8_key), after=(ho8_view, ho8_key), bypass=ho8_bypass,
     single=[(NS(path="/login", headers={"Cookie": "theme=dark"}),)],
     pair=[(NS(path="/login", headers={"Cookie": "theme=dark"}),), (NS(path="/login", headers={"Cookie": "theme=light"}),)])


# HO-09 undici 14427ca: lib/handler/cache-handler.js. A background 304 revalidation that added a
# Vary field refreshed the stored entry, still keyed on the old Vary fields.
def ho9_response(req):
    return f"body varying on A={req.headers.get('A')} and B={req.headers.get('B')}"   # new Vary: A, B

def ho9_key(req):
    return (req.origin, req.path, req.headers.get("A"))                                # old Vary: A

def ho9_bypass(req):
    return req.revalidation_changed_vary

def _ho9(b):
    return (NS(origin="https://api", path="/r", revalidation_changed_vary=True, headers={"A": "1", "B": b}),)

case(id="HO-09", commit=GH + "nodejs/undici/commit/14427ca", project="nodejs/undici",
     before=(ho9_response, ho9_key), after=(ho9_response, ho9_key), bypass=ho9_bypass,
     single=[_ho9("x")], pair=[_ho9("x"), _ho9("y")])


# HO-10 undici 270a863: lib/interceptor/cache.js. Key = origin + path, but an explicit Host header
# names the target authority.
def ho10_response(req):
    return f"vhost {req.headers.get('host') or req.origin} {req.path}"

def ho10_key(req):
    return (req.origin, req.method, req.path)

def ho10_bypass(req):
    h = req.headers.get("host")
    return h is not None and h.lower() != req.origin.split("://")[1].lower()

def _ho10(host):
    return (NS(origin="https://a.example", method="GET", path="/", headers={"host": host}),)

case(id="HO-10", commit=GH + "nodejs/undici/commit/270a863", project="nodejs/undici",
     before=(ho10_response, ho10_key), after=(ho10_response, ho10_key), bypass=ho10_bypass,
     single=[_ho10("b.example")], pair=[_ho10("b.example"), _ho10("c.example")])


# HO-11 undici caf6194 (CVE-2026-85152): cache identity came from caller-controlled request
# metadata (opts.origin) instead of the dispatcher's real origin.
def ho11_response(req):
    return f"response from {req.dispatcher_origin}{req.path}"

def ho11_key_before(req):
    return (req.opts_origin, req.path)

def ho11_key_after(req):
    return (req.dispatcher_origin, req.path)

def _ho11(real):
    return (NS(opts_origin="https://a.example", dispatcher_origin=real, path="/"),)

case(id="HO-11", commit=GH + "nodejs/undici/commit/caf6194", project="nodejs/undici",
     before=(ho11_response, ho11_key_before), after=(ho11_response, ho11_key_after),
     single=[_ho11("https://b.example")], pair=[_ho11("https://a.example"), _ho11("https://b.example")])


# HO-12 axios-cache-interceptor 87603a0: a concurrent request reusing a pending response skipped
# the Vary check when the cached entry had no stored vary metadata.
def ho12_response(config):
    return f"data for {config.headers.get('Authorization')}"          # upstream: Vary: Authorization

def ho12_key_before(config):
    return (config.method, config.url)

def ho12_key_after(config):
    return (config.method, config.url, config.headers.get("Authorization"))

def _ho12(tok):
    return (NS(method="get", url="/me", headers={"Authorization": tok}),)

case(id="HO-12", commit=GH + "arthurfiorette/axios-cache-interceptor/commit/87603a0",
     project="arthurfiorette/axios-cache-interceptor",
     before=(ho12_response, ho12_key_before), after=(ho12_response, ho12_key_after),
     single=[_ho12("Bearer A")], pair=[_ho12("Bearer A"), _ho12("Bearer B")])


# HO-13 Wagtail b5a631bf: wagtail/models/pages.py. Pages with an ajax_template render a different
# template for X-Requested-With requests but did not Vary on it.
def ho13_serve(req):
    xhr = req.headers.get("X-Requested-With") == "XMLHttpRequest"
    return f"{'ajax fragment' if xhr else 'full page'} {req.path}"

def ho13_key_before(req):
    return (req.path,)

def ho13_key_after(req):
    return (req.path, req.headers.get("X-Requested-With"))

def _ho13(h):
    return (NS(path="/blog/", headers={} if h is None else {"X-Requested-With": h}),)

case(id="HO-13", commit=GH + "wagtail/wagtail/commit/b5a631bf", project="wagtail/wagtail",
     before=(ho13_serve, ho13_key_before), after=(ho13_serve, ho13_key_after),
     single=[_ho13("XMLHttpRequest")], pair=[_ho13(None), _ho13("XMLHttpRequest")])


# HO-14 Nuxt 7e50fe74: packages/vue-renderer/src/renderers/modern.js. Server "modern" mode chose
# modern or legacy bundles from User-Agent without Vary: User-Agent.
def ho14_render(req):
    ua = req.headers.get("User-Agent") or ""
    return f"page {req.path} with {'modern' if 'Chrome/9' in ua else 'legacy'} bundle"

def ho14_key_before(req):
    return (req.path,)

def ho14_key_after(req):
    return (req.path, req.headers.get("User-Agent"))

def _ho14(ua):
    return (NS(path="/", headers={"User-Agent": ua}),)

case(id="HO-14", commit=GH + "nuxt/nuxt/commit/7e50fe74", project="nuxt/nuxt",
     before=(ho14_render, ho14_key_before), after=(ho14_render, ho14_key_after),
     single=[_ho14("Chrome/99")], pair=[_ho14("Chrome/99"), _ho14("MSIE 11")])
