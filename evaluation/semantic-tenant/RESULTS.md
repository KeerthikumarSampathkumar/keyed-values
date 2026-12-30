# Keyed Values semantic mode, tenant and user scope: results

Date: 30 December 2026. Plan: [PLAN.md](PLAN.md), frozen by hash ([PLAN.sha256](PLAN.sha256)).
Addenda: [PLAN_ADDENDUM1.md](PLAN_ADDENDUM1.md) (spike: how to read LiteLLM's cache, embedding
stand-in) and [PLAN_ADDENDUM2.md](PLAN_ADDENDUM2.md) (harness fix after a setup error). Acceptance
test: `tests/test_semantic_tenant.py`, hashed in [TESTS.sha256](TESTS.sha256). Outputs:
[test_output_1.100.1.txt](test_output_1.100.1.txt) and [test_output_1.115.1.txt](test_output_1.115.1.txt).
Re-run: Actions → `semantic-tenant-tests` → Run workflow (Redis Stack service; about two minutes per
job).

## Outcome

The bar is met. All six rows behaved as the plan expected: 15 of 15 checks passed on GitHub-hosted
runners. The existing `semantic.probe`, given the application's own lookup and the name of a scope
field, reported each cross-user or cross-tenant leak in the test set, named the field, and stayed
silent where the scope was enforced. No library change was needed.

| Row | Case | Field probed | Expected | Observed |
| --- | --- | --- | --- | --- |
| 1 | LiteLLM 1.100.1 Redis semantic cache, two end users behind one virtual key (CVE-2026-89032) | `user_api_key_end_user_id` | report | reported |
| 2 | LiteLLM 1.115.1, default `semantic_cache_scope="key"` (the fix is opt-in) | `user_api_key_end_user_id` | report | reported |
| 3 | LiteLLM 1.115.1 with `semantic_cache_scope="end_user"` | `user_api_key_end_user_id` | silent | silent |
| 4 | LiteLLM 1.115.1 default, two different virtual keys | `user_api_key` | silent | silent |
| 5 | App on RedisVL 0.35.0 storing and checking with a `tenant` filter | `tenant` | silent | silent |
| 6 | Planted bug: the same app checking without the filter | `tenant` | report | reported |

Each row also checked that the stored answer is found under its own scope before probing; all six
passed, so no "silent" result comes from a cache that missed everything.

Row 2 describes LiteLLM's documented default since the fix, which isolates semantic-cache entries
per virtual key, team and organisation but not per end user unless `semantic_cache_scope="end_user"`
is set. It is not a new finding.

## Order of events (from the commit history)

| Time (IST, 30 Dec) | Commit | What |
| --- | --- | --- |
| 15:32 | c2df8c6, 7fd2dd1 | Plan and hash |
| 15:37 | b4cf3bc | Addendum 1 (spike findings) |
| 15:38–15:39 | 87e8b53, af3dd52 | Acceptance test and hash |
| 15:40 | aaa0079 | Workflow |
| 15:42–15:43 | 4f9a284, 11f93ac | First run: both jobs stopped in setup (LiteLLM needed a Redis password or `redis_url`); no row ran |
| 15:45–15:46 | 6f1056b, ef5acfc, 6dcac5b | Addendum 2, fixed test (one line: `redis_url`), new hash |
| 15:48–15:49 | 4d2f14f, 3540826 | Second run: outputs saved |

## What this does and does not show

- **Shows:** with the application's lookup and a named scope field, the identical-question probe
  separates a real cross-user semantic-cache leak (a published CVE) from its fix and from correctly
  scoped configurations, and catches a forgotten tenant filter, on every case in a test set fixed in
  advance, with no false alarm.
- **Small test set:** one real case (LiteLLM), one library (RedisVL) and one planted bug. No real
  application was tried.
- **Stand-ins:** embeddings were a deterministic stand-in (identical text gives an identical vector),
  so similarity quality played no part; Redis ran only on GitHub Actions.
- **The test author names the field.** The probe checks the scope fields it is told about and cannot
  find a scope field nobody names. For LiteLLM those fields live in request metadata
  (`user_api_key`, `user_api_key_end_user_id`).
- **One harness fix after a setup error** (Addendum 2), before any row produced a result; no
  expected outcome changed.
- **One author:** one person with an AI assistant (Claude) wrote the plan, test and this report.
