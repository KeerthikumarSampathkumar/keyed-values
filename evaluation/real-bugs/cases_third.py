"""The 10 third-set cache-key bugs (see THIRD_SET_METHOD.md and third_set.json), converted after
Keyed Values 0.3 was frozen and before any scoring. Same structure as cases.py: before/after as
(compute, key), `bypass` for fixes that stop caching in a situation, and two scenarios (single,
pair) fixed before scoring. Code from Python, Ruby and TypeScript is re-expressed in Python."""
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


# TS-01 Superset 43949cb6: superset/dashboards/api.py. The dashboard detail ETag was the dashboard's
# version only; the body lists the charts the caller may access. A validator cache (browser or
# proxy) answering 304 then reuses a body built for a caller with different chart access.
ACCESS = {1: ("sales", "costs"), 2: ("sales",)}
VERSION = {7: "v42"}

def ts1_detail(req):
    charts = [c for c in ("sales", "costs") if c in ACCESS[req.user.id]]
    return {"dashboard": req.dashboard_id, "charts": charts}

def ts1_key_before(req):
    return (req.dashboard_id, VERSION[req.dashboard_id])

def ts1_key_after(req):
    charts = [c for c in ("sales", "costs") if c in ACCESS[req.user.id]]
    return (req.dashboard_id, VERSION[req.dashboard_id], h(charts))

def _ts1(uid):
    return (NS(dashboard_id=7, user=NS(id=uid)),)

case(id="TS-01", project="apache/superset", commit=GH + "apache/superset/commit/43949cb696f4",
     before=(ts1_detail, ts1_key_before), after=(ts1_detail, ts1_key_after),
     single=[_ts1(1)], pair=[_ts1(1), _ts1(2)])


# TS-02 Superset cd862fcb: superset/connectors/sqla/models.py. A virtual dataset whose SQL names a
# table through a request value (filter_values) has that table access-checked only when the query
# is built; its cached result was keyed without the viewer.
TABLES = {1: ("sales", "payroll"), 2: ("sales",)}

def ts2_query(req):
    table = req.filters["table"]
    if table not in TABLES[req.user.id]:
        return "access denied"
    return f"rows of {table}"

def ts2_key_before(req):
    return (req.dataset_id, f"SELECT * FROM {req.filters['table']}")

def ts2_key_after(req):
    sql = f"SELECT * FROM {req.filters['table']}"
    return (req.dataset_id, sql, f"rls-predicate-parse-failed-for-user-{req.user.id}")

def _ts2(uid, table="payroll"):
    return (NS(dataset_id=3, filters={"table": table}, user=NS(id=uid)),)

case(id="TS-02", project="apache/superset", commit=GH + "apache/superset/commit/cd862fcbfe7e",
     before=(ts2_query, ts2_key_before), after=(ts2_query, ts2_key_after),
     single=[_ts2(1)], pair=[_ts2(1), _ts2(2)])


# TS-03 Superset 9c9545d2: superset/datasource/api.py. Column-values cache keyed by the datasource's
# RLS rules; an engine that filters rows per user (impersonation) returns different values per
# user, so users with the same RLS rules shared one entry.
VALUES = {1: ("north", "south"), 2: ("north",)}
RLS = {1: "region-group-a", 2: "region-group-a"}

def ts3_values(req):
    vals = VALUES[req.user.id]                      # the engine runs the query as this user
    return [v for v in vals if req.search in v]

def ts3_key_before(req):
    return (req.uid, req.column, RLS[req.user.rls_id], req.search)

def ts3_key_after(req):
    return (req.uid, req.column, RLS[req.user.rls_id], req.search, req.user.username)

def _ts3(uid):
    return (NS(uid="ds-3", column="region", search="", user=NS(id=uid, rls_id=uid, username=f"u{uid}")),)

case(id="TS-03", project="apache/superset", commit=GH + "apache/superset/commit/9c9545d2922f",
     before=(ts3_values, ts3_key_before), after=(ts3_values, ts3_key_after),
     single=[_ts3(1)], pair=[_ts3(1), _ts3(2)],
     notes="After-version keys on the username, which identifies the user one to one, as in the "
           "fix's impersonation key.")


# TS-04 Mastodon 94b897fd: app/lib/status_cache_hydrator.rb + custom_filter.rb. The key was
# "filters:v3:#{account}" with the Account object, whose string form is the object's address, not
# the account id. Two accounts loaded into the same address shared one entry.
FILTERS = {10: ("spoilers",), 11: ("politics",)}

def ts4_filters(req):
    return FILTERS[req.account.id]

def ts4_key_before(req):
    return f"filters:v3:#<Account:0x{req.account.address:x}>"

def ts4_key_after(req):
    return f"filters:v3:{req.account.id}"

def _ts4(aid, address=0x7f00):
    return (NS(account=NS(id=aid, address=address)),)

case(id="TS-04", project="mastodon/mastodon", commit=GH + "mastodon/mastodon/commit/94b897fdee42",
     before=(ts4_filters, ts4_key_before), after=(ts4_filters, ts4_key_after),
     single=[_ts4(10)], pair=[_ts4(10), _ts4(11)],
     notes="The object address is modelled as an attribute that is reused across accounts.")


# TS-05 Mastodon 7c9e17c2: app/controllers/concerns/cache_concern.rb. Vary was split on whitespace,
# so "Cookie," (with its comma) did not match and a cookie-dependent response was not marked
# private; a shared cache keyed by path and language then stored it.
VARY = "Cookie, Accept-Language"

def ts5_page(req):
    who = req.headers.get("Cookie")
    return f"home for {who}" if who else "public home"

def ts5_key(req):
    return (req.path, req.headers.get("Accept-Language"))

def _vary_before():
    return [x.strip().lower() for x in VARY.split()]

def _vary_after():
    return [x.strip().lower() for x in VARY.split(",") if x.strip()]

def ts5_bypass(req):            # after the fix: private, no-store when it varies on a sent cookie
    return "cookie" in _vary_after() and bool(req.headers.get("Cookie"))

def _ts5(cookie):
    return (NS(path="/home", headers={"Accept-Language": "en", **({"Cookie": cookie} if cookie else {})}),)

case(id="TS-05", project="mastodon/mastodon", commit=GH + "mastodon/mastodon/commit/7c9e17c20a6e",
     before=(ts5_page, ts5_key), after=(ts5_page, ts5_key), bypass=ts5_bypass,
     single=[_ts5("session=ana")], pair=[_ts5("session=ana"), _ts5("session=bo")],
     notes="The before-version caches whenever the whitespace split misses 'cookie'; with this "
           "Vary value it always misses.")


# TS-06 Mastodon ffcf2c69: app/controllers/concerns/web_app_controller_concern.rb. The redirect for
# signed-out users ran before vary_by, so it carried no Vary: Cookie, and a shared cache keyed by
# path served it to signed-in users (and the reverse).
def ts6_page(req):
    signed_in = bool(req.headers.get("Cookie"))
    return "web app" if signed_in else "302 to /@alice/1"

def ts6_key_before(req):
    return (req.path,)

def ts6_key_after(req):
    return (req.path, req.headers.get("Accept"), req.headers.get("Accept-Language"), req.headers.get("Cookie"))

def _ts6(cookie):
    return (NS(path="/@alice/1", headers={"Accept": "text/html", "Accept-Language": "en",
                                         **({"Cookie": cookie} if cookie else {})}),)

case(id="TS-06", project="mastodon/mastodon", commit=GH + "mastodon/mastodon/commit/ffcf2c691e51",
     before=(ts6_page, ts6_key_before), after=(ts6_page, ts6_key_after),
     single=[_ts6(None)], pair=[_ts6(None), _ts6("session=ana")])


# TS-07 Outline 9493f89f: server/routes/api/urls/urls.ts + RedisPrefixHelper.ts. Unfurl results
# depend on the user's linked accounts; the key was team + URL.
LINKED = {"u1": ("github",), "u2": ()}

def ts7_unfurl(req):
    if "github" in LINKED[req.actor.id]:
        return f"private preview of {req.url}"
    return f"public preview of {req.url}"

def ts7_key_before(req):
    return f"unfurl:{req.actor.teamId}:{req.url}"

def ts7_key_after(req):
    return f"unfurl:{req.actor.teamId}:{req.actor.id}:{req.url}"

def _ts7(uid):
    return (NS(url="https://github.com/acme/repo/issues/1", actor=NS(id=uid, teamId="t1")),)

case(id="TS-07", project="outline/outline", commit=GH + "outline/outline/commit/9493f89f1eaf",
     before=(ts7_unfurl, ts7_key_before), after=(ts7_unfurl, ts7_key_after),
     single=[_ts7("u1")], pair=[_ts7("u1"), _ts7("u2")])


# TS-08 Ghost ecf73a80: lib/pipeline.js. JSON.stringify(data, Object.keys(data).sort()): the array
# replacer is a whitelist applied at every depth, so nested keys not also at the top level were
# dropped and requests differing only inside a nested object shared one key.
def _js_stringify_whitelist(data, allowed):
    def walk(v):
        if isinstance(v, dict):
            return {k: walk(v[k]) for k in v if k in allowed}
        return v
    return json.dumps(walk(data), separators=(",", ":"))

def _js_stringify_sorted(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"))

def _ts8_data(req):
    return {"options": {"filter": req.query.get("filter"), "limit": req.query.get("limit")}}

def ts8_browse(req):
    return f"posts where {req.query.get('filter')} limit {req.query.get('limit')}"

def ts8_key_before(req):
    data = _ts8_data(req)
    return _js_stringify_whitelist(data, sorted(data))

def ts8_key_after(req):
    return _js_stringify_sorted(_ts8_data(req))

def _ts8(flt):
    return (NS(query={"filter": flt, "limit": "15"}),)

case(id="TS-08", project="TryGhost/Ghost", commit=GH + "TryGhost/Ghost/commit/ecf73a80815e",
     before=(ts8_browse, ts8_key_before), after=(ts8_browse, ts8_key_after),
     single=[_ts8("tag:news")], pair=[_ts8("tag:news"), _ts8("tag:sport")])


# TS-09 n8n c0175626: packages/core/src/execution-engine/ssh-clients-manager.ts. The client cache key
# used the normalized fingerprint, so 'SHA256:' and an empty value both became '' and shared a
# client, while only a non-empty raw value turns the host-key check on.
def _norm(fp):
    if fp is None:
        return None
    s = fp.strip()
    if s.lower().startswith("sha256:"):
        s = s[7:]
    return s.rstrip("=")

def ts9_client(cfg):
    check = bool(cfg.fingerprint and cfg.fingerprint.strip())
    return f"ssh client to {cfg.host} ({'host key pinned' if check else 'host key not checked'})"

def ts9_key_before(cfg):
    return h({"host": cfg.host, "user": cfg.user, "expectedFingerprint": _norm(cfg.fingerprint)})

def ts9_key_after(cfg):
    pinned = (cfg.fingerprint.strip() if cfg.fingerprint else "") or None
    return h({"host": cfg.host, "user": cfg.user, "pinnedFingerprint": pinned})

def _ts9(fp):
    return (NS(host="db.internal", user="deploy", fingerprint=fp),)

case(id="TS-09", project="n8n-io/n8n", commit=GH + "n8n-io/n8n/commit/c01756265419",
     before=(ts9_client, ts9_key_before), after=(ts9_client, ts9_key_after),
     single=[_ts9("SHA256:")], pair=[_ts9(""), _ts9("SHA256:")])


# TS-10 n8n 32a18e77: packages/cli/src/modules/otel/otel-span-exporter.ts. The merged-resource cache
# was keyed by the mapped attributes only, but the merged value also depends on the span's base
# resource; the fix scopes the cache to one export batch, whose spans share one resource.
RESOURCES = {"b1": "service=n8n-main", "b2": "service=n8n-worker"}

def ts10_merge(span):
    mapped = sorted({"workflow": span.attributes["workflow"]}.items())
    return f"{RESOURCES[span.batch]} + {mapped}"

def ts10_key_before(span):
    return json.dumps(sorted({"workflow": span.attributes["workflow"]}.items()))

def ts10_key_after(span):
    return (span.batch, json.dumps(sorted({"workflow": span.attributes["workflow"]}.items())))

def _ts10(batch):
    return (NS(batch=batch, attributes={"workflow": "wf-1"}),)

case(id="TS-10", project="n8n-io/n8n", commit=GH + "n8n-io/n8n/commit/32a18e77035a",
     before=(ts10_merge, ts10_key_before), after=(ts10_merge, ts10_key_after),
     single=[_ts10("b1")], pair=[_ts10("b1"), _ts10("b2")],
     notes="The base resource is modelled as determined by the export batch, as in the fix.")
