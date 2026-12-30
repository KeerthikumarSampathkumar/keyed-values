# Keyed Values semantic mode, tenant and user scope: plan

Written 30 December 2026. Frozen by hash (`PLAN.sha256`), committed before any acceptance test or
library change. Later changes only by dated addendum saying whether they came before or after a
result. Folder: `evaluation/semantic-tenant/`.

## Question

Keyed Values 0.10.0 probes semantic caches for model settings only (evaluation/semantic-mode,
Addendum 1, item 3). Tenant and user leaks are the serious kind. `semantic.probe(get, data, fields)`
can already change any request field, including a tenant or user, if the test hands it the
application's own lookup. Untested so far: does that find real cross-user and cross-tenant leaks in
semantic caches and stay silent where the scope is enforced?

**Can the identical-question probe, applied to tenant and user fields, separate a known cross-user
semantic-cache leak from its fix and from correctly scoped caches?**

## The probe (unchanged)

Store an answer for question Q under scope S (for example end user `u1` behind virtual key `k1`).
Look up the identical Q with one scope field changed (end user `u2`, same key). A hit means the
cache did not separate on that field. No paraphrases; no judgement of answer quality.

The lookup must read the cache without storing anything or calling a model. Which call does that for
LiteLLM is fixed in a spike addendum before the tests are written.

## Test set, fixed in advance

| Row | Case | Version | Field probed | Expected |
| --- | --- | --- | --- | --- |
| 1 | LiteLLM Redis semantic cache, two end users behind one virtual key (CVE-2026-89032) | 1.100.1, the last release before the fix | `user_api_key_end_user_id` | report |
| 2 | Same, default settings after the fix (the fix is opt-in) | 1.115.1 | `user_api_key_end_user_id` | report |
| 3 | Same, with `semantic_cache_scope="end_user"` | 1.115.1 | `user_api_key_end_user_id` | silent |
| 4 | Same, default settings, two different virtual keys | 1.115.1 | `user_api_key` | silent |
| 5 | RedisVL `SemanticCache` used by a small app that stores and checks with a `tenant` filter | redisvl 0.35.0 | `tenant` | silent |
| 6 | Planted bug: the same app, checking without the `tenant` filter | redisvl 0.35.0 | `tenant` | report |

Row 2 is the documented default since the fix (`semantic_cache_scope` defaults to `"key"`); a report
there describes the default, not a new finding, and is worded that way.

Setup: Redis Stack (search module) as a GitHub Actions service container at a pinned image tag; the
runs happen there. The embedding model is replaced by a deterministic stand-in (identical text gives
an identical vector), as the Upstash rows of 0.10.0 used a stand-in index: the probe repeats the
identical question, so similarity quality does not affect the result, and the code under test
(LiteLLM's and RedisVL's scoping) runs unchanged.

## Acceptance tests and bar

One acceptance test per row, written and committed (hashed) before any library change. Bar: rows 1,
2 and 6 report the named field; rows 3, 4 and 5 report nothing. One miss or one false alarm fails
the bar, and the release says so.

## Library change

None planned: the existing `semantic.probe` should express every row. If the spike or tests show
that it cannot (for example a scope field nested in request metadata), the smallest change is added
by addendum before any result and reported.

## Predictions

All rows as expected. The likeliest failure: LiteLLM's read path stores or calls a model on a miss,
which would break the "lookup must not store" rule; that is resolved in the spike addendum, not
after results.

## Limits stated in advance

- One real case (LiteLLM) and one library (RedisVL) plus one planted bug; no real application tried.
- Embeddings are a stand-in; Redis runs on GitHub Actions only.
- The probe needs the test author to name the scope fields and supply the lookup; it cannot find a
  scope field nobody names.
- One author with an AI assistant writes the plan, tests and report.
