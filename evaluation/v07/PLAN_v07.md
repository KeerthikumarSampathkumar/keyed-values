# Keyed Values 0.7.0: an `ignore=` option for the cachetools adapter. Plan.

Written 25 December 2026 (IST), before any test or code for 0.7.0 exists. Frozen by hash; changes only by dated addendum that says whether it was written before or after a result.
Author: Keerthikumar Sampathkumar, independent researcher, with the assistance of Claude (Anthropic). I (the author) direct the work and publish it; Claude writes the tests and code and runs them.

## 1. Question

In 0.6.0 the one real-code acceptance (airbyte-cdk v7.53.0) missed its bar. Deferred mode fixed the call-count problem, but the tool then reported a true finding: the cache key of `get_new_session_token` leaves out `timeout`, which the project's own test (`test_session_token_cache_ignores_the_timeout`) shows is deliberate. The report text tells the user to "list it in ignore= if it cannot change the result", but the cachetools adapter has no `ignore=` argument, so a project using the adapter cannot do that without leaving the adapter.

**Does adding `ignore=` to the adapter let a project declare a deliberate omission, so that the report disappears for exactly the declared input and for nothing else, and does the airbyte-cdk acceptance then meet the bar it missed?**

## 2. Scope

- **Changed:** `keyed_values/adapters/cachetools_cache.py` only: `cached(cache, key=None, lock=None, condition=None, info=False, ignore=())` and the same new argument on `cachedmethod`.
- **Not changed:** the checking logic. `core.py` may differ from the 0.6.0 file (sha256 `8e3be9a5...e491`) only in the one docstring line that carries the version label. `__init__.py` may differ only in the `__version__` line. `pytest_plugin.py` and `adapters/lru.py` stay byte-identical (sha256 `dea0a5d9...b8b8` and `22f7add1...a78e`).
- `ignore` has the meaning it already has in `keyed_values.cached(..., ignore=...)`: a read path is ignored if it equals an entry, or starts with the entry followed by `.` or `[`. It is not passed to cachetools (which has no such argument).

## 3. Design decisions, fixed now

1. `ignore` is a tuple or list of strings. A **bare string** is treated as one entry (the core would iterate its characters, which is a trap; the adapter converts it).
2. In `off` mode `ignore` does nothing (the real cachetools decorator runs; no Keyed Values record is made).
3. In strict, warn and deferred mode it is passed to the checked path.
4. For `cachedmethod`, the user's entries are added to the entry the adapter already ignores (the `self` parameter). Reads of `self` stay unchecked, as documented in 0.5.0.
5. A name that matches nothing is **not** an error (the adapter cannot know the function's reads). The safe direction: a typo ignores nothing, so any leak is still reported.
6. Everything else (attributes, `cache_clear()`, `cache_info`, `lock`, `condition`, the default behaviour with no `ignore`) is unchanged.

## 4. Acceptance tests (to be written and hashed before the code)

File `tests/test_adapter_ignore.py`. All must pass; the existing suites must pass unchanged.

1. `off` mode accepts `ignore` and uses the real cachetools (same cache object, same eviction); no Keyed Values record is made.
2. For strict, warn and deferred mode: a function reads parameters `a` and `b`; the key covers only `a`.
   Control without `ignore`: a finding about `b`. With `ignore=("b",)`: no finding. (Three modes, both cases.)
3. **Declared means declared.** With `ignore=("b",)`, a leak through a third parameter `c` (not in the key, not ignored) is still reported.
4. **Prefix rule.** `ignore=("time",)` does not hide a read of `timeout` (a name prefix is not a path prefix); `ignore=("opts",)` does hide a read of `opts.timeout` and of `opts["timeout"]`.
5. A bare string `ignore="b"` behaves like `ignore=("b",)`, and does not hide other parameters whose names start with the same letter.
6. `cachedmethod`: `ignore=("b",)` hides a read of `b`; a read of a different non-key argument is still reported; reads of `self` remain unchecked.
7. With `ignore` passed, `cache_clear()`, `cache_info` (when `info=True`), `cache`, `cache_key` and `cache_lock` still work as in 0.5.0.
8. Deferred mode with `ignore`: no finding, and the call count of the underlying function stays that of an ordinary cache (one call per distinct key).
9. **Additive change.** `pytest_plugin.py` and `adapters/lru.py` are byte-identical to 0.6.0; `core.py` and `__init__.py` differ only in the allowed version-label lines (checked against a stored copy of the 0.6.0 files).
10. **No change without `ignore`.** The existing suites pass: `tests/test_cachetools_adapter.py` (18), `tests/test_deferred.py` (33), and the script-style suites `test_core`, `test_adapters`, `test_inventory`, `test_overkeying`, `test_adapter_cache_clear`, `test_warn_private`.

Tests are checked first against the unmodified 0.6.0 adapter (expected: the new ones fail) and the output is saved before any implementation.

## 5. Real-code acceptance: airbyte-cdk v7.53.0 (tag, commit e47853c6)

Change in `airbyte_cdk/sources/declarative/auth/token.py` (a diff is saved): the import line (as in 0.6.0), and **one added argument on the decorator line**: `ignore=("timeout",)`. This is a two-line change, not an import-only change, and it is my declaration on the project's behalf, based on the project's own test. It is not an endorsement by the maintainers, and no maintainer has been contacted.

Run with `--keyed-values=deferred` on `unit_tests/sources/declarative/auth/test_session_token_auth.py`, from a fresh clone of the repository, after the implementation is committed.

**Pass:** 8 passed and the same 3 failures that call the real host airbyte.metabaseapp.com (the sandbox blocks it), including `test_session_token_cache_ignores_the_timeout`, and **0 Keyed Values findings**.
**Control, same session:** with the `ignore` argument removed again, the finding about `timeout` must reappear. This shows that the zero comes from the declaration and not from something hiding the finding.
**Reported, not a pass condition:** the result in strict mode (expected to fail the call-count assertion, the documented limit of strict mode).

## 6. Written expectations (my estimates)

- All new tests pass within 2 rounds of fixes to the implementation: about 80%.
- The existing suites pass unchanged: about 95%.
- Test 9 (the additive check) passes without touching `core.py` beyond the version label: about 85%.
- The airbyte acceptance meets its pass condition: about 60%. (My estimate for the same kind of check in 0.6.0 was 70% and it missed, so treat this number with caution. The unknown is a second hidden finding in the other tests, which the earlier masking could have concealed.)
- I will not find a new bug in any outside project with this release: about 90%.

## 7. Usability bar and stop rules

The bar is section 5. If it is not met, the result says so and 0.7.0 is still released only with that statement in the changelog and the README. If a new test cannot pass without changing `core.py` beyond the version label, I stop, record why in an addendum, and do not release.

## 8. What this can and cannot show

It can show that the adapter lets a project declare a deliberate omission without leaving the adapter, on a Python test suite of small, made-up functions and on one real project. It cannot show that a declared omission is really harmless: `ignore` is a promise by the person who writes it, and a wrong promise hides a real leak. The tool does not check the promise. Limits: one researcher plus one AI selected, converted and scored; one real project; cachetools 8.0.5 only; no peer review; no independent re-score.

## 9. Already seen before this plan

The 0.6.0 results (including the airbyte-cdk finding on `timeout`), the adapter source (144 lines, sha256 `19f37a3b...571d`), and the core's `ignore` semantics.

## 10. Release

0.7.0 package, changelog, README (a short note on `ignore=`, with the warning in section 8), `CITATION.cff`, tag `v0.7.0`, a Zenodo version, and a results file stating every missed expectation.
