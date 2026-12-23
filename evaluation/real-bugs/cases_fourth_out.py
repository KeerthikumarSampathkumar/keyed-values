"""The fourth set, out-of-scope part: 5 key-ambiguity and collision bugs drawn by the procedure in
FOURTH_SET_METHOD.md, converted before any scoring. Reported separately; there is no pass bar for this part.
Same structure as cases_fourth.py."""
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


# FO-01 GHSA-hwr4-mq23-wcv5 dunglas/mercure 4964a69b: topicselector.go. The match cache key was
# "m_" + selector + "_" + topic, so ("a_b","c") and ("a","b_c") collided. The fix uses a struct key.
def fo1_match(q):
    return f"selector {q.selector!r} vs topic {q.topic!r}"

def fo1_key_before(q):
    return "m_" + q.selector + "_" + q.topic

def fo1_key_after(q):
    return (q.selector, q.topic)

def _fo1(s, t):
    return (NS(selector=s, topic=t),)

case(id="FO-01", project="dunglas/mercure", commit=GH + "dunglas/mercure/commit/4964a69be904",
     before=(fo1_match, fo1_key_before), after=(fo1_match, fo1_key_after),
     single=[_fo1("a_b", "c")], pair=[_fo1("a_b", "c"), _fo1("a", "b_c")])


# FO-02 GHSA-6765-c87h-8mrf traefik/traefik b5ace8eb: auth/basic_auth.go. The singleflight key was password +
# secret with no boundary, so distinct (password, secret) pairs with the same concatenation shared one result.
# The fix prefixes the password length.
def fo2_check(a):
    return f"verified password={a.password!r} against secret={a.secret!r}"

def fo2_key_before(a):
    return a.password + a.secret

def fo2_key_after(a):
    return str(len(a.password)) + ":" + a.password + a.secret

def _fo2(p, s):
    return (NS(password=p, secret=s),)

case(id="FO-02", project="traefik/traefik", commit=GH + "traefik/traefik/commit/b5ace8eb5d6779",
     before=(fo2_check, fo2_key_before), after=(fo2_check, fo2_key_after),
     single=[_fo2("ab", "c")], pair=[_fo2("ab", "c"), _fo2("a", "bc")])


# FO-03 GHSA-cx3c-rmcx-ff35 open-telemetry/opentelemetry-collector 24210a76: queuebatch/metadata_partitioner.go.
# The partition key joined metadata values with a zero byte, so the values ["a","b"] and the single value "a\x00b"
# gave the same key. The fix encodes counts and lengths.
KEYS = ["tenant"]

def fo3_partition(md):
    return f"batch for tenant values {md.tenant!r}"

def fo3_key_before(md):
    return "\x00".join(["tenant"] + list(md.tenant)) if md.tenant else ""

def fo3_key_after(md):
    out = [len(md.tenant)]
    for v in md.tenant:
        out += [len(v), v]
    return tuple(out)

def _fo3(vals):
    return (NS(tenant=vals),)

case(id="FO-03", project="open-telemetry/opentelemetry-collector", commit=GH + "open-telemetry/opentelemetry-collector/commit/24210a766960",
     before=(fo3_partition, fo3_key_before), after=(fo3_partition, fo3_key_after),
     single=[_fo3(["a", "b"])], pair=[_fo3(["a", "b"]), _fo3(["a\x00b"])])


# FO-04 GHSA-jhpw-976m-542j angular/angular 6867f77e: common/http transfer_cache.ts. Parameters were serialised as
# key=values with values comma-joined, so a=[1,2] and a=["1,2"] gave the same key. The fix serialises with
# URLSearchParams.
def fo4_response(req):
    return f"response for {req.params!r}"

def fo4_key_before(req):
    return (req.url, "&".join(f"{k}={','.join(v)}" for k, v in sorted(req.params.items())))

def fo4_key_after(req):
    return (req.url, tuple((k, x) for k, v in sorted(req.params.items()) for x in v))

def _fo4(params):
    return (NS(url="/api", params=params),)

case(id="FO-04", project="angular/angular", commit=GH + "angular/angular/commit/6867f77ec779",
     before=(fo4_response, fo4_key_before), after=(fo4_response, fo4_key_after),
     single=[_fo4({"a": ["1", "2"]})], pair=[_fo4({"a": ["1", "2"]}), _fo4({"a": ["1,2"]})])


# FO-05 GHSA-h6c8-cww8-35hf openfga/openfga 049b50cc: pkg/storage/cache.go. The check-request key wrote context
# strings unescaped and without key counts, so different contexts could give the same key. The fix writes the
# number of keys and replaces control characters.
def fo5_check(req):
    return f"check result for context {sorted(req.context.items())!r}"

def fo5_key_before(req):
    return (req.object, req.relation, ",".join(f"{k}:{v}" for k, v in sorted(req.context.items())))

def fo5_key_after(req):
    return (req.object, req.relation, len(req.context), json.dumps(sorted(req.context.items())))

def _fo5(ctx):
    return (NS(object="doc:1", relation="viewer", context=ctx),)

case(id="FO-05", project="openfga/openfga", commit=GH + "openfga/openfga/commit/049b50ccd2cc",
     before=(fo5_check, fo5_key_before), after=(fo5_check, fo5_key_after),
     single=[_fo5({"a": "x,b:y"})], pair=[_fo5({"a": "x,b:y"}), _fo5({"a": "x", "b": "y"})])
