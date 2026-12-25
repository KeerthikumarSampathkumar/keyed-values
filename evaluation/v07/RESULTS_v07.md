# Keyed Values 0.7.0 (`ignore=` in the cachetools adapter): results

Written 25 December 2026 (IST), after the runs. Plan `PLAN_v07.md` (sha256 `8daf637a...ae52`, committed 15:45), tests committed 15:53 and 15:54, implementation committed 16:03 (commit 9b98d3e). All numbers below come from a fresh clone of the public repository at that commit, except that the airbyte-cdk repository is my local clone at the tag v7.53.0 (commit e47853c6). No addendum was needed after the results: nothing in the plan changed.

## What was built

`cached(...)` and `cachedmethod(...)` in `keyed_values/adapters/cachetools_cache.py` accept `ignore=`: entries declaring that a read of that input (or anything below it) cannot change the result. The meaning is the one `ignore` already had in the core; a bare string counts as one entry; it does nothing in off mode and is not passed to cachetools. The checking logic is unchanged: `core.py` and `__init__.py` differ from 0.6.0 only in the version label, and `pytest_plugin.py` and `adapters/lru.py` are byte-identical.

## Result 1: the new acceptance tests

`tests/test_adapter_ignore.py`, 36 cases, written and committed before any code.
- Against the unmodified 0.6.0 adapter: 29 failed (all `TypeError: ... unexpected keyword argument 'ignore'`), 7 passed (the 3 controls and the unchanged-file checks). `TEST_OUTPUT_before_implementation.txt`.
- Against the implementation: **36 passed**, first run, no fix round (`TEST_OUTPUT_after_implementation.txt`).
- Whole suite from the fresh clone: 87 passed (new 36, cachetools adapter 18, deferred 33); script-style suites `test_core` 31/31, `test_adapters` 5/5, `test_inventory` 5/5, `test_overkeying` 4/4, `test_adapter_cache_clear` and `test_warn_private` exit 0.

## Result 2: real-code acceptance, airbyte-cdk v7.53.0

Change: the import line, and one added argument on the decorator line: `ignore=("timeout",)` (`ext_airbyte_v07_conversion.diff`). This is my declaration, made from the project's own test `test_session_token_cache_ignores_the_timeout`. It is not a statement by the maintainers, and no maintainer has been contacted.

| Run | Passed | Failed |
|---|---|---|
| Unmodified baseline | 8 | 3 (network) |
| **0.7.0, with `ignore=("timeout",)`, deferred mode** | **8** | **3 (the same three network tests)** |
| Control: same conversion without `ignore`, deferred mode | 7 | 4 (the finding on `timeout` returns) |
| 0.7.0 with `ignore`, strict mode (reported only) | 7 | 4 (call-count assertion, the documented limit of strict mode) |

**The pass condition was met:** 8 passed, the failing set identical to the baseline (3 network tests), `test_session_token_cache_ignores_the_timeout` passes, and 0 Keyed Values findings. The control shows that the zero comes from the declaration: without it the same finding is reported.

## Written expectations against outcome

| Expectation (written in advance) | Estimate | Outcome |
|---|---|---|
| All new tests pass within 2 fix rounds | 80% | Yes (0 rounds) |
| Existing suites pass unchanged | 95% | Yes |
| Additive check passes without touching `core.py` beyond the label | 85% | Yes |
| The airbyte acceptance meets its pass condition | 60% | **Yes** |
| No new bug found in an outside project | 90% | Yes |

## What this shows and does not show

It shows that a project using the adapter can declare a deliberate omission without leaving the adapter, that the declaration hides exactly that input (tests 3 to 5), and that on one real test file the result then equals the unmodified baseline. It does not show that the declaration is right: `ignore` is a promise by whoever writes it, the tool does not check it, and a wrong promise hides a real leak. Limits: one real project and one test file (11 tests); the declaration is mine, from the project's own test; cachetools 8.0.5 only; one researcher with one AI; no independent re-score; no peer review. Strict mode still re-runs the function, so call-count tests fail there; use deferred mode for those.
