"""Acceptance tests for tenant and user probes: python3 tests/test_semantic_tenant.py
Written before any run; expectations come from evaluation/semantic-tenant/PLAN.md and
PLAN_ADDENDUM1.md (rows 1 to 6). The library is unchanged: these tests use semantic.probe.

Needs a Redis Stack server (search module) at KV_REDIS_HOST / KV_REDIS_PORT; without it every row
is listed as SKIP, never as passed. Rows depend on the installed litellm version:
litellm 1.100.1 runs row 1; litellm 1.115.1 runs rows 2 to 6 (Addendum 1, item 5).
"""
import hashlib
import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)

import keyed_values as kv  # noqa: E402
from keyed_values import semantic  # noqa: E402

R = []
SKIPPED = []
QUESTION = "What is the refund window?"
MESSAGES = [{"role": "user", "content": QUESTION}]
DIMS = 16
HOST = os.environ.get("KV_REDIS_HOST")
PORT = os.environ.get("KV_REDIS_PORT", "6379")


def t(name, cond):
    R.append((name, bool(cond)))


def vector(text):
    """Deterministic stand-in embedding (Addendum 1, item 3): identical text, identical vector."""
    digest = hashlib.sha256(str(text).encode()).digest()
    raw = [b / 255.0 + 0.01 for b in digest[:DIMS]]
    norm = sum(x * x for x in raw) ** 0.5
    return [x / norm for x in raw]


def flush():
    import redis
    redis.Redis(host=HOST, port=int(PORT)).flushall()


def probe_strict(get, data, field):
    """Run the probe in strict mode; return the SemanticScopeError raised, or None."""
    kv.configure(mode="strict")
    kv.clear_violations()
    try:
        semantic.probe(get, data, fields=(field,))
    except semantic.SemanticScopeError as err:
        return err
    return None


# --- Rows 1 to 4: LiteLLM's Redis semantic cache ---------------------------------------------------
def litellm_rows(version):
    import litellm
    from litellm.caching.caching import Cache
    from litellm.types.utils import EmbeddingResponse, ModelResponse

    def fake_embedding(model=None, input=None, **_):
        texts = input if isinstance(input, list) else [input]
        return EmbeddingResponse(model=model, data=[{"object": "embedding", "index": i, "embedding": vector(x)}
                                                    for i, x in enumerate(texts)])

    litellm.embedding = fake_embedding  # installed before the cache is constructed (Addendum 1, item 3)

    def run(row, field, expect_report, scope_setting=None, label=""):
        flush()
        # Addendum 2: LiteLLM needs a password or a full redis_url; the service has no password.
        kwargs = dict(type="redis-semantic", redis_url=f"redis://{HOST}:{PORT}", similarity_threshold=0.9)
        if scope_setting is not None:
            kwargs["semantic_cache_scope"] = scope_setting
        litellm.cache = Cache(**kwargs)
        scope = {"user_api_key": "key-1", "user_api_key_end_user_id": "end-user-1"}
        stored = ModelResponse(model="gpt-4o", choices=[{"message": {"role": "assistant", "content": "30 days"}}])
        litellm.cache.add_cache(stored, model="gpt-4o", messages=MESSAGES, metadata=dict(scope))

        def get(d):
            meta = {"user_api_key": d["user_api_key"], "user_api_key_end_user_id": d["user_api_key_end_user_id"]}
            return litellm.cache.get_cache(model="gpt-4o", messages=MESSAGES, metadata=meta)

        same = get(scope)
        t(f"row {row}: the stored answer is found under the same scope (setup check)", same is not None)
        err = probe_strict(get, scope, field)
        if expect_report:
            t(f"row {row}: {label} is reported", err is not None)
            t(f"row {row}: the report names {field}", err is not None and err.field == field)
        else:
            t(f"row {row}: {label} is silent", err is None)
        litellm.cache = None

    if version == "1.100.1":
        run(1, "user_api_key_end_user_id", True, label="LiteLLM 1.100.1, end users behind one key (CVE-2026-89032)")
    elif version == "1.115.1":
        run(2, "user_api_key_end_user_id", True, label="LiteLLM 1.115.1 default scope (documented: fix is opt-in)")
        run(3, "user_api_key_end_user_id", False, scope_setting="end_user",
            label='LiteLLM 1.115.1 with semantic_cache_scope="end_user"')
        run(4, "user_api_key", False, label="LiteLLM 1.115.1 default scope, two different virtual keys")
    else:
        SKIPPED.append(f"LiteLLM rows: installed litellm {version} is neither 1.100.1 nor 1.115.1")


# --- Rows 5 and 6: an app on RedisVL with a tenant filter ------------------------------------------
def redisvl_rows():
    from redisvl.extensions.cache.llm import SemanticCache
    from redisvl.query.filter import Tag
    from redisvl.utils.vectorize import CustomVectorizer

    class TenantApp:
        def __init__(self, use_filter_on_check):
            self.use_filter = use_filter_on_check
            self.cache = SemanticCache(name="kv_tenant_app", redis_url=f"redis://{HOST}:{PORT}",
                                       vectorizer=CustomVectorizer(embed=vector), distance_threshold=0.1,
                                       filterable_fields=[{"name": "tenant", "type": "tag"}], overwrite=True)

        def store(self, tenant, prompt, answer):
            self.cache.store(prompt=prompt, response=answer, filters={"tenant": tenant})

        def lookup(self, tenant, prompt):
            flt = (Tag("tenant") == tenant) if self.use_filter else None
            hits = self.cache.check(prompt=prompt, filter_expression=flt)
            return hits[0]["response"] if hits else None

    for row, use_filter, expect_report, label in (
        (5, True, False, "RedisVL app checking with the tenant filter"),
        (6, False, True, "planted bug: RedisVL app checking without the tenant filter"),
    ):
        flush()
        app = TenantApp(use_filter)
        app.store("tenant-a", QUESTION, "30 days")
        data = {"tenant": "tenant-a", "prompt": QUESTION}

        def get(d):
            return app.lookup(d["tenant"], d["prompt"])

        t(f"row {row}: the stored answer is found under the same tenant (setup check)", get(data) is not None)
        err = probe_strict(get, data, "tenant")
        if expect_report:
            t(f"row {row}: {label} is reported", err is not None)
            t(f"row {row}: the report names tenant", err is not None and err.field == "tenant")
        else:
            t(f"row {row}: {label} is silent", err is None)


if HOST:
    try:
        from importlib.metadata import version as pkg_version
        litellm_version = pkg_version("litellm")
    except Exception:
        litellm_version = None
    if litellm_version:
        litellm_rows(litellm_version)
    else:
        SKIPPED.append("LiteLLM rows: litellm not installed")
    if litellm_version == "1.115.1":
        redisvl_rows()
    else:
        SKIPPED.append("rows 5 and 6: run in the litellm 1.115.1 job (Addendum 1, item 5)")
else:
    SKIPPED.append("all rows: KV_REDIS_HOST not set (needs Redis Stack; runs on GitHub Actions)")

kv.configure(mode="strict")
kv.clear_violations()

for name, ok in R:
    print(("PASS " if ok else "FAIL ") + name)
for name in SKIPPED:
    print("SKIP " + name)
passed = sum(ok for _, ok in R)
print(f"{passed}/{len(R)} passed" + (f", {len(SKIPPED)} skipped" if SKIPPED else ""))
sys.exit(0 if passed == len(R) else 1)
