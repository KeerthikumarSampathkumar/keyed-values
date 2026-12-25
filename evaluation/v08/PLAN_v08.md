# Keyed Values 0.8.0: a Flask-Caching `memoize` adapter, and tested Django views. Plan.

Written 25 December 2026 (IST), before any 0.8.0 test or code exists. Frozen by hash; changes only by dated addendum that says whether it was written before or after a result.
Author: Keerthikumar Sampathkumar, independent researcher, with the assistance of Claude (Anthropic). The author directs and publishes; Claude writes the tests and code and runs them.

## 0. Where this sits (a staged roadmap, not a promise)

The author asked for three things: Flask-Caching support, a fix to the tracker so that Flask views can be checked, and Django `cache_page`. They have different risks, so each is its own release with its own pre-registered plan and bar:

- **Stage A, this plan (0.8.0):** a Flask-Caching `memoize` adapter, plus tests and a recipe showing that ordinary Django views are already checked. The core stays frozen.
- **Stage B (0.9.0, separate plan, not yet written):** make the tracker pass keyword arguments through (the spike hit `items(multi=True)`) and check Flask `@cache.cached` views. This changes the core. Its plan must require that every earlier result (the 45 + 15 bug sets, all suites, the airbyte-cdk acceptance) comes out identical.
- **Stage C (0.10.0, separate plan, not yet written):** Django `cache_page`. It starts with a written feasibility gate and may be stopped.

Nothing about B or C is claimed here.

## 1. Question

**Can a Flask project that uses `cache.memoize` get Keyed Values' checks with one line changed where the cache is created, with the key computed by Flask-Caching itself, and are ordinary Django views checked correctly by the existing adapter?**

## 2. Scope

- **New file:** `keyed_values/adapters/flask_caching_cache.py`. Nothing else in the package changes except the version label: `core.py` may differ from the 0.7.0 file (sha256 `28c3ed97...817a`) only in the docstring line with the version label, and `__init__.py` only in the `__version__` line (0.7.0 file `887d73fe...0b36`).
- **Byte-identical to 0.7.0:** `adapters/cachetools_cache.py` (`57c60510...d79a`), `pytest_plugin.py` (`dea0a5d9...b8b8`), `adapters/lru.py` (`22f7add1...a78e`).
- Tested with Flask-Caching 2.5.1, Flask 3.1.3, Django 6.1.4, cachetools 8.0.5 only. Python 3.9+ as before.

## 3. Design decisions, fixed now

1. **Use.** `from keyed_values.adapters.flask_caching_cache import checked` and `cache = checked(Cache(app))`. The decorator lines (`@cache.memoize(...)`) stay as they are. `checked(cache)` returns a thin object that forwards every attribute to the real cache, except `memoize`.
2. **Off mode.** `memoize` returns the real Flask-Caching decorator result: same cache, attributes (`uncached`, `make_cache_key`, `cache_timeout`, `delete_memoized`) and behaviour.
3. **Checked modes (strict, warn, deferred).** The key is Flask-Caching's own, taken from the public `make_cache_key` attribute of the real decorated function, so `args_to_ignore`, `make_name`, `hash_method` and `source_check` are honoured. Results are served from a Keyed Values store (as in the cachetools adapter), so the project's own cache is not filled. `delete_memoized()` clears both.
4. **`args_to_ignore` is the omission mechanism.** An argument a user lists in `args_to_ignore` is left out of the key by Flask-Caching; if the function uses it, that is a key omission and is reported.
5. **`ignore=`** is added to this adapter's `memoize`, with the same meaning and the same bare-string rule as in the cachetools adapter. It is a promise by the user and is not checked.
6. **Unsupported options.** If `unless`, `forced_update`, `response_filter`, `is_stale` or `cache_none` is passed, the function is NOT checked: the real decorator is used and a `UserWarning` says so, once per function. (Serving it from a Keyed Values store would silently ignore the option.)
7. **App context.** Flask-Caching needs an app context to build keys. The adapter does not create one; if there is none, Flask-Caching's own error is raised. The tests run inside `app.app_context()`.
8. **Methods** (`memoize` on methods) are out of scope and untested.

## 4. Acceptance tests (to be written and hashed before the code)

`tests/test_flask_caching_adapter.py` and `tests/test_django_views.py`. All must pass with nothing skipped; the existing suites must pass unchanged.

Flask-Caching adapter:
1. **Off mode** is the real decorator: the project's cache object is the one filled; `uncached`, `make_cache_key`, `cache_timeout`, `delete_memoized` exist; no Keyed Values record.
2. **Key faithfulness.** In every mode the checked function computes the same key as the real decorator for the same arguments (compared for several argument sets, including keyword arguments and a function with defaults).
3. **Call-count parity.** In deferred mode the underlying function is called as often as with the real decorator on the same call sequence.
4. **Control: an omission through `args_to_ignore`.** `@cache.memoize(60, args_to_ignore=["b"])` on a function that uses `b`: a finding naming `b` in strict, warn and deferred mode.
5. **A key that covers the input** gives no finding (same function without `args_to_ignore`).
6. **`ignore=("b",)`** on the controlled case removes the finding for `b` and for nothing else (a leak through a third argument `c` is still reported).
7. **`delete_memoized()`** clears both the real cache and the Keyed Values store (the function runs again afterwards).
8. **Pass-through.** `cache.set`, `cache.get`, `cache.cached` and `cache.clear` on the object returned by `checked` behave as on the real cache.
9. **Unsupported options** (`unless=...`) give the real, unchecked behaviour and exactly one `UserWarning`.
10. **Import safety.** Importing `keyed_values.adapters` works without Flask-Caching installed; using the new adapter without it raises a clear `ImportError`.

Django views (no new library code; the existing cachetools adapter with a hand-written key):
11. A view that reads `request.user.name` with a key built from the path alone: a finding naming `request.user.name`, in strict and deferred mode.
12. The same for `request.GET`, `request.META` and `request.headers` (the requests differ in that input only).
13. A clean view gives no finding; a key that includes the input read (the user name, or the query string) gives no finding.

Both groups:
14. **Additive change** (as in 0.7.0): the byte-identical files above, and `core.py` and `__init__.py` differ from the stored 0.7.0 copies by at most the version-label line.
15. **Nothing else changed.** `tests/test_adapter_ignore.py` (36), `tests/test_cachetools_adapter.py` (18), `tests/test_deferred.py` (33) and the script-style suites pass.

The tests are first run against the unmodified 0.7.0 package (expected: the Flask-Caching adapter tests fail on import; the Django view tests pass, since they need no new code) and the output is saved before any implementation. A reference run against a scratch copy of the obvious design may be used to check the tests can be satisfied, as in 0.6.0 and 0.7.0, and is reported as such.

## 5. Real-code acceptance: what this plan can and cannot do

**There is no third-party real-project acceptance in this plan.** The reason is found, not assumed: in the saved metadata of the second external test (top 5,000 PyPI packages), the only package other than Flask-Caching itself that mentions it is one (`schedula`); Flask-Caching is used by applications, which are not in a top-PyPI list, and from the author's sandbox there is no GitHub search to find applications by a mechanical rule. A project picked by hand from memory would not be a fair test.

Instead the acceptance is on **real libraries**: a real Flask app, the real Flask-Caching 2.5.1 and (for Django) real Django 6.1.4 request objects, exercised by the tests above. Stage A therefore makes **no claim about how often real projects can use the adapter or what it finds in them.** A later plan may add a third-party acceptance if a source can be pinned mechanically (for example a pinned public list cloned with git).

## 6. Written expectations (my estimates)

- All new tests pass within 2 rounds of fixes to the implementation: about 70%. (It depends on a third-party library's key function behaving as the spike suggests.)
- The existing suites pass unchanged: about 95%.
- The additive check passes without touching `core.py` beyond the label: about 85%.
- The Django view tests (11 to 13) pass with no change to the library: about 85%.
- Key faithfulness (test 2) holds using only the public `make_cache_key`: about 75%.
- I will not find a new bug in any outside project: about 95% (none is examined).
- Something about Flask-Caching that I did not expect forces a change to this design: about 40%.

## 7. Stop rules

- If key faithfulness (test 2) cannot hold using the public `make_cache_key`, I stop work on the adapter, record why in an addendum, and release only what is verified (the Django tests and recipe, as a patch version), or nothing.
- If a new test cannot pass without changing `core.py` beyond the version label, I stop and record why. Core changes belong to Stage B.

## 8. What this can and cannot show

It can show that the adapter reproduces Flask-Caching's keys exactly and reports an omission made through `args_to_ignore`, on small functions with real Flask-Caching, and that Django request objects are tracked as the spike indicated. It cannot show that any real project benefits: there is no third-party code in this plan. The `ignore=` argument remains an unchecked promise. Limits: one researcher plus one AI selected, wrote and scored; versions listed above only; no peer review; no independent re-score.

## 9. Already seen before this plan

The exploratory spike (scripts, outputs and notes saved with this plan): Django views are tracked as hoped; Flask-Caching's `make_cache_key` is stable, does not call the function and does not add cache entries; whether it works outside an app context was not established; the Flask `cached` view route had a setup error of mine, and the `items(multi=True)` failure in the tracker is real (it motivates Stage B). The 0.7.0 package and results. The saved metadata of the second external test.

## 10. Release

0.8.0 package, changelog, README (a short section: how to wrap a Flask-Caching cache, the Django recipe, the unsupported options, and the warning about `ignore=`), `CITATION.cff`, tag `v0.8.0`, a Zenodo version, and a results file stating every missed expectation.
