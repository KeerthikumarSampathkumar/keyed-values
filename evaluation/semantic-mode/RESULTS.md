# Keyed Values semantic-cache mode: results

Date: 29 December 2026. Plan: [PLAN.md](PLAN.md), frozen by hash ([PLAN.sha256](PLAN.sha256)), and
[PLAN_ADDENDUM1.md](PLAN_ADDENDUM1.md) (interface spike), both committed before any test or library
code. Acceptance tests: `tests/test_semantic_mode.py` and `tests/semantic/`, hashed in
[TESTS.sha256](TESTS.sha256) and committed before `keyed_values/semantic.py`. Full run:
[test_output_actions.txt](test_output_actions.txt).
Re-run: `python tests/test_semantic_mode.py` (rows 3 and 4 skipped), or Actions →
`semantic-mode-tests` → Run workflow (all rows).

## Outcome

The bar is met. Every row behaved as the plan and addendum expected: all 19 checks passed on a
GitHub-hosted runner, with no skips. Each bug was reported and named the field the cache ignored;
each correctly scoped case stayed silent.

| Row | Case | Expected | Observed |
| --- | --- | --- | --- |
| 1 | Upstash 1.0.0 (issue #2), stand-in index | report: `llm_string` | reported, `llm_string`, prompt in the message |
| 2 | Upstash fix PR #3 (e339914), stand-in index | silent | silent |
| 3 | GPTCache `last_content`, default semantic setup | report: `model` | reported, `model` |
| 4 | GPTCache `last_content_with_model` (PR #719), default semantic setup | report: `model` | reported, `model` |
| 5 | GPTCache `last_content_with_model`, exact-match setup | silent | silent |
| 6 | langchain-core `InMemoryCache` (control) | silent | silent |
| 7 | Planted bug: `InMemoryCache` behind a wrapper that drops `llm_string` | report: `llm_string` | reported, `llm_string` |

Mode and pass-through checks also passed: a finding is a `Violation`; strict raises, warn records;
off makes no probe lookup and records nothing; stored answers pass through unchanged; the probe
leaves no entry behind; `semantic.unwrap` returns the wrapped cache.

Row 4 agrees with the separate measurement in `evaluation/semantic-scope`: putting the model in the
embedded text does not keep models apart in GPTCache's default semantic setup.

## Order of events (from the commit history)

| Time (IST, 29 Dec) | Commit | What |
| --- | --- | --- |
| 15:42 | 36ace18, aca2a58 | Plan and hash committed (first into a mistyped folder `valuation/`) |
| 15:45–15:46 | 33de9fe, ad30193 | Both files moved to `evaluation/semantic-mode/`, contents unchanged (git: R100) |
| 15:51 | b23e8ba | Addendum 1 (spike findings) |
| 16:29–16:31 | f087b9e, 841c9f1, c6be4a8, 2cce7dc | Acceptance tests, fixtures and their hashes |
| 16:38 | 9a0260f | `keyed_values/semantic.py` |
| 16:39–16:40 | 9b083a4, dc5990b | Workflows |
| 16:43 | 9c6f2ae | Test output from GitHub Actions (11:13 UTC) |

Commit 841c9f1 carries a message GitHub filled in automatically ("Add SemanticCache class for Upstash
Vector Database"). The file it adds is Upstash's own code from PR #3, copied unchanged for the tests;
its header names the source, commit and licence.

One mistake was caught before the first run: the first draft of the wrapper made its probe lookup
even in off mode. It was fixed while writing the module, before any test was run, so no result was
affected.

## What this does and does not show

- **Shows:** a probe that repeats the identical question with one context field changed separates
  the known cross-model bugs from their fixes and from a correctly scoped cache, on every case in a
  test set fixed in advance, with no false alarm.
- **Small test set:** seven cases, five of them from public reports and one planted. No real
  application was tried, and nothing is claimed about how often the probe finds bugs in practice.
- **Stand-in for Upstash's service:** the Upstash rows ran against an in-memory stand-in for the
  hosted vector index, written for these tests. The bug and the fix are in Upstash's client code,
  which ran unchanged; the stand-in's similarity scoring is not Upstash's.
- **Only model settings are probed.** LangChain caches receive the model and settings as one string,
  so findings name `llm_string`, not the single setting. Tenant and user scope are not probed in this
  release (Addendum 1, item 3).
- **One author:** one person with an AI assistant (Claude) wrote the plan, tests, code and this report.
