# Addendum 1, 29 December 2026: findings of the interface spike (written before any test or library code)

The plan asked for a spike to confirm the interfaces before the code. It was run on 29 December
with langchain-core 0.2.43, gptcache 0.1.44, upstash-semantic-cache 1.0.0 (PyPI) and redisvl 0.35.0.
No acceptance test and no library code existed when this was written. Four changes follow.

## 1. LangChain caches: `llm_string` is probed as one field

LangChain builds `llm_string` in two different formats (a JSON serialisation plus parameters for
serialisable chat models, and `str(sorted(params))` otherwise), and caches receive it as an opaque
string. The probe therefore changes `llm_string` as a whole, keeping the identical prompt, and a
report names the field `llm_string` (the model and generation settings together). Naming the single
setting inside it (model, temperature) is dropped for this release. In the test-set table, "report:
model field" for LangChain-interface rows reads "report: `llm_string`".

## 2. Upstash runs against an in-memory stand-in for Upstash Vector

The Upstash client needs a hosted Upstash Vector index and an account. The tests replace
`upstash_vector.Index` with a small in-memory stand-in that supports the calls the client makes
(`upsert`, `query` with `top_k`, `include_metadata`, `namespace` and the `field = 'value'` filter
that fix PR #3 uses, `delete`, `reset`). Identical text scores 1.0. Both the bug (lookup ignores
`llm_string`) and the fix (filter by a hash of `llm_string`) live in the client code, which runs
unchanged. Versions: the bug from upstash-semantic-cache 1.0.0 on PyPI; the fix from PR #3 at commit
e339914 (the head that includes the live test).

## 3. The correctly scoped control is LangChain's in-memory cache; tenant probes are dropped

RedisVL has filterable fields (confirmed in 0.35.0), but running it needs a Redis server and a
vectorizer. The control row uses the plan's named alternative instead: langchain-core's
`InMemoryCache`, which keys on the prompt and `llm_string` (a quick check returned no hit for a
changed `llm_string`). The planted bug is the same cache behind a wrapper that drops `llm_string`.

Because the test set then has no cache that takes a tenant or other declared scope, the `scope=`
declaration and tenant probes are dropped from this release, as the plan's exit clause allows.
The release will say that only model settings are probed.

## 4. GPTCache setups

Exact-match row: GPTCache 0.1.44 with its default map data manager and `ExactMatchEvaluation`,
which runs in the author's workspace. Semantic rows: the default `Onnx()` embedding with SQLite +
FAISS and `SearchDistanceEvaluation` at the default threshold 0.8, as in `evaluation/semantic-scope`;
they need the embedding model download and so run on GitHub Actions with `transformers==4.57.6`
(the pin from semantic-scope Addendum 1). For GPTCache the probe changes `model` in the request data
and keeps the messages identical.

## Test set after this addendum

| Case | Version | Expected |
| --- | --- | --- |
| Upstash, issue #2 | PyPI 1.0.0, stand-in index | report: `llm_string` |
| Upstash, fix PR #3 | commit e339914, stand-in index | silent |
| GPTCache `last_content` | 0.1.44, default semantic setup (Actions) | report: `model` |
| GPTCache `last_content_with_model` (PR #719) | 0.1.44, default semantic setup (Actions) | report: `model` |
| GPTCache `last_content_with_model` | 0.1.44, exact-match setup | silent |
| langchain-core `InMemoryCache` (control) | 0.2.43 | silent |
| Planted bug: `InMemoryCache` behind a wrapper that drops `llm_string` | 0.2.43 | report: `llm_string` |

The bar and predictions are unchanged.
