# Keyed Values 0.6.0 plan: a "deferred" mode that keeps call counts

Written 2026-12-25, after the third external test (results committed; DOI 10.5281/zenodo.25623757) and BEFORE any code or test for 0.6.0.
Frozen by hash (`PLAN_v06.sha256`) and committed first. The acceptance tests are written, hashed and committed next, before any implementation.
Changes go in dated addenda that say whether they were written before or after which result.
Written by the researcher with AI assistance (Claude, Anthropic).

## 1. Why

In strict and warn mode the library runs the cached function on every call, including cache hits, and again for each counterfactual check. In the one real project
that qualified (airbyte-cdk), this made a project test fail that asserts how many times the underlying call happens (`call_count == 1`; strict mode made 7 calls).
The first two external tests and the 0.5.0 acceptance all ended at this wall: the tool changes how often the wrapped function runs, so it cannot be dropped into
a real test suite that counts calls.

## 2. The idea

A third mode, `"deferred"`, that behaves like an ordinary memo cache while a test body runs and does the checking afterwards.

- **During the call:** compute the key with the plain arguments; on a hit return the stored value without calling the function; on a miss call the function exactly once
  and store the value. Then put the call (function, arguments, key function) on a queue.
- **At `flush()`:** replay each queued call through the existing strict-mode checker, against a private "checker" store per cached function, with findings recorded.
  Because the replay uses the same code as strict mode, and the checker store sees the same sequence of keys, the findings should be the same as strict mode would have given.
  `flush()` then raises the first finding (as strict mode would) unless told not to.
- **In pytest:** `--keyed-values=deferred` flushes after the test body and before fixture teardown, so call counts asserted inside the test are unaffected, and a leak fails the test as in strict mode.

## 3. Scope (what is built)

- `configure(mode="deferred")` is accepted. New public functions: `flush(raise_on_violation=True)`, `pending()` (the number of queued calls) and `clear_pending()`.
- `Cache.clear()` also clears the linked checker store, so a project's `cache_clear()` (and the lru and cachetools adapters' versions) keeps strict-mode behaviour: a cleared cache starts fresh.
- Queue bound: at most 1,000 queued calls; further calls are served normally but not queued, and `flush()` reports how many were dropped. If any call was dropped, equivalence with strict mode is not claimed for that run.
- The adapters (`lru`, `cachetools`) work in the new mode with no change to their code, because they delegate to the core decorator; if they need a change it is reported.
- Pytest plugin: new choice `--keyed-values=deferred`, flushing in the `pytest_runtest_call` hook after the test body.
- `verify_compute=False` still switches off every re-run, deferred or not.

**The core change is additive.** Strict and warn mode code is not edited. Allowed edits to `core.py`: new code, the version label (docstring line 1), and the two lines in `configure()` that validate the mode name
(a removed line must be on the allow-list in the test `test_core_change_is_additive`; more than 3 removed lines, or a removed line not on the list, fails it).
A copy of the 0.5.0 `core.py` is kept as a hash-pinned reference for that comparison.

## 4. What is and is not guaranteed

**Guaranteed (tested):** between a call and the next `flush()`, the wrapped function runs once per distinct key and zero times on a hit, exactly as with an ordinary cache keyed the same way.
Strict and warn mode behave as in 0.5.0 (existing suites and the evaluation scripts give the same results).

**Not guaranteed, stated up front:**
- Checks run later, so the function is re-run after the test body, with the same argument objects. State the function reads (environment, files, mocks, time, mutated arguments) may have changed by then.
  A check that cannot run is inconclusive, as in strict mode, and is not a finding.
- Side effects of the function are repeated at flush, as they already are in strict mode. The call count during the test body is preserved; the total calls over a whole test are not.
- Wrapped functions still receive tracked proxies during the checker replay (as in strict mode), not during the real call.
- Outside pytest nothing flushes automatically: the program must call `flush()`.
- It does not find more bugs than strict mode. It only makes the same checks usable where call counts matter.

## 5. Acceptance tests (written, hashed and committed before the code)

`tests/test_deferred.py` (hash in `TESTS_v06.sha256`), covering:
1. **Counts equal an ordinary cache:** for a mix of repeated and distinct keys, the function's call count after the calls equals a plain dict-based memo cache's, before any flush; strict mode's count is larger (the baseline this fixes).
2. **A hit does not call the function; a miss calls it once.** Counted before `flush()`.
3. **Detection equals strict mode on the library's own leak scenarios:** every scenario in `test_core.py` that expects a coverage, consistency or private finding gives the same kind of finding after `flush()`, and every scenario that expects none gives none.
4. **Detection equals strict mode on the four real-bug evaluation sets** (the 0.4.2 sets, run through a copy of the scorer in deferred mode with a flush): the same catches and the same false alarms as strict (15 of 15 caught, 1 false alarm on the fixed versions for the fourth set, and the earlier sets' published numbers).
5. **`cache_clear()` starts fresh** in all three cache types (core `Cache`, lru adapter, cachetools adapter), also for the checker store: no finding is made across a clear.
6. **Queue bound and reporting:** more than 1,000 calls are served correctly, 1,000 are queued, the rest are counted as dropped, and `flush()` says so.
7. **`flush(raise_on_violation=False)`** records without raising; `flush()` raises the first finding; a second flush with nothing queued does nothing.
8. **Off, warn and strict behave as before** (the existing suites pass unmodified; `evaluate_v04.py` gives the same result as in 0.5.0).
9. **Pytest plugin, run in a subprocess:** with `--keyed-values=deferred`, a test that asserts a call count passes for a correct key and fails for a leaky key; the leak failure message names the witness pair.
10. **Core change is additive** (section 3).
11. **Frozen 0.4.2 files:** the version-label-only comparison from 0.5.0 is replaced by `test_core_change_is_additive`; `lru.py` and `pytest_plugin.py` are not required to be unchanged (the plugin gains a choice).

Rules: if a test fails after implementation I fix the implementation, not the test. A test is changed only by a dated addendum with the reason.
Before the code exists the new test file must fail (its output is kept as `TEST_OUTPUT_before_implementation.txt`), and the tests that do not depend on the new mode must pass against 0.5.0.

## 6. Acceptance on real code (procedure fixed now)

Repeat the 0.5.0 check on airbyte-cdk at tag v7.53.0 (commit e47853c6): change only the import so that `cached` comes from `keyed_values.adapters.cachetools_cache`; do not touch the decorator line.
Run `unit_tests/sources/declarative/auth/test_session_token_auth.py` with `--keyed-values=deferred`.
**Pass:** the same results as the unmodified baseline (8 passed; the same 3 failures that call the real host airbyte.metabaseapp.com, which the sandbox blocks), including the test that asserts `call_count == 1`, and 0 alarms.
For comparison, 0.5.0 in strict mode gave 7 passed, 4 failed. This is a check on one project, not a general claim.

## 7. Written expectations (my estimates)

- All new tests pass after at most 2 rounds of fixes to the implementation: about 70%.
- Test 4 (same catches and false alarms as strict on the real-bug sets): about 75%.
- The airbyte acceptance passes: about 70%.
- The plugin subprocess test (test 9) needs a change in how the plugin enables the mode: about 40%.
- I will not find a new bug in any outside project with this release: about 90% (it is a usability change).

## 8. What this does and does not claim

It claims that the checker can be used in a test suite that counts calls, without changing which leaks it finds. It does not claim more bugs found, correct behaviour when the wrapped function's inputs change between the call and the flush,
or support for libraries other than the two adapters. The earlier results (0.4.2 sets, three external tests) are unchanged and are not re-run against 0.6.0 except where test 4 and the airbyte check say so.

## 9. Release (after acceptance)

Version 0.6.0: package, changelog, README (a short "deferred mode" section with the limits above), `CITATION.cff`, tag `v0.6.0`, a Zenodo version, and a short results file. The record states every missed expectation.

## 10. Already seen before this plan

The three external tests, the 0.5.0 acceptance results, and the source of `core.py`, the adapters and the pytest plugin (read to design this). The design in section 2 was chosen after reading `core.py`; no code for it exists.
In particular, I have read that strict mode calls the wrapped function on every call and runs counterfactual re-runs. No deferred-mode code or test has been written or run.
