"""The fourth set, in-scope part: 15 cache-key bugs drawn from the Keyed Values corpus (DOI 10.5281/zenodo.25568028)
by the procedure in FOURTH_SET_METHOD.md, converted from the advisory text and the fix commit, before any scoring.
Same structure as cases_third.py: before/after as (compute, key); `bypass` for fixes that stop caching in a
situation; two scenarios (single, pair). Code from Go, Java, TypeScript, Ruby and PHP is re-expressed in Python."""
import hashlib
import json
from types import SimpleNamespace as NS

import keyed_values as kv   # swapped by the scorer

GH = "https://github.com/"
CASES = []


def case(**kw):
    kw.setdefault("shared", True)
    kw.setdefault("bypass", None)
    kw.setdefault("ignore", ())
    CASES.append(kw)


def h(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, default=str).encode()).hexdigest()[:16]


# FS-01 GHSA-4633-3j49-mh5q vercel/next.js 025bf4a5: incremental-cache/index.ts. The fetch cache key
# decoded the request body as UTF-8, so distinct non-UTF-8 byte bodies (0xff, 0xfe) both became U+FFFD and
# shared one entry. The fix hex-encodes the bytes.
def fs1_fetch(req):
    return f"upstream reply to {req.method} {req.url} body={req.body.hex()}"

def fs1_key_before(req):
    return (req.method, req.url, req.body.decode("utf-8", errors="replace"))

def fs1_key_after(req):
    return (req.method, req.url, req.body.hex())

def _fs1(body):
    return (NS(method="POST", url="https://api/x", body=body),)

case(id="FS-01", project="vercel/next.js", commit=GH + "vercel/next.js/commit/025bf4a5f7b4",
     before=(fs1_fetch, fs1_key_before), after=(fs1_fetch, fs1_key_after),
     single=[_fs1(b"\xff")], pair=[_fs1(b"\xff"), _fs1(b"\xfe")])


# FS-02 GHSA-6655-8ph2-63j3 gradio-app/gradio 1c609af6: processing_utils.py save_audio_to_cache. The cached
# file was named by a hash of the sample bytes only; format, sample rate, dtype and shape were left out, so the
# same samples saved at another rate or format returned the first file.
def fs2_save(a):
    return f"file audio.{a.fmt} {a.rate}Hz {a.dtype} {a.shape} of {h(a.samples)}"

def fs2_key_before(a):
    return h(a.samples)

def fs2_key_after(a):
    return h([a.dtype, a.fmt, a.rate, a.shape, a.samples])

def _fs2(rate):
    return (NS(samples=[1, 2, 3, 4], dtype="int16", fmt="wav", rate=rate, shape=(4,)),)

case(id="FS-02", project="gradio-app/gradio", commit=GH + "gradio-app/gradio/commit/1c609af6918b",
     before=(fs2_save, fs2_key_before), after=(fs2_save, fs2_key_after),
     single=[_fs2(16000)], pair=[_fs2(16000), _fs2(44100)])


# FS-03 GHSA-8wgj-6wx8-h5hq symfony/symfony e447e8b9: HttpFoundation Request.php. The request URI could be
# taken from the X-Original-URL / X-Rewrite-URL header, which is not part of a cache key built from the
# request URI. The fix removes the header support, so the page no longer depends on it.
def fs3_page_before(req):
    path = req.headers.get("x-original-url") or req.uri
    return f"page for {path}"

def fs3_page_after(req):
    return f"page for {req.uri}"

def fs3_key(req):
    return (req.method, req.uri)

def _fs3(orig):
    hd = {"x-original-url": orig} if orig else {}
    return (NS(method="GET", uri="/public", headers=hd),)

case(id="FS-03", project="symfony/symfony", commit=GH + "symfony/symfony/commit/e447e8b92148",
     before=(fs3_page_before, fs3_key), after=(fs3_page_after, fs3_key),
     single=[_fs3("/admin")], pair=[_fs3(None), _fs3("/admin")])


# FS-04 GHSA-6vj9-mwq6-2f5v nodemailer/nodemailer a6512dbc: shared/index.ts resolveHostname. The DNS cache is
# keyed by host only but stored the TLS servername of whichever caller resolved the host first. The fix keeps
# the servername out of the cached value and sets it per call.
ADDRS = {"mail.example": ["203.0.113.9"]}

def fs4_resolve_before(opt):
    return {"addresses": ADDRS[opt.host], "servername": opt.servername or opt.host}

def fs4_resolve_after(opt):
    return {"addresses": ADDRS[opt.host]}

def fs4_key(opt):
    return (opt.host,)

def _fs4(sn):
    return (NS(host="mail.example", servername=sn),)

case(id="FS-04", project="nodemailer/nodemailer", commit=GH + "nodemailer/nodemailer/commit/a6512dbcb3c6",
     before=(fs4_resolve_before, fs4_key), after=(fs4_resolve_after, fs4_key),
     single=[_fs4("tenant-a.example")], pair=[_fs4("tenant-a.example"), _fs4("tenant-b.example")])


# FS-05 GHSA-954f-xw44-56r2 jenkinsci/active-directory-plugin 57e78ea7: the authentication cache was looked up by
# user name and domain without the password, so a wrong password for a cached user was accepted. The fix adds a
# Password type to the lookup.
PASSWORDS = {"alice": "s3cret"}

def fs5_login(req):
    return "authenticated" if PASSWORDS[req.user] == req.password else "denied"

def fs5_key_before(req):
    return (req.domain, req.user)

def fs5_key_after(req):
    return (req.domain, req.user, h(req.password))

def _fs5(pw):
    return (NS(domain="corp", user="alice", password=pw),)

case(id="FS-05", project="jenkinsci/active-directory-plugin", commit=GH + "jenkinsci/active-directory-plugin/commit/57e78ea7bb96",
     before=(fs5_login, fs5_key_before), after=(fs5_login, fs5_key_after),
     single=[_fs5("s3cret")], pair=[_fs5("s3cret"), _fs5("wrong")])


# FS-06 GHSA-68g3-v927-f742 vercel/next.js 062f6670: patch-fetch.ts. For fetch(new Request(url), init) the
# cache key was built from the Request alone while native fetch lets `init` override method and body. The fix
# merges them into one effective request first.
def fs6_fetch(inp, init):
    body = init.body if init.body is not None else inp.body
    method = init.method or inp.method
    return f"upstream reply to {method} {inp.url} body={body}"

def fs6_key_before(inp, init):
    return (inp.method, inp.url, inp.body)

def fs6_key_after(inp, init):
    body = init.body if init.body is not None else inp.body
    method = init.method or inp.method
    return (method, inp.url, body)

def _fs6(body):
    return (NS(method="GET", url="https://api/q", body=None), NS(method="POST", body=body))

case(id="FS-06", project="vercel/next.js", commit=GH + "vercel/next.js/commit/062f66700b52",
     before=(fs6_fetch, fs6_key_before), after=(fs6_fetch, fs6_key_after),
     single=[_fs6("a=1")], pair=[_fs6("a=1"), _fs6("a=2")])


# FS-07 GHSA-3924-r96c-gp9w isaacs/minimatch 1c119863: index.ts optionsKey / copyOptions. The compile cache was
# keyed by a score of the options object's own known keys; options carried on the prototype (or a __proto__ key)
# were read by the matcher but scored as "no options". The fix copies to a prototype-less object and scores the
# same keys the matcher reads. Modelled with `own` and `inherited` option maps.
def fs7_matcher(opts):
    nocase = opts.own.get("nocase", opts.inherited.get("nocase", False))
    return f"matcher nocase={nocase}"

def fs7_key_before(opts):
    return (h(sorted(opts.own.items())),)

def fs7_key_after(opts):
    merged = dict(opts.inherited)
    merged.update(opts.own)
    return (h(sorted(merged.items())),)

def _fs7(inherited):
    return (NS(own={}, inherited=inherited),)

case(id="FS-07", project="isaacs/minimatch", commit=GH + "isaacs/minimatch/commit/1c1198638b1d",
     before=(fs7_matcher, fs7_key_before), after=(fs7_matcher, fs7_key_after),
     single=[_fs7({"nocase": True})], pair=[_fs7({}), _fs7({"nocase": True})])


# FS-08 GHSA-q6mv-284r-mp36 python-jsonschema/check-jsonschema c52714b8: cachedownloader.py. The downloaded
# schema was cached in a file named by the URL's last path part only, so two hosts serving the same file name
# shared one cache file. The fix names the file by a sha256 of the whole URL.
def fs8_download(ref):
    return f"schema body downloaded from {ref.url}"

def fs8_key_before(ref):
    return ref.url.rpartition("/")[-1]

def fs8_key_after(ref):
    return hashlib.sha256(ref.url.encode()).hexdigest()

def _fs8(url):
    return (NS(url=url),)

case(id="FS-08", project="python-jsonschema/check-jsonschema", commit=GH + "python-jsonschema/check-jsonschema/commit/c52714b85e67",
     before=(fs8_download, fs8_key_before), after=(fs8_download, fs8_key_after),
     single=[_fs8("https://a.example/schemas/app.json")],
     pair=[_fs8("https://a.example/schemas/app.json"), _fs8("https://b.example/other/app.json")])


# FS-09 GHSA-f23p-vx2j-j53r honojs/hono 0c45036d: jsx/base.ts memo(). The memoised component result was reused
# when the props compared equal, but the result also depends on request-scoped context values that are not
# props. The fix removes the memoisation (a bypass: nothing is cached).
def fs9_component(props, ctx):
    return f"<p>hello {props.name}, you are {ctx.user}</p>"

def fs9_key(props, ctx):
    return (props.name,)

def _fs9(user):
    return (NS(name="Ada"), NS(user=user))

case(id="FS-09", project="honojs/hono", commit=GH + "honojs/hono/commit/0c45036d6b0d",
     before=(fs9_component, fs9_key), after=(fs9_component, fs9_key), bypass=lambda props, ctx: True,
     single=[_fs9("u1")], pair=[_fs9("u1"), _fs9("u2")])


# FS-10 GHSA-428q-q3vv-3fq3 api-platform/core 7af65aad: GraphQl ItemNormalizer. The security decision for a
# property was cached under a key made of the class and property, regardless of the object the security
# expression refers to. The fix sets the cache key to false (no caching) when the key is not safe.
OWNERS = {1: "ann", 2: "bob"}

def fs10_may_read(obj, ctx):
    return ctx.user == OWNERS[obj.id]

def fs10_key(obj, ctx):
    return (ctx.resource_class, ctx.property)

def _fs10(oid):
    return (NS(id=oid), NS(user="ann", resource_class="Book", property="secretNote", expression_uses_object=True))

case(id="FS-10", project="api-platform/core", commit=GH + "api-platform/core/commit/7af65aad1303",
     before=(fs10_may_read, fs10_key), after=(fs10_may_read, fs10_key),
     bypass=lambda obj, ctx: ctx.expression_uses_object,
     single=[_fs10(1)], pair=[_fs10(1), _fs10(2)])


# FS-11 GHSA-prfw-69r3-wqxf modelscope/ms-swift 27426a64: swift/template/base.py _save_pil_image. The temporary
# image file was named by a hash of the pixel bytes alone; two images with the same bytes but a different mode or
# size shared one file. The fix adds mode, width and height to the hashed key.
def fs11_save(img):
    return f"png {img.mode} {img.width}x{img.height} of {h(img.pixels)}"

def fs11_key_before(img):
    return h(img.pixels)

def fs11_key_after(img):
    return h([img.mode, img.width, img.height, img.pixels])

def _fs11(w, hgt):
    return (NS(mode="RGB", width=w, height=hgt, pixels=list(range(12))),)

case(id="FS-11", project="modelscope/ms-swift", commit=GH + "modelscope/ms-swift/commit/27426a643175",
     before=(fs11_save, fs11_key_before), after=(fs11_save, fs11_key_after),
     single=[_fs11(2, 2)], pair=[_fs11(2, 2), _fs11(1, 4)])


# FS-12 GHSA-r9jg-fmfx-2gv6 rails/rails 7a955ca3: rendering.rb, mime_negotiation.rb. The Vary header (the key a
# downstream cache uses) named Accept only when the Accept header was valid, and never X-Requested-With or, for
# xhr requests with a blank Accept, Content-Type, although the chosen format depends on them.
def fs12_render(req):
    if req.accept:
        fmt = req.accept
    elif req.xhr:
        fmt = req.content_type
    else:
        fmt = "text/html"
    return f"body rendered as {fmt}"

def fs12_key_before(req):
    return (req.accept,)

def fs12_key_after(req):
    parts = [req.accept, req.xhr]
    if req.xhr and not req.accept:
        parts.append(req.content_type)
    return tuple(parts)

def _fs12(xhr, ctype):
    return (NS(accept="", xhr=xhr, content_type=ctype),)

case(id="FS-12", project="rails/rails", commit=GH + "rails/rails/commit/7a955ca36779",
     before=(fs12_render, fs12_key_before), after=(fs12_render, fs12_key_after),
     single=[_fs12(True, "application/json")], pair=[_fs12(False, ""), _fs12(True, "application/json")])


# FS-13 GHSA-4mq7-pvjg-xp2r ory/oathkeeper 198a2bc8: authenticator_oauth2_introspection.go. The token cache was
# keyed by the token alone, so a token cached after introspection at one endpoint was accepted for a rule that
# names another introspection URL. The fix keys by token and endpoint.
def fs13_introspect(req):
    return f"token {req.token} active per {req.cfg.introspection_url}"

def fs13_key_before(req):
    return (req.token,)

def fs13_key_after(req):
    return (req.token, req.cfg.introspection_url)

def _fs13(url):
    return (NS(token="tok-1", cfg=NS(introspection_url=url)),)

case(id="FS-13", project="ory/oathkeeper", commit=GH + "ory/oathkeeper/commit/198a2bc82a99",
     before=(fs13_introspect, fs13_key_before), after=(fs13_introspect, fs13_key_after),
     single=[_fs13("https://idp-a/introspect")], pair=[_fs13("https://idp-a/introspect"), _fs13("https://idp-b/introspect")])


# FS-14 GHSA-g5mh-6738-qgh9 semihalev/sdns 4a639ea6: middleware/resolver/resolver.go searchCache. A lookup for a
# query with the CD (checking disabled) bit unset could be answered from the entry stored for CD set, because the
# fallback lookup used the other bit's key. The fix removes that fallback so CD is part of the key.
def fs14_answer(q):
    return f"{q.name} validated={not q.cd}"

def fs14_key_before(q):
    return (q.name, q.qtype)

def fs14_key_after(q):
    return (q.name, q.qtype, q.cd)

def _fs14(cd):
    return (NS(name="example.org.", qtype="A", cd=cd),)

case(id="FS-14", project="semihalev/sdns", commit=GH + "semihalev/sdns/commit/4a639ea60734",
     before=(fs14_answer, fs14_key_before), after=(fs14_answer, fs14_key_after),
     single=[_fs14(True)], pair=[_fs14(True), _fs14(False)])


# FS-15 GHSA-2xwh-426q-42c5 kubeflow/pipelines 620d0cc8: backend/src/cache/server/mutation.go. The execution cache
# was looked up by the hash of the step template only, not by namespace, so one tenant's step could be satisfied
# by another tenant's cached output. The fix adds the namespace from the admission request.
OUTPUTS = {("team-a", "h1"): "a-output", ("team-b", "h1"): "b-output"}

def fs15_lookup(req):
    return OUTPUTS[(req.namespace, req.template_hash)]

def fs15_key_before(req):
    return (req.template_hash,)

def fs15_key_after(req):
    return (req.namespace, req.template_hash)

def _fs15(ns):
    return (NS(namespace=ns, template_hash="h1"),)

case(id="FS-15", project="kubeflow/pipelines", commit=GH + "kubeflow/pipelines/commit/620d0cc89ae0",
     before=(fs15_lookup, fs15_key_before), after=(fs15_lookup, fs15_key_after),
     single=[_fs15("team-a")], pair=[_fs15("team-a"), _fs15("team-b")])
