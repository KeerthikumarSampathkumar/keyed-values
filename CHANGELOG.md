# Changelog

## Unreleased

No code changes.

### Added
- `evaluation/gateway-caches/`: a pre-registered reading study of whether open-source AI gateways and LLM cache libraries leave something out of their cache key (Zenodo 10.5281/zenodo.25827673; all versions 10.5281/zenodo.25827672). 382 projects read, 113 with a model-request cache, 28 with an omitted input and no mitigation found, 18 of them reproduced locally on made-up data; 7 of 8 written expectations met. Ten projects are anonymised in the archive until 2027-03-31 because private notices were sent on 2026-12-31. The batch records in this folder predate that decision and still name them.

## 0.10.1 - 2026-12-30

No code changes. One evaluation of the semantic-cache mode and two studies archived since 0.10.0 (see CITATION.cff).

### Added
- `evaluation/semantic-tenant/`: a pre-registered evaluation of `keyed_values.semantic.probe` on tenant and user scope. Given the application's lookup and a named scope field, the probe repeats the identical question with that field changed. Six rows fixed in advance, all as expected; 15 of 15 checks passed on GitHub Actions with a Redis Stack service (workflow `.github/workflows/semantic-tenant.yml`, test `tests/test_semantic_tenant.py`). Reported: LiteLLM 1.100.1's Redis semantic cache serving one end user's answer to another behind the same virtual key (CVE-2026-89032), LiteLLM 1.115.1's documented default (the fix, `semantic_cache_scope="end_user"`, is opt-in) and a planted RedisVL app that forgets its tenant filter. Silent: LiteLLM 1.115.1 with `semantic_cache_scope="end_user"`, two different virtual keys, and a RedisVL app that filters by tenant. Two addenda: the spike (how to read LiteLLM's cache without storing or calling a model; a stand-in for embeddings) and a one-line harness fix (`redis_url`) after the first run stopped in setup before any row ran.
- README: a "Reported upstream" section listing issues fixed by their projects.
- `evaluation/django-cache-page/`: a pre-registered study of what Django's `cache_page` leaves out of its cache key (Zenodo 10.5281/zenodo.25755622). On a made-up app (Django 4.2.30, 5.2.20, 6.1.4), custom headers, cookies, `request.session` and `request.user` with session auth were shared between callers unless the view declared them; `Authorization` was shared on 4.2 only. Of 19 `cache_page` views in 6 of 26 cloned projects, none read an undeclared caller-specific input, so the plan's rule gives documentation only, not a Django adapter. Seven of eleven written expectations met; four missed and reported (one was a wrong plan statement about sessions, corrected in a dated addendum).
- `evaluation/open-cases/`: a pre-registered check of which of the 98 npm and PyPI advisories in the 171-advisory set are still open on the latest release (Zenodo 10.5281/zenodo.25783563). 99 of 102 advisory-package pairs are fixed; 3 are inside a vulnerable range: two are range errors in the advisory database and one (django-cms 5.1.3) has a fix commit not yet released, reproduced locally on a made-up project. Every case was already public, so no new vulnerability was found. Five of nine written expectations met; the other 73 advisories (other ecosystems) are not covered.
- The advisory extension (`evaluation/advisory-extension/`, listed under 0.9.1) now has its DOI in CITATION.cff: 10.5281/zenodo.25720912.

### Known limits
- One researcher plus one AI selected, read and judged; no independent re-score; no peer review. The sample is 26 repositories from one list and a made-up app; no project's real views were run. The open-cases check covers npm and PyPI only.
- The semantic-tenant evaluation has one real case (LiteLLM), one library (RedisVL) and one planted bug; embeddings were a deterministic stand-in; Redis ran only on GitHub Actions; the probe checks only scope fields the test author names.

### Unchanged
- The library and adapters: `core.py`, `traces.py`, `semantic.py`, `adapters/` and `pytest_plugin.py` are byte-identical to 0.10.0; `__init__.py` differs only in the version label. The only new test file is `tests/test_semantic_tenant.py`.

## 0.10.0 - 2026-12-29

### Added
- `keyed_values.semantic`: a semantic-cache mode. After an answer is stored, the identical question is looked up again with one context field changed; a hit means the cache ignored that field. Because the question text is identical, the result does not depend on the similarity threshold or the embedding model.
  - `semantic.checked(cache)` wraps a cache with LangChain's interface (`lookup(prompt, llm_string)`, `update(prompt, llm_string, return_val)`) and probes `llm_string` (model and settings, as one field) after each update. It subclasses LangChain's `BaseCache` when LangChain is installed; LangChain is not required.
  - `semantic.probe(get, data, fields)` probes named fields of any request (for example `model`) given a lookup function.
  - Findings are `SemanticScopeError` (a `Violation`) and follow `configure(mode=...)`: strict raises, warn and deferred record, off makes no probe lookups. `semantic.unwrap(cache)` returns the wrapped cache.
- Plan, interface addendum, acceptance tests and results in `evaluation/semantic-mode/`; tests in `tests/test_semantic_mode.py` and `tests/semantic/` (an in-memory stand-in for Upstash Vector, and Upstash's fix from PR #3, MIT, copied unchanged). Seven cases fixed in advance, all as expected; 19 of 19 checks passed on GitHub Actions (workflow `.github/workflows/semantic-mode.yml`). CI runs the rows that need no embedding download.
- `evaluation/npm-rule-2/`: the plan (and its hash) for a future pre-registered study by the same author. Plan only; no rule, run or result yet.

### Known limits
- Seven cases, five from public reports (Upstash #2 and its fix, GPTCache #712 and PR #719), one control and one planted bug. No real application was tried.
- Upstash ran against an in-memory stand-in for its hosted vector index; the bug and fix are in Upstash's client code, which ran unchanged.
- Only model settings are probed: LangChain caches receive them as one `llm_string`, so findings name that field rather than the single setting. Tenant and user scope are not probed.
- One extra lookup per probed field per stored answer, in test modes only.

### Unchanged
- The checking library, the trace check, the adapters and the pytest plugin: `core.py`, `traces.py`, `adapters/` and `pytest_plugin.py` are byte-identical to 0.9.1; `__init__.py` differs only in the version label.

## 0.9.1 - 2026-12-29

No code changes. This release archives studies and documents added since 0.9.0.

### Added
- `evaluation/semantic-scope/`: a pre-registered measurement of model separation in GPTCache's default semantic mode (GPTCache 0.1.44, default Onnx embedding, all 999 question pairs of GPTCache's benchmark file). With PR #719's `last_content_with_model`, 999 of 999 requests for model B hit model A's cached answer at the default threshold 0.8 for both model pairs; at 0.95, 766 of 999 (gpt-4o vs claude-3-5-sonnet) and 999 of 999 (gpt-4o vs gpt-4o-mini). Two of three written predictions confirmed, one partly. Plan frozen by hash before measuring; one addendum (Transformers pinned to 4.57.6) written before any result; two runs on GitHub Actions gave identical numbers. Workflow: `.github/workflows/semantic-scope.yml`.
- `docs/cache-provenance-detector.md`: public design of a detector that flags cache hits served from another context (model, caller, tenant, system prompt, age) using OpenTelemetry traces. Rule R4 is the trace check shipped in 0.9.0; rules R1 to R3 and R5 are proposals that need provenance and age data caches do not export yet.
- Three advisory studies by the same author, each archived with its own DOI (see CITATION.cff): `evaluation/advisory-recall/` (recall of the advisory scan's filter, estimated 64%), `evaluation/npm-static-rule/` (one static rule on 51 npm advisories; usability bar failed) and `evaluation/advisory-extension/` (census of the remaining cache-keyword advisories; extended set 171 advisories).

### Known limits
- The semantic-scope measurement uses one embedding model, one dataset, synthetic answers and no system prompts; PyPI 0.1.44 may differ from GPTCache's main branch. One author wrote the plan, script and report.

### Unchanged
- The checking library, the trace check, the adapters and the pytest plugin: `core.py`, `traces.py`, `adapters/` and `pytest_plugin.py` are byte-identical to 0.9.0; `__init__.py` differs only in the version label.

## 0.9.0 - 2026-12-28

### Added
- `keyed_values.traces`: a production check from exported OpenTelemetry traces (OTLP JSON or JSON Lines). Rule R4 reports cache hits (`gen_ai.response.cached = true`) whose answer came from a different model than requested. Normal dated model names are learned from uncached calls; `--allow-group` declares models that share answers on purpose (LiteLLM caching groups). Command line: `python -m keyed_values.traces check traces.json`; exit code 1 on a warning.
- Counts LiteLLM's `litellm.cache_hit` as a cache hit (more flags with `--cache-flag`) and ignores a provider prefix on the requested model (`openai/gpt-4o`), both found on real LiteLLM 1.115.1 traces.
- Plan written before the code, synthetic traces from the GPTCache #712, Upstash #2, Higress #5589 and LiteLLM caching-groups reports, one real LiteLLM trace, one real OpenInference trace, and 38 acceptance tests: `evaluation/traces/`, `tests/traces/`, `tests/test_traces.py`. CI runs them.

### Known limits
- Real traces from two instrumentations only (LiteLLM 1.115.1 built-in logging; OpenInference 0.1.65), with mocked responses; the others are synthetic. No production deployment or real provider was tried.
- OpenInference's LiteLLM spans record only the requested model and no cache flag, so a cross-model hit is invisible there (recorded as a blind spot).
- If instrumentation copies the requested model onto a cached span, a cross-model hit is invisible (OpenTelemetry PR #928).
- Caller, tenant, system-prompt and age checks (rules R1-R3, R5) need provenance and age data that caches do not export yet.

### Unchanged
- The checking library: `core.py`, the adapters and the pytest plugin are byte-identical to 0.8.0; `__init__.py` differs only in the version label.

## 0.8.0 - 2026-12-25

### Added
- `keyed_values.adapters.flask_caching_cache.checked`: `cache = checked(Cache(app))` makes `@cache.memoize(...)` also run the checks, with the decorator lines unchanged.
  The key is Flask-Caching's own (its public `make_cache_key`), so `args_to_ignore` and the other key options are honoured. An argument left out of the key with `args_to_ignore` is reported if the function uses it.
  `ignore=` declares a deliberate omission (an unchecked promise). `delete_memoized` clears both stores. Off mode is the real Flask-Caching decorator.
- Tests showing that ordinary Django views are already checked by the cachetools adapter (user, `request.GET`, `request.META`, `request.headers`). No library change was needed for these.
- Acceptance tests, written and committed before the code: `tests/test_flask_caching_adapter.py` (29) and `tests/test_django_views.py` (14); plan, addendum and results in `evaluation/v08/`.

### Known limits
- **No third-party project was tried.** The tests use small functions with the real Flask-Caching 2.5.1 and real Django 6.1.4 request objects. Nothing is claimed about how often real projects can use this.
- If `unless`, `forced_update`, `is_stale`, `response_filter` or `cache_none` is passed, the function is not checked: the real decorator is used and a warning says so.
- Not covered: Flask `@cache.cached` views, Django `cache_page`, `memoize` on methods. `ignore=` is a promise the tool does not check.
- The new tests need `flask-caching`, `flask` and `django` installed.

### Unchanged
- The checking logic. `core.py` and `__init__.py` differ from 0.7.0 only in the version label; `pytest_plugin.py`, `adapters/lru.py` and `adapters/cachetools_cache.py` are byte-identical.

## 0.7.0 - 2026-12-25

### Added
- `ignore=` on the cachetools adapter (`cached` and `cachedmethod`): declare that a read of an input, or of anything below it, cannot change the result, so a deliberate key omission is not reported.
  Same meaning as `ignore=` in `keyed_values.cached`. A bare string counts as one entry. No effect in off mode. Not passed to cachetools.
- Acceptance tests, written and committed before the code: `tests/test_adapter_ignore.py` (36 cases; plan, addendum and results in `evaluation/v07/`).

### Result on real code
- airbyte-cdk v7.53.0, import line changed and `ignore=("timeout",)` added to one decorator: 8 passed and the same 3 network failures as the unmodified baseline, 0 findings (deferred mode). Without the `ignore` argument the finding on `timeout` returns. The declaration is the author's, based on the project's own test; the maintainers have not been asked.

### Known limits
- `ignore` is a promise by the person who writes it. The tool does not check it, and a wrong promise hides a real leak.
- One real project and one test file. Strict mode still re-runs the function, so call-count tests fail there; use deferred mode.

### Unchanged
- The checking logic. `core.py` and `__init__.py` differ from 0.6.0 only in the version label; `pytest_plugin.py` and `adapters/lru.py` are byte-identical.

## 0.6.0 - 2026-12-25

### Added
- `deferred` mode (`kv.configure(mode="deferred")`, or `pytest --keyed-values=deferred`). The cached function behaves like an ordinary cache during the test
  (one call on a miss, none on a hit), so tests that count calls see the real count. Each call is queued with a copy of its arguments and a snapshot of the
  registered `kv.source` values; `kv.flush()` replays the queue through the unchanged strict-mode checker. The pytest plugin flushes after the test body.
  New functions: `flush`, `pending`, `clear_pending`, `FlushReport`.
- Acceptance tests, written and committed before the code: `tests/test_deferred.py` (33 cases; plan, addenda and results in `evaluation/v06/`).

### Known limits
- Real-code acceptance on airbyte-cdk v7.53.0 **did not meet its pass condition**: 7 passed and 4 failed, against 8 and 3 for the unmodified baseline. The call-count assertion now passes;
  the test then fails on a true finding (the key leaves out `timeout`, which the project does on purpose). The adapter has no `ignore=` option yet.
- The queue is capped at 1000 calls (extra calls are dropped and counted). Arguments that cannot be copied are skipped and counted. Only registered `kv.source` values are snapshotted.
- `--keyed-values=off` turns off the plugin only; the library default mode stays `strict`.

### Corrected
- `evaluation/v05/RESULTS_v05.md` said "0 alarms" for the airbyte-cdk run. That was not supported (the test failed on its own assertion first, hiding any finding). See `evaluation/v05/RESULTS_v05_CORRECTION.md`.

### Unchanged
- The checking logic. `core.py` differs from 0.5.0 by additions and 3 removed lines (version label, mode validation); `adapters/lru.py` is byte-identical.

## 0.5.0 - 2026-12-24

### Added
- `keyed_values.adapters.cachetools_cache`: drop-in `cached` and `cachedmethod` for cachetools (tested with 8.0.5). One import changes; the decorator line stays.
  Off mode is the real cachetools decorator. Strict and warn mode run the checks and serve results from a Keyed Values store; `cache_clear()` clears both.
- Acceptance tests, written before the code: `tests/test_cachetools_adapter.py` (21 cases; plan in `evaluation/v05/`).

### Known limits
- The checks re-run the cached function, so a test that counts calls to the underlying function can fail in strict and warn mode.
- `cachedmethod`: reads of `self` are not checked (one cache per instance in cachetools).
- The mode for a method is read when it is looked up (`obj.method`), not when it is called.

### Changed
- `adapters/lru.py` docstring: corrected what is detected (plain globals are not seen) and documented the differences between test modes and `off` mode (cache_info, maxsize, unhashable arguments). Documentation only; the code is identical to 0.4.2.

### Unchanged
- The checking logic. `core.py` and `__init__.py` differ from 0.4.2 only in the version label; `pytest_plugin.py` is byte-identical. `adapters/lru.py` differs only in its module docstring (see Changed).

Correction, 28 Dec 2026: this entry first said `adapters/lru.py` was byte-identical to 0.4.2. The docstring was edited 27 minutes after 0.4.2 and the note sat under a stray "Unreleased" heading at the end of this file. The 0.5 test `test_files_unchanged_since_0_4_2` compares against the file after that edit (sha256 22f7add1…), not the 0.4.2 tag (28b9328b…). Checked with `git diff v0.4.2 v0.5.0`; later releases' "unchanged" notes are accurate.


## 0.4.2 - 2026-12-21

### Fixed
- The `lru_cache` adapter: `cache_clear()` now also clears the Keyed Values
  cache in strict and warn modes. Before, clearing the cache and then changing
  the underlying data still returned the old value in those two modes. Off mode
  was not affected. A regression test covers all three modes.

### Changed
- Version labels are consistent at 0.4.2 (package, library docstring, README).
- README: the Python requirement now matches `pyproject.toml` (3.9+).
