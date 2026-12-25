# Keyed Values 0.6.0 ("deferred" mode): results

Written 2026-12-25 (IST), after the runs. Plan: `PLAN_v06.md` (sha256 `d73bbefd...`, commit bc0dc6d, 14:25), tests committed at 14:36 and 14:37 (commits 240b644, 6bc837a), before any implementation. The implementation was committed afterwards (commit e2223bd, 14:44).
All numbers below were produced from a fresh clone of the public repository at that commit, not from my working copy, except where stated.

## What was built

A fourth mode, `deferred`. A cached function behaves like an ordinary cache while a test runs (one call on a miss, no call on a hit), so a test that counts calls sees the real count. Each call is queued with a copy of its arguments and a snapshot of the registered `kv.source` values. `kv.flush()` (called by the pytest plugin after the test body) replays the queue through the unchanged strict-mode checker and reports findings.

## Result 1: the new acceptance tests

`tests/test_deferred.py`, 33 tests, all written and committed before the code.

- Run against 0.5.0 before implementation: 23 failed, 10 passed (`TEST_OUTPUT_before_implementation.txt`).
- First run on the implementation: **31 passed, 2 failed** (tests 5a and 5b). The cause was a real design flaw: a `cache_clear()` took effect at call time while the replay happened later, which produced a false consistency finding. I fixed the implementation (clears are queued in order with the calls). No test was changed. The first-run output is reconstructed by removing that fix and is kept as `TEST_OUTPUT_first_run_before_clear_fix.txt`.
- After the fix: **33 passed** (`TEST_OUTPUT_after_implementation.txt`; also re-run from the fresh clone: 51 passed together with the 18 cachetools adapter tests, and all script-style suites pass: `test_core` 31/31, `test_adapters` 5/5, `test_inventory` 5/5, `test_overkeying` 4/4).
- Test 4b: deferred mode gives the same finding as warn mode, case by case, on all five real-bug sets.
- Test 10: `core.py` differs from 0.5.0 by 3 removed lines, all on the pre-agreed allow-list (version label and the two mode-validation lines); the rest is additions. `adapters/lru.py` is byte-identical to the frozen file.

## Result 2: real-code acceptance on airbyte-cdk v7.53.0 (import line changed only)

Pass condition written in the plan: the same results as the unmodified baseline (8 passed; the same 3 failures that call the real host, which the sandbox blocks), including the test that asserts `call_count == 1`, and 0 alarms.

| Run | Passed | Failed |
|---|---|---|
| Unmodified baseline | 8 | 3 (network) |
| Keyed Values 0.6.0, `--keyed-values=strict` | 7 | 4 |
| Keyed Values 0.6.0, `--keyed-values=deferred` | 7 | 4 |

**The pass condition was not met.** What changed, in the one test that matters (`test_session_token_cache_ignores_the_timeout`, run alone):

- Strict mode: fails on `assert requests_mock.call_count == 1` (`7 == 1`). The checks re-run the function, so the count is wrong, and the pytest plugin never shows any Keyed Values finding.
- Deferred mode: the `call_count == 1` assertion passes. The test then fails because Keyed Values reports: *get_new_session_token (cache 'cache'): two calls produced the same key but read different values of timeout.*

So the call-count problem is fixed, which was the goal. The remaining failure is a true report of a gap the project made on purpose (its own test says the timeout is deliberately left out of the key; the second external test classed this as class D). The adapter has no `ignore=` option, so the deliberate omission cannot be declared without changing the decorator line or the adapter. I did not change the pass condition after seeing this.

## Written expectations against outcome

| Expectation (written in advance) | Estimate | Outcome |
|---|---|---|
| All new tests pass within 2 fix rounds | 70% | Yes (1 round) |
| Same catches and false alarms as strict on the real-bug sets | 75% | Yes, against warn mode on all five sets (test 4b); I did not run a separate strict-mode comparison |
| The airbyte acceptance passes | 70% | **No** (7 passed, 4 failed; one real finding) |
| The plugin test needs a plugin change | 40% | Yes (new choice and a flush step) |
| No new bug found in an outside project | 90% | Yes (the finding is the known, deliberate omission) |

## A correction to my own earlier record

The 0.5.0 results said there were "0 alarms" on this test. That was not supported: with 0.5.0 the test body failed first (`7 == 1`), so no finding was ever shown. Deferred mode removed that masking and the finding appeared. See `RESULTS_v05_CORRECTION.md` and `PLAN_v06_ADDENDUM2.md`.

## One observation

`--keyed-values=off` turns the pytest plugin off. It does not turn the library off: the library's default mode is `strict`, so code that already imports the adapter is still checked. For a true baseline, use the unmodified project (as done above) or call `kv.configure(mode="off")`.

## What this shows and does not show

It shows that deferred mode keeps call counts and gives the same findings as warn mode on all five real-bug sets (cases written as Python models), and that on one real project it surfaces a finding that strict mode hid. It does not show that the mode is free of surprises on other code: one real project, one researcher with one AI, no independent re-score, no peer review. Limits of the mode itself: the queue is capped at 1000 calls (extra calls are dropped and counted); arguments that cannot be copied are skipped and counted; only registered `kv.source` values are snapshotted, so other hidden state is seen as it is at replay time.
