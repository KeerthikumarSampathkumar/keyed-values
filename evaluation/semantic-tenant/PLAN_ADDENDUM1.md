# Addendum 1, 30 December 2026: spike findings (written before any acceptance test or result)

The plan left one point to a spike: how to read LiteLLM's semantic cache without storing anything or
calling a model. The spike read the source of litellm 1.100.1 and 1.115.1 (installed packages) and
redisvl 0.35.0. Redis Stack is not available in the author's workspace, so nothing was run against
Redis; the first run happens on GitHub Actions. No acceptance test existed when this was written.

## 1. Store and read through LiteLLM's cache object, not through completions

Both versions expose `litellm.cache.add_cache(result, **request)` and
`litellm.cache.get_cache(**request)` on `litellm.caching.caching.Cache`. Neither calls a model, and
`get_cache` does not store. The tests store a `ModelResponse` with `add_cache` under scope S, then
use `get_cache` as the probe's lookup: a returned result is a hit, `None` a miss. The request is
`model`, `messages` and `metadata`; caching mode is the default (`default_on`).

## 2. Scope fields go in request metadata

Both versions build the semantic-cache scope from request metadata (`metadata` or
`litellm_metadata`, also inside `litellm_params`): `user_api_key`, `user_api_key_team_id` and
`user_api_key_org_id`, plus `user_api_key_end_user_id` when 1.115.1 has
`semantic_cache_scope="end_user"`. LiteLLM's proxy stamps these fields; the tests set them directly
in `metadata`. The probe changes one of them (`user_api_key_end_user_id` or `user_api_key`); the
others stay equal.

## 3. Embedding stand-in

`RedisSemanticCache` gets vectors from `litellm.embedding(...)` (both versions) and learns the vector
size from one embedding call when it is constructed. The tests replace `litellm.embedding` with a
deterministic stand-in returning a fixed-size vector derived from the text (identical text gives an
identical vector), installed before the cache is constructed. Embedding model name, Redis URL and
similarity threshold are LiteLLM's defaults except where a row sets `semantic_cache_scope`.

## 4. RedisVL rows

Rows 5 and 6 use redisvl 0.35.0 `SemanticCache` directly with `filterable_fields=[{"name":
"tenant", "type": "tag"}]` and a custom vectorizer using the same stand-in. The small app stores with
`filters={"tenant": t}`; row 5 checks with `filter_expression=Tag("tenant") == t`, row 6 checks
without a filter (the planted bug).

## 5. Running

Both LiteLLM versions cannot be installed in one environment, so the workflow runs the acceptance
tests twice: once with `litellm==1.100.1` (row 1) and once with `litellm==1.115.1` (rows 2 to 6). Redis
Stack runs as a service container at a pinned tag. If a run fails because of the harness itself (an
import, a connection or a wrong call, before any row produces a result), the fix is recorded in a
further dated addendum before the rerun; no row's expected outcome may change.

The test set, the bar and the predictions are unchanged.
