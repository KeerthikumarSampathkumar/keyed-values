# Keyed Values 0.8.0 (Flask-Caching `memoize` adapter; tested Django views): results

Written 25 December 2026 (IST), after the runs. Plan `PLAN_v08.md` (sha256 `1702d6a5...397a`, committed 17:15), tests committed 17:20 and 17:21, implementation committed 17:23 and 17:24. All numbers come from a fresh clone of the public repository at that state, run with Flask-Caching 2.5.1, Flask 3.1.3, Django 6.1.4 and cachetools 8.0.5 installed. No addendum was needed after the results: nothing in the plan changed.

## What was built

`keyed_values/adapters/flask_caching_cache.py`: `cache = checked(Cache(app))`. The `@cache.memoize(...)` lines stay as they are. Off mode is the real Flask-Caching decorator. In checked modes the key is Flask-Caching's own (its public `make_cache_key`), results are served from a Keyed Values store, an argument left out of the key with `args_to_ignore` is reported if the function uses it, `ignore=` declares a deliberate omission (an unchecked promise), and `delete_memoized` clears both stores. If `unless`, `forced_update`, `is_stale`, `response_filter` or `cache_none` is passed, the function is not checked: the real decorator is used and a `UserWarning` says so. The rest of the package is unchanged: `core.py` and `__init__.py` differ from 0.7.0 only in the version label; `pytest_plugin.py`, `adapters/lru.py` and `adapters/cachetools_cache.py` are byte-identical.

## Result 1: the acceptance tests

- Written and committed before any code: `tests/test_flask_caching_adapter.py` (29 cases) and `tests/test_django_views.py` (14 cases).
- Against the unmodified 0.7.0 package: the Flask-Caching file fails at import (the adapter did not exist); the **Django file passes 14 of 14 with no library change**.
- A reference run of the obvious design first showed 4 failures, all **my test bug** (call counts read after `flush()`, which re-runs the function); I fixed two tests before hashing and recorded it (`PLAN_v08_ADDENDUM1.md`, first run kept).
- Against the implementation: **43 passed on the first run, no fix round** (`TEST_OUTPUT_after_implementation.txt`).
- Whole pytest-style suite from the fresh clone: **130 passed, 0 skipped** (`TEST_OUTPUT_full_suite_fresh_clone.txt`); script-style suites `test_core` 31/31, `test_adapters` 5/5, `test_inventory` 5/5, `test_overkeying` 4/4, `test_adapter_cache_clear` and `test_warn_private` exit 0.

## Written expectations against outcome

| Expectation (written in advance) | Estimate | Outcome |
|---|---|---|
| All new tests pass within 2 fix rounds | 70% | Yes (0 rounds) |
| Existing suites pass unchanged | 95% | Yes |
| Additive check passes without touching `core.py` beyond the label | 85% | Yes |
| Django view tests pass with no library change | 85% | Yes (14/14 before any implementation) |
| Key faithfulness holds using only the public `make_cache_key` | 75% | Yes |
| No new bug found in an outside project | 95% | Yes (none examined) |
| Something unexpected about Flask-Caching forces a design change | 40% | **No** |

## What this shows and does not show

It shows that on small functions with the real Flask-Caching, the adapter reproduces Flask-Caching's own keys, reports an omission made through `args_to_ignore`, honours `ignore=`, keeps call counts in deferred mode and clears both stores; and that Django view requests (user, query string, headers) are checked by the existing adapter. It does **not** show that any real project benefits: **there is no third-party code in this release**, as the plan states. Among the top 5,000 PyPI packages essentially none uses Flask-Caching (it is used by applications), and from my sandbox there is no GitHub search to find applications by a mechanical rule; a project picked by hand would not be a fair test. `ignore=` remains an unchecked promise. Not done, by design: Flask `@cache.cached` views (needs a tracker change, planned as 0.9.0), Django `cache_page` (0.10.0), `memoize` on methods. Limits: one researcher with one AI; versions above only; no peer review; no independent re-score.
