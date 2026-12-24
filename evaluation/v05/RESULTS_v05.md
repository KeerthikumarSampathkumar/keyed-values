# Keyed Values 0.5.0: results against PLAN_v05.md

Plan and tests committed 2026-12-24 (commit fb3efbd) before any code. Implementation, then tests, then the real-code run. One change to the plan's tests: ADDENDUM1.

## Acceptance tests (section 3)

- Before the code: the file failed at collection (`TEST_OUTPUT_before_implementation.txt`).
- First run of the implementation: 19 of 21 passed. The 2 failures were both `cachedmethod` (the adapter did not forward `__set_name__` to cachetools' descriptor). One fix to the implementation, no change to a test.
- Second run: **21 of 21 passed.** The expectation was "at most 2 fix rounds": met (1 round).
- Existing suites after the change: `tests/test_core.py` 31/31, `test_adapters.py` 5/5, `test_inventory.py` 5/5, `test_overkeying.py` 4/4, `test_adapter_cache_clear.py` and `test_warn_private.py` pass, `ci_tests` pass.
  The fourth-set scorer `evaluate_v04.py` gave the same result as before the change (15/15 in scope caught, 1 false alarm) when run on the unchanged logic, before the version label was changed.
  After the label change, the evaluation scripts refuse to run on a changed `core.py` by design; they are tied to the `v0.4.2` tag.

## Real-code acceptance (section 4): airbyte-cdk v7.53.0, import changed only

Pass condition in the plan: the same results as the unmodified baseline (8 passed, the same 3 network failures) and 0 alarms.

| Run | Passed | Failed |
|---|---|---|
| Unmodified baseline (offline) | 8 | 3 (call the real host) |
| Keyed Values 0.4.2, decorator swapped by hand | 5 | 6 (the 3 network ones, and 3 `cache_clear`) |
| Keyed Values 0.5.0, import changed only | 7 | 4 (the 3 network ones, and 1 more) |

**The pass condition was not met.** The three `cache_clear` tests now run, and two of them pass. The remaining one, `test_session_token_cache_ignores_the_timeout`, asserts that
the mocked HTTP endpoint was called once; under strict mode the function is called 7 times, because the checks re-run the cached function (this is how the tool works, and the README already says
the function must be safe to call again). There are 0 alarms. So the conversion is now one import line and the tool no longer breaks the project's cache API, but a test that counts calls to
the underlying function still fails in strict mode. This is stated in the README and the changelog as a known limit.

## Expectations against outcome

- All tests pass within 2 fix rounds: yes (1 round).
- The airbyte acceptance passes: **no** (7 vs 8 passed).
- `cachedmethod` stays in scope: yes (tests pass; reads of `self` are not checked, documented).

## What this shows

- Converting a cachetools-based project is now a one-line import change that keeps the project's cache in production.
- It does not make strict mode transparent: tests that count underlying calls fail, which would need a call-count-preserving mode (a possible future change, not claimed).
- It does not change what the tool can detect. No new bug-finding result.
