"""Acceptance tests for the semantic-cache mode: python3 tests/test_semantic_mode.py
Written before keyed_values/semantic.py; expectations come from evaluation/semantic-mode/PLAN.md
and PLAN_ADDENDUM1.md (test-set table). One test per row, plus mode and pass-through tests.

Needs: pip install langchain-core==0.2.43 upstash-semantic-cache==1.0.0 gptcache==0.1.44
The two GPTCache semantic rows also need the default Onnx embedding (onnxruntime, transformers==4.57.6,
network access to huggingface.co). They run only when KV_SEMANTIC_ONNX=1 (set on GitHub Actions);
otherwise they are listed as SKIP, never as passed."""
import json
import os
import sys
from unittest.mock import patch

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(__file__))

import keyed_values as kv  # noqa: E402
from keyed_values import semantic  # noqa: E402
from langchain_core.caches import InMemoryCache  # noqa: E402
from langchain_core.outputs import Generation  # noqa: E402

from semantic.fake_upstash_index import FakeIndex  # noqa: E402

R = []
SKIPPED = []
PROMPT = "What is the refund window?"
LLM_A = "[('_type', 'openai-chat'), ('model_name', 'gpt-4o'), ('temperature', 0.0)]"
ANSWER = [Generation(text="30 days")]


def t(name, cond):
    R.append((name, bool(cond)))


def strict_finding(cache, prompt=PROMPT, llm_string=LLM_A, value=ANSWER):
    """Store under strict mode; return the SemanticScopeError raised, or None."""
    kv.configure(mode="strict")
    kv.clear_violations()
    try:
        cache.update(prompt, llm_string, value)
    except semantic.SemanticScopeError as err:
        return err
    return None


def upstash_pypi():
    import upstash_semantic_cache.semantic_cache as mod
    with patch.object(mod, "Index", FakeIndex):
        return mod.SemanticCache("url", "token")


def upstash_fixed():
    import semantic.upstash_pr3_semantic_cache as mod
    with patch.object(mod, "Index", FakeIndex):
        return mod.SemanticCache("url", "token")


class DropsLlmString:
    """Planted bug (Addendum 1, item 3): InMemoryCache behind a wrapper that ignores llm_string."""

    def __init__(self):
        self.inner = InMemoryCache()

    def lookup(self, prompt, llm_string):
        return self.inner.lookup(prompt, "")

    def update(self, prompt, llm_string, return_val):
        self.inner.update(prompt, "", return_val)


# --- Rows 1-2: Upstash, bug and fix (stand-in index) ---------------------------------------------
err = strict_finding(semantic.checked(upstash_pypi()))
t("row 1: Upstash 1.0.0 (issue #2) is reported", err is not None)
t("row 1: the report names llm_string", err is not None and err.field == "llm_string")
t("row 1: the report includes the prompt", err is not None and PROMPT in str(err))

err = strict_finding(semantic.checked(upstash_fixed()))
t("row 2: Upstash fix PR #3 (e339914) is silent", err is None)

# --- Rows 3-5: GPTCache --------------------------------------------------------------------------
from gptcache import Cache as GPTCache  # noqa: E402
from gptcache.adapter.api import get as gpt_get, put as gpt_put  # noqa: E402
from gptcache.processor.pre import last_content  # noqa: E402


def last_content_with_model(data, **_):
    """Verbatim from GPTCache PR #719, commit 88363cc (as in evaluation/semantic-scope/measure.py)."""
    messages = data.get("messages") or []
    system_contents = [m.get("content") for m in messages if isinstance(m, dict) and m.get("role") == "system"]
    return json.dumps({"model": data.get("model"), "system": system_contents,
                       "content": messages[-1]["content"] if messages else None},
                      ensure_ascii=False, sort_keys=True, default=str)


REQUEST = {"model": "gpt-4o", "messages": [{"role": "user", "content": PROMPT}]}


def gptcache_probe(cache_obj):
    """Store REQUEST, then probe the model field. Returns the SemanticScopeError or None."""
    gpt_put(json.dumps(REQUEST), "30 days", cache_obj=cache_obj)
    kv.configure(mode="strict")
    kv.clear_violations()
    try:
        semantic.probe(lambda d: gpt_get(json.dumps(d), cache_obj=cache_obj), REQUEST, fields=("model",))
    except semantic.SemanticScopeError as e:
        return e
    return None


def gptcache_semantic(key_func, workdir):
    from gptcache import Config
    from gptcache.embedding import Onnx
    from gptcache.manager import CacheBase, VectorBase, get_data_manager
    from gptcache.similarity_evaluation.distance import SearchDistanceEvaluation
    onnx = Onnx()
    c = GPTCache()
    c.init(pre_embedding_func=lambda d, **kw: key_func(json.loads(d["prompt"]), **kw),
           embedding_func=onnx.to_embeddings,
           data_manager=get_data_manager(CacheBase("sqlite", sql_url=f"sqlite:///{workdir}/c.db"),
                                         VectorBase("faiss", dimension=onnx.dimension, index_path=f"{workdir}/f.index")),
           similarity_evaluation=SearchDistanceEvaluation(), config=Config(similarity_threshold=0.8))
    return c


if os.environ.get("KV_SEMANTIC_ONNX") == "1":
    import tempfile
    for row, name, func in ((3, "last_content", last_content), (4, "last_content_with_model", last_content_with_model)):
        err = gptcache_probe(gptcache_semantic(func, tempfile.mkdtemp()))
        t(f"row {row}: GPTCache {name}, default semantic setup, is reported", err is not None)
        t(f"row {row}: the report names model", err is not None and err.field == "model")
else:
    SKIPPED += ["row 3: GPTCache last_content, semantic (needs KV_SEMANTIC_ONNX=1)",
                "row 4: GPTCache last_content_with_model, semantic (needs KV_SEMANTIC_ONNX=1)"]

from gptcache.manager import get_data_manager  # noqa: E402
from gptcache.similarity_evaluation.exact_match import ExactMatchEvaluation  # noqa: E402

exact = GPTCache()
exact.init(pre_embedding_func=lambda d, **kw: last_content_with_model(json.loads(d["prompt"]), **kw),
           data_manager=get_data_manager(), similarity_evaluation=ExactMatchEvaluation())
t("row 5: GPTCache last_content_with_model, exact-match setup, is silent", gptcache_probe(exact) is None)

# --- Rows 6-7: control and planted bug -----------------------------------------------------------
t("row 6: langchain-core InMemoryCache (control) is silent", strict_finding(semantic.checked(InMemoryCache())) is None)

err = strict_finding(semantic.checked(DropsLlmString()))
t("row 7: planted bug (llm_string dropped) is reported", err is not None)
t("row 7: the report names llm_string", err is not None and err.field == "llm_string")

# --- Modes and pass-through ----------------------------------------------------------------------
t("SemanticScopeError is a Keyed Values Violation", issubclass(semantic.SemanticScopeError, kv.Violation))

kv.configure(mode="warn")
kv.clear_violations()
cache = semantic.checked(DropsLlmString())
cache.update(PROMPT, LLM_A, ANSWER)
found = [v for v in kv.violations() if isinstance(v, semantic.SemanticScopeError)]
t("warn mode: the planted bug is recorded, not raised", len(found) == 1)


class Spy(InMemoryCache):
    lookups = 0

    def lookup(self, prompt, llm_string):
        Spy.lookups += 1
        return super().lookup(prompt, llm_string)


kv.configure(mode="off")
kv.clear_violations()
spy = Spy()
cache = semantic.checked(spy)
cache.update(PROMPT, LLM_A, ANSWER)
t("off mode: no probe lookup is made", Spy.lookups == 0)
t("off mode: nothing is recorded", kv.violations() == [])

kv.configure(mode="strict")
inner = InMemoryCache()
cache = semantic.checked(inner)
cache.update(PROMPT, LLM_A, ANSWER)
t("pass-through: a stored answer is returned for the same prompt and llm_string",
  cache.lookup(PROMPT, LLM_A) == ANSWER)
t("pass-through: the probe leaves no entry under another llm_string",
  all(k[1] == LLM_A for k in inner._cache))
t("pass-through: semantic.unwrap returns the wrapped cache", semantic.unwrap(cache) is inner)

kv.configure(mode="strict")
kv.clear_violations()

# --- Report --------------------------------------------------------------------------------------
for name, ok in R:
    print(("PASS " if ok else "FAIL ") + name)
for name in SKIPPED:
    print("SKIP " + name)
passed = sum(ok for _, ok in R)
print(f"{passed}/{len(R)} passed" + (f", {len(SKIPPED)} skipped" if SKIPPED else ""))
sys.exit(0 if passed == len(R) else 1)
