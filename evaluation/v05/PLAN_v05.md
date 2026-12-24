# Keyed Values 0.5.0 plan: a cachetools-compatible adapter

Written 2026-12-24, after the second external test (results committed, DOI 10.5281/zenodo.25599016) and BEFORE any code for 0.5.0.
Frozen by hash (`PLAN_v05.sha256`, which also covers the acceptance tests) and committed before implementation.
Changes go in dated addenda and say whether they were written before or after which result.

## 1. Why

The second external test found that the tool is hard to use on real projects. In the one project that qualified (airbyte-cdk), swapping the decorator
dropped the project's own cache object (a TTLCache) and its `cache_clear()` method; three of its tests could not run after the swap.
Version 0.4.2 already has this kind of adapter for `functools.lru_cache`. This plan adds the same for `cachetools.cached` and `cachetools.cachedmethod`,
so that converting a project means changing one import line, with the decorator line untouched.

## 2. What is built (scope)

A new module `keyed_values/adapters/cachetools_cache.py` exporting `cached(cache, key=None, lock=None, condition=None, info=False)` and
`cachedmethod(cache, key=None, lock=None, condition=None, info=False)`, with cachetools' argument meanings (`key=None` means cachetools' default key).

- **Off mode:** returns exactly what `cachetools.cached(...)` / `cachetools.cachedmethod(...)` would. Same cache object, same eviction, same attributes.
- **Strict and warn mode:** the Keyed Values checks run, using the same `key`; results are served from the Keyed Values store, as in the `lru_cache` adapter.
  `cache_clear()` clears both stores. The wrapper keeps `cache`, `cache_key`, `cache_lock`, `__wrapped__`, and `cache_info` when `info=True`.
- `cachetools` is imported when a decorator is applied, not when `keyed_values` is imported. Without it, applying the decorator raises an ImportError that names cachetools.
- Tested against cachetools 8.0.5 only. Other versions are not claimed.
- `cachedmethod` is in scope. If it cannot be made to pass its tests without touching frozen files, it is dropped from 0.5.0 and documented as not supported. That would be a reported result, not a failure to hide.

**Not changed:** `core.py`, `__init__.py`, `pytest_plugin.py` and `adapters/lru.py` stay byte-identical to 0.4.2 (test `test_files_unchanged_since_0_4_2`).
Only `adapters/__init__.py` (an export), the new module, tests, the changelog and version labels change. What the tool can detect does not change.

## 3. Acceptance tests (written before the code)

`test_cachetools_adapter.py` (hash in `PLAN_v05.sha256`) has 21 test cases: off-mode equivalence to cachetools (eviction, attributes, info, lock),
`cache_clear` in all three modes, a flagged leak and an accepted correct key in strict mode, warn mode records without raising, a keyword-only lambda key
as used in real projects, `cachedmethod` in off and strict mode, lazy import without cachetools, and the four frozen-file hashes.

Before the code existed: the file fails at collection (`TEST_OUTPUT_before_implementation.txt`). The off-mode tests were checked against plain cachetools
(`TEST_REFERENCE_RUN_plain_cachetools.txt`: they pass), so the tests themselves are not wrong about cachetools' behaviour.

Rules: if a test fails after implementation, I fix the implementation, not the test. A test is changed only by a dated addendum with the reason.

## 4. Acceptance on real code (airbyte-cdk, procedure fixed now)

At tag v7.53.0 of airbyte-python-cdk (commit e47853c6), change only the import so that `cached` comes from `keyed_values.adapters.cachetools_cache`
(the line `@cached(cacheSessionTokenAuthenticator, key=_session_token_cache_key)` is not touched). Run `unit_tests/sources/declarative/auth/test_session_token_auth.py`
with `--keyed-values=strict`. **Pass:** the same results as the unmodified baseline (8 passed, the same 3 failures that call the real host) and 0 alarms.
In 0.4.2 the same run gave 5 passed and 6 failed.

## 5. Written expectations (my estimates)

- All 21 test cases pass after at most 2 rounds of fixes to the implementation: about 80%.
- The airbyte acceptance passes: about 70%.
- `cachedmethod` stays in scope: about 65%.

## 6. What this does and does not claim

It claims that converting a cachetools-based project becomes a one-line change, with the project's own cache kept in production. It does not claim the tool finds
more bugs, works with other cachetools versions, or works on projects that cache in other ways. No new bug-finding result is implied.

## 7. Release (after acceptance)

Version 0.5.0 (package, changelog, CITATION.cff, README), tag `v0.5.0`, a Zenodo version, and a short note in the repository. The 0.4.2 evidence and all earlier results stay as they are.
