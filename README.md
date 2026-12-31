# Keyed Values

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25489153.svg)](https://doi.org/10.5281/zenodo.25489153)

📖 Read the story: [How Keyed Values caught 45/45 cache bugs across 17 projects](https://dev.to/keerthikumarsampathkumar/i-built-a-tool-that-catches-cache-key-bugs-in-python-and-it-found-all-45-in-my-test-set-311p)

**A cached value must not depend on anything its cache key leaves out.**

When a cache key forgets an input the cached result depends on (the user, the tenant, a role,
a header, a query parameter, a system prompt), one caller is served another caller's result.
That is how Steam showed users each other's account pages in 2015, and how LLM gateways leaked
answers between users in 2026. Keyed Values records what a cached function actually reads and
checks it against what the key covers.

```python
import keyed_values as kv

@kv.cached(key=lambda req: req.path)
def dashboard(req):
    return render(orders_for(req.user))
```

In a test, the first call fails with:

```
CoverageError: dashboard (cache 'cache'): the cached value read req.user.id, but the key does
not include it. Callers that differ only in this would share one entry. Add it to the key, or
list it in ignore= if it cannot change the result.
```

> **Status: research prototype (0.10.1).** Python run-time library, tests, randomised soundness
> test, and an evaluation on 45 real, already-fixed cache-key bugs from 17 projects, in three
> sets. Each later set was chosen by a written rule after the library was frozen. Part of a family with
> [Reasoned Absence](https://doi.org/10.5281/zenodo.25051098) and [Reasoned Freshness](https://github.com/KeerthikumarSampathkumar/reasoned-freshness).

## New in 0.4: over-keying (cost) and a pytest plugin

The leak check above finds keys that **leave out** an input that matters. Version 0.4 adds the
mirror image: keys that **include** an input that never changes the result. Those inputs split the
cache into entries that always hold the same value, so the cache misses where it should hit, which
wastes compute and, for LLM caches, money. Turn it on with `kv.configure(overkeying=True)` and read
the findings from `kv.over_keys()`. Over-keying is advisory, never raises, and reports a *candidate
to review*, not a safe deletion: it is an observation across the values tested, and the leak check
still guards the other direction, so acting on a cost finding cannot silently create a leak.

A **pytest plugin** runs both checks as part of your normal test suite:

```bash
pip install git+https://github.com/KeerthikumarSampathkumar/keyed-values
pytest --keyed-values=strict              # a leaking key fails the test, with the witness pair
pytest --keyed-values=strict --keyed-values-cost   # also print the over-keying cost report
pytest --keyed-values=deferred            # checks run after each test body; call counts stay correct (0.6.0)
```

Any test that exercises a `@kv.cached` function is checked. Drop the included
`.github/workflows/keyed-values.yml` into a repository to run it on every pull request; it
posts the findings as a comment on the PR.

### Drop-in adapter for `functools.lru_cache`

You don't have to rewrite your caches to check them. Swap the import:

```python
from keyed_values.adapters import lru_cache   # instead of functools.lru_cache

@lru_cache(maxsize=256)
def price(sku, currency):
    return look_up(sku, currency)
```

In tests this checks that the function reads nothing outside its arguments (a hidden read of the
current user or tenant is a leak) and flags arguments that never change the result (over-keying).
In production (`mode="off"`) it is exactly `functools.lru_cache` — same cache, speed, `cache_clear`
and `cache_info`.

In `strict` and `warn` modes (tests) the checked cache is used instead, so `cache_info()` reports
zeros and `maxsize` is not applied there. `cache_clear()` clears that checked cache as well (fixed
in 0.4.2). `Cache.efficiency()` reports how many stored entries are redundant, so you can put a
number on the saving.

### Cache inventory

After a test run, `kv.inventory()` (or `kv.inventory_markdown()` for a table) lists every cache the
tests exercised: the function, what its key is built from, what its result depends on, and whether
the two agree. It's a quick map of where caching happens and where a key is missing or carrying a
useless input. The CI workflow includes this table in the pull-request comment.

| Function | Cache | Key built from | Result depends on | Status |
| --- | --- | --- | --- | --- |
| `orders` | cache | req['path'] | req['path'], user | LEAK: missing user |
| `price` | cache | sku, cur, trace | sku, cur | over-keyed: trace |
| `docs` | cache | path | path | ok |

## Preview: checking production traces

Keyed Values checks cache keys in tests. `keyed_values.traces` looks for the same bug class in production, in OpenTelemetry traces you already export: a cache hit whose answer came from a different model than the one requested.

```
python -m keyed_values.traces check traces.json --allow-group gpt-4o,gpt-4o-mini
WARNING R4 trace=d977… span=dee3… cache hit for claude-3-5-sonnet served an answer from gpt-4o-mini-2024-07-18 (seen answering uncached gpt-4o-mini calls)
```

It reads OTLP JSON, learns normal dated model names from uncached calls, and treats declared groups (such as LiteLLM caching groups) as intended sharing. Exit code 1 on a warning, so it can fail a CI job. It also reads LiteLLM's own `litellm.cache_hit` flag. Tested on synthetic traces modelled on the GPTCache, Upstash and Higress reports and on real LiteLLM 1.115.1 traces with mocked responses (OpenInference's LiteLLM spans do not record the served model or cache hits, so the check cannot work on them); see [evaluation/traces/RESULTS.md](evaluation/traces/RESULTS.md) for what this does and does not show.

## Try it in 2 minutes

You need Python 3.9 or newer. Nothing is sent anywhere: no account, API key or internet service is
involved, and the check runs inside your own tests.

```bash
pip install git+https://github.com/KeerthikumarSampathkumar/keyed-values
```

Then download `examples/quickstart.py` from this repository and run `python quickstart.py`. It shows
an online shop that keyed its order pages on the address only, and the problem Keyed Values reports:

```
PROBLEM: order_page (cache 'cache'): the cached value read req.user.id, but the key does not
include it. Callers that differ only in this would share one entry (req.user.id = 1 and 7920 give
the same key but different results). Add it to the key, or list it in ignore= if it cannot change
the result.
```

### Using it on your own code

1. Put `@kv.cached(key=...)` on the function whose result you cache, with the same key your cache
   uses today.
2. Pass the request (or whatever the function reads) as an argument, so Keyed Values can see what
   the function uses.
3. Run your existing tests with `kv.configure(mode="strict")`. Every gap stops the test and shows two
   values that would share one cache entry. In production, use `mode="off"`: nothing is checked and
   nothing is slowed down.

Everything the function reads from its arguments is tracked automatically. Inputs that never change the result can be
listed in `ignore=`, and results that must never go into a shared cache can be marked with
`kv.mark_private()`.

## Three checks

| Check | Catches | Needs |
| --- | --- | --- |
| **C1 coverage** | the cached value read an input the key does not cover | one ordinary call |
| **C2 consistency** | two calls with the same key read different values (lossy keys, e.g. a missing and an empty header encoded alike) | two calls |
| **C3 private** | a result marked private (e.g. it sets a session cookie) stored in a shared cache | one call |

Modes: `strict` (raise, for tests), `warn` (record), `off` (production; plain memo cache).
In `warn` mode a violation is recorded but nothing changes: a result marked private is still
stored and served from a shared cache, so use `strict` in tests if you want it to fail. `strict`
raises `PrivateError` in that case.

## Results at a glance

| Test | Result |
| --- | --- |
| Unit tests | 31/31 |
| **10 new real bugs, third set** (Superset, Mastodon, Outline, Ghost, n8n), chosen after 0.3 was frozen | **10/10 caught, 9 from one call**; 1 false alarm on the 10 fixes; best pattern rule 2/10. Passes the pre-written bar |
| **15 bugs from a public advisory database, fourth set** (found by a fixed keyword filter, drawn by a seeded shuffle, rules committed before any case was converted) | **15/15 caught, 13 from one call**; 1 false alarm on the 15 fixes; best pattern rule 4/15. Passes the pre-written bar. Out of scope (ambiguous keys, collisions): 3/5 caught. See [RESULTS_v04.md](evaluation/real-bugs/RESULTS_v04.md) |
| 10,000 random programs, injective and lossy keys | 0 leaks unflagged with the full library; C1 flags 6,213 of 6,245 leaky programs on their first call |
| Planted bugs in the checker | all three detected |
| **14 held-out real bugs** (Discourse, Directus, Django, undici, axios-cache-interceptor, Wagtail, Nuxt) | **14/14 caught, 12 from one ordinary call**; 1 false alarm on the 14 fixes; best pattern rule 5/14 |
| 21 design-set real bugs (LiteLLM, Spring AI, Directus, Django, django-cms, Discourse, Tandoor, undici, axios-cache-interceptor, Nuxt, Strapi) | 21/21 caught from one call; false alarms on fixes down from 7 (0.1) to 2 |

0.3 alarms come with a witness: two values that give the same key but different results. On all
45 bugs, 0.3 catches 45 (42 from one call) with 2 false alarms on the fixed versions; the better
pattern rule catches 17. See the [0.3 results](evaluation/real-bugs/RESULTS_v03.md) and, for 0.2,
[RESULTS_v02.md](evaluation/real-bugs/RESULTS_v02.md).

A fourth set of 15 further bugs, drawn from the advisory corpus, was scored on 0.4.2 with the same kind of pre-written bar: [RESULTS_v04.md](evaluation/real-bugs/RESULTS_v04.md).

## Changes in 0.10.1: tenant and user scope in semantic caches

- **No code changes.** 0.10.0's `semantic.probe` already takes any request field; this release tests
  it on tenant and user scope. Hand it the application's own lookup and name the scope field:

  ```python
  semantic.probe(lambda d: app.lookup(d["tenant"], d["prompt"]),
                 {"tenant": "tenant-a", "prompt": question}, fields=("tenant",))
  ```

- **Result.** Six cases fixed in advance, all as expected (15 of 15 checks on GitHub Actions with
  Redis): the LiteLLM semantic-cache leak between end users behind one key (CVE-2026-89032) and a
  forgotten tenant filter are reported; LiteLLM's opt-in fix, separate keys and a filtered RedisVL app
  stay silent. See [evaluation/semantic-tenant/RESULTS.md](evaluation/semantic-tenant/RESULTS.md).
- **Limits.** One real case, one library, one planted bug; the probe checks only the fields you name.
- Also archived: two studies by the same author (Django `cache_page`; which published cache-scope
  advisories are still open), each with its own DOI under How to cite.

## Reported upstream

Issues reported from this work and fixed by the projects:

| Project | Report | Problem | Fix |
| --- | --- | --- | --- |
| LiteLLM | [BerriAI/litellm#62290](https://github.com/BerriAI/litellm/issues/62290) | The OpenTelemetry logger never set `gen_ai.response.cached`, and `gen_ai.request.model` gained a provider prefix only on cache hits | [PR #62354](https://github.com/BerriAI/litellm/pull/62354), merged 30 Dec 2026 |

## Changes in 0.10.0: semantic caches

Semantic caches (GPTCache, Upstash, the LangChain semantic caches) match questions by similarity, so the
exact-key checks above do not apply. `keyed_values.semantic` checks them another way: after an answer is
stored, it asks the **identical** question again with one context field changed. A hit means the cache
ignored that field, whatever its similarity threshold.

```python
from langchain_core.globals import set_llm_cache
from keyed_values import semantic

set_llm_cache(semantic.checked(my_semantic_cache))   # in tests; reports a cache that ignores llm_string
```

For other caches, `semantic.probe(get, request, fields=("model",))` looks the request up again with each
named field changed. Findings are `SemanticScopeError` and follow the usual modes (strict raises, warn
records, off does nothing).

- **Result.** Seven cases fixed in advance, all as expected (19 of 19 checks on GitHub Actions): Upstash's
  bug and GPTCache's two semantic key functions are reported; Upstash's fix, GPTCache in exact-match mode
  and LangChain's in-memory cache stay silent. See [evaluation/semantic-mode/RESULTS.md](evaluation/semantic-mode/RESULTS.md).
- **Limits.** Only model settings are probed (no tenant or user scope yet); no real application was tried.
- The checking library, trace check and adapters are unchanged.

## Changes in 0.9.1

- **No code changes.** The library, trace check, adapters and pytest plugin are the same as in 0.9.0.
- **Semantic-mode measurement.** In GPTCache's default semantic setup, adding the model to the embedded text (GPTCache PR #719) did not keep models apart: 999 of 999 cross-model requests were served the other model's answer at the default threshold, for both model pairs. Pre-registered, two identical runs. See [evaluation/semantic-scope/RESULTS.md](evaluation/semantic-scope/RESULTS.md).
- **Design of a cache provenance detector**, of which the 0.9.0 trace check is the first rule: [docs/cache-provenance-detector.md](docs/cache-provenance-detector.md).

## Changes in 0.9.0

- **Trace check (preview).** `python -m keyed_values.traces check traces.json` reads exported OpenTelemetry traces and warns when a cache hit served an answer made by a different model than the one requested (rule R4). It learns normal dated model names from uncached calls, takes `--allow-group` for intended sharing such as LiteLLM caching groups, reads LiteLLM's own `litellm.cache_hit` flag, and exits 1 on a warning.
- **Evidence:** a plan written before the code; synthetic traces from the GPTCache, Upstash and Higress reports; real traces from LiteLLM 1.115.1 (caught after two fixes, both recorded in the plan before the re-run) and from OpenInference 0.1.65 (the bug is invisible there: no served model or cache flag recorded). See [evaluation/traces/RESULTS.md](evaluation/traces/RESULTS.md).
- **Unchanged:** the checking library, adapters and pytest plugin.

## Changes in 0.8.0

- **Flask-Caching.** `from keyed_values.adapters.flask_caching_cache import checked` and `cache = checked(Cache(app))`; the `@cache.memoize(...)` lines stay as they are.
  The key is Flask-Caching's own, so `args_to_ignore` works as usual, and an argument you leave out with it is reported if the function uses it. `ignore=("b",)` on `memoize` declares a deliberate omission (an unchecked promise; a wrong one hides a real leak).
  If you pass `unless`, `forced_update`, `is_stale`, `response_filter` or `cache_none`, that function is not checked and a warning says so.
- **Django views** need no new code. Use the cachetools adapter with a key built from the request, for example
  `@cached(cache, key=lambda request: hashkey(request.path))`; a view that also reads `request.user`, `request.GET`, `request.META` or `request.headers` is then reported.
  Django's own `cache_page` and Flask `@cache.cached` views are **not** covered yet.
- **Result, stated plainly.** 43 acceptance tests, written before the code, pass; nothing was skipped. **No third-party project was tried**, so this release says nothing about how often real projects can use it.
  Details: [`evaluation/v08/RESULTS_v08.md`](evaluation/v08/RESULTS_v08.md). The new tests need `flask-caching`, `flask` and `django` installed.
- The checking logic is unchanged. The evaluations of the bug sets were run on 0.4.2 and stay tied to the `v0.4.2` tag.

## Changes in 0.7.0

- **`ignore=` in the cachetools adapter.** `@cached(cache, key=my_key, ignore=("timeout",))` declares that `timeout` cannot change the result, so leaving it out of the key is not reported.
  It is the same `ignore` that `keyed_values.cached` already had. It hides only what you list (a leak on any other input is still reported).
- **A warning.** `ignore` is a promise you make; the tool does not check it. A wrong promise hides a real leak. Use it for omissions you have a reason for, such as a test that shows the omission is deliberate.
- **Result.** 36 acceptance tests, written before the code, pass. On airbyte-cdk the 0.6.0 bar is now met (8 passed, the same 3 network failures as the baseline, 0 findings in deferred mode), and the finding returns when the declaration is removed.
  The declaration was written by me from the project's own test; the maintainers have not been asked. Details: [`evaluation/v07/RESULTS_v07.md`](evaluation/v07/RESULTS_v07.md).
- The checking logic is unchanged. The evaluations of the bug sets were run on 0.4.2 and stay tied to the `v0.4.2` tag.

## Changes in 0.6.0

- **Deferred mode.** `pytest --keyed-values=deferred` (or `kv.configure(mode="deferred")`) keeps the call counts right: a cached function runs once on a miss and not at all on a hit,
  like a normal cache. The checks run afterwards, when `kv.flush()` replays the recorded calls through the same checker as strict mode (the plugin calls it after each test body).
  Use it when a test counts calls to the cached function, which fails in `strict` and `warn` mode because those re-run the function.
- **Result, stated plainly.** 33 acceptance tests, written before the code, pass; findings equal warn mode on all five real-bug sets. On the one real project tried (airbyte-cdk) the pre-set bar
  was **not met**: the call-count test now gets through, then fails on a true finding (a key that leaves out `timeout` on purpose). Details: [`evaluation/v06/RESULTS_v06.md`](evaluation/v06/RESULTS_v06.md).
- **A correction.** The 0.5.0 record said "0 alarms" on that project; that was not supported, because strict mode hid the finding. See `evaluation/v05/RESULTS_v05_CORRECTION.md`.
- **Limits.** The queue holds at most 1000 calls (extra ones are dropped and counted); uncopyable arguments are skipped and counted; only registered `kv.source` values are snapshotted.
  `--keyed-values=off` disables the plugin only; the library default is still `strict`.
- The evaluations of the 45-bug sets and the fourth set were run on 0.4.2 and stay tied to the `v0.4.2` tag.

## Changes in 0.5.0

- **cachetools adapter.** `from keyed_values.adapters.cachetools_cache import cached, cachedmethod` replaces `from cachetools import cached`
  and leaves the decorator line untouched. In `off` mode it is the real cachetools decorator (same cache object, eviction and attributes).
  In `strict` and `warn` mode the checks run with the same `key`, and `cache_clear()` works. Tested with cachetools 8.0.5 only.
- **Why.** The second external test ([record](https://doi.org/10.5281/zenodo.25599016)) found that swapping the decorator by hand dropped the project's own
  cache and its `cache_clear()`. The plan, tests and results are in [`evaluation/v05/`](evaluation/v05/).
- **Limits.** The checks re-run the cached function, so a test that counts how often the underlying function is called can fail in `strict` and `warn` mode
  (one airbyte-cdk test does). For `cachedmethod`, reads of `self` are not checked, because cachetools keeps a separate cache per instance.
- The logic of the library is unchanged: only the version label differs in `core.py` and `__init__.py`. The evaluations (the 45-bug sets and the fourth set)
  were run on 0.4.2 and stay tied to the `v0.4.2` tag; check that tag out to reproduce them.

## Changes in 0.4.2

- **Adapter fix.** In `strict` and `warn` modes, `lru_cache(...).cache_clear()` now also clears the
  Keyed Values cache. Before, clearing and then changing the underlying data still returned the old
  value in those two modes. `off` mode was not affected. A regression test covers all three modes.

## Changes in 0.3

- **Witness rule.** A coverage alarm is raised only when the library finds two values that give
  the same key but different results, and the message shows them. An input that no changed value
  can test is still reported, on the conservative side.
- **Values tried.** A marked copy, the opposite truthiness, the "nothing-like" values, and values
  seen on earlier calls. This removes 0.2's false alarms on keys that reduce an input to yes/no.

## Changes in 0.2

- **Coverage by counterfactual re-run.** A key read counts as covering an input only if
  changing that input changes the key. This replaces 0.1's rule that the value must appear in
  the key text, and removes the false alarms on keys that hash or transform a part.
- **Missing versus empty from one call.** The library swaps missing, None, "", 0 and False for
  each other. If the key stays the same but the result changes, that is a consistency error.
- **Plain arguments.** Plain arguments are now recorded; this fixes a 0.1 bug where they were
  silently skipped. They raise an alarm only if changing them changes the result.
- **New switches.** `configure(verify_compute=, runtime_consistency=, synthesize=)` turns the
  extra re-runs off.
- **Re-run cost.** The re-runs happen only in `strict` and `warn` modes (tests), never in
  `off`. The cached function and key function must therefore be safe to call again without side
  effects.

## Repository layout

| Path | Contents |
| --- | --- |
| `keyed_values/core.py` | The library (checking logic as in 0.4.2, plus deferred mode) |
| `keyed_values/traces.py` | Trace check (0.9.0): cache hits served from another model, from OpenTelemetry traces |
| `keyed_values/semantic.py` | Semantic-cache mode (0.10.0): probes whether a semantic cache separates on model settings |
| `keyed_values/adapters/` | Adapters: `lru_cache`, `cachetools_cache` (`cached`, `cachedmethod`), `flask_caching_cache` (`checked`, for `memoize`) |
| `keyed_values/core_v02.py`, `core_v01.py` | Frozen 0.2 and 0.1, kept for comparison |
| `tests/test_core.py` | Unit tests |
| `tests/fuzz_soundness.py` | Randomised soundness test (`--weakened` plants bugs) |
| `evaluation/real-bugs/` | Bug collection (CACHE_SCOPE_BUGS.md), method, cases, scorer, results |
| `evaluation/traces/` | 0.9.0 trace check: plan and addendum, trace generator, real-trace scripts (LiteLLM, OpenInference), results |
| `tests/test_traces.py`, `tests/traces/` | Trace-check acceptance tests and traces (synthetic and real) |
| `tests/test_semantic_mode.py`, `tests/semantic/` | Semantic-mode acceptance tests; Upstash stand-in index and Upstash's fix (MIT) |
| `evaluation/semantic-mode/` | 0.10.0 semantic mode: plan, interface addendum, test hashes, test output, results |
| `tests/test_semantic_tenant.py` | Tenant and user scope acceptance test (needs Redis Stack; runs on GitHub Actions) |
| `evaluation/semantic-tenant/` | 0.10.1 tenant and user scope: plan, two addenda, test hash, test outputs, results |
| `evaluation/django-cache-page/` | Django `cache_page` study (what the decorator keys on; 19 views in 26 projects): plan, addendum, scripts, results; archived at the DOI under Citing |
| `evaluation/open-cases/` | Which of the 98 npm and PyPI advisories in the 171-advisory set are still open on the latest release: plan, addendum, scripts, results; archived at the DOI under Citing |
| `evaluation/npm-rule-2/` | Future pre-registered study of a cross-function npm rule: plan, rule, scripts and a descriptive development run; the test-set run happens after August 2027, so no result yet |
| `evaluation/v08/` | 0.8.0 plan, spike notes, tests output and results (no third-party project tried) |
| `evaluation/v07/` | 0.7.0 plan, tests output, airbyte-cdk acceptance logs and results (bar met) |
| `evaluation/v06/` | 0.6.0 plan, addenda, tests output, airbyte-cdk acceptance logs and results (pass bar not met) |
| `evaluation/js-key-omission/` | Third external test (JavaScript): plan, scripts, tests, results; archived at the DOI under Citing |
| `evaluation/flask-apps-scan/` | Fourth external test (74 Flask projects from a pinned list; usability bar failed, 0 qualified): plan, scripts, tests, results; archived at the DOI under Citing |
| `evaluation/advisory-scan/` | Advisory scan (31,898 advisories since 2022; 367 candidates read by hand; 122 key-omission or shared-cache advisories in 100 packages): plan, scripts, tests, results; archived at the DOI under Citing |
| `evaluation/advisory-recall/` | Recall check of the advisory scan's filter (150 of 856 non-candidates read by hand; 12 found; estimated recall 64%): plan, scripts, tests, results; archived at the DOI under Citing |
| `evaluation/npm-static-rule/` | Static-rule test on the 51 known npm cases (one function-local rule; usability bar failed): plan, rule, scripts, tests, results; archived at the DOI under Citing |
| `evaluation/advisory-extension/` | Advisory scan extension (census of the 706 remaining cache-keyword advisories plus a 150-item second-filter sample; extended set 171 advisories): plan, scripts, tests, results; archived at the DOI under Citing |
| `evaluation/semantic-scope/` | 0.9.1 measurement: model separation in GPTCache's semantic mode (plan, addendum, script, data, results; run on GitHub Actions) |
| `docs/cache-provenance-detector.md` | Design of the cache provenance detector (rules R1 to R5; R4 implemented in `keyed_values.traces`) |
| `results/` | JSON output |
| `experiments/witness/` | Witness-rule experiment for 0.3 (separate copy; frozen 0.2 untouched) |
| `VERIFICATION.md` | Every factual claim re-checked against primary sources |

## Running

Python 3.9+, no dependencies.

```
python3 tests/test_core.py
python3 tests/fuzz_soundness.py 10000
python3 tests/fuzz_soundness.py 10000 --weakened
python3 evaluation/real-bugs/evaluate_v03.py    # 0.3 vs 0.2 on all three bug sets, with the pass bar
python3 evaluation/real-bugs/evaluate_v02.py    # 0.1, 0.1-lenient and 0.2 on the first two sets
python3 evaluation/real-bugs/evaluate_v04.py    # 0.4.2 on the fourth set (15 in scope, 5 out of scope)
python3 evaluation/real-bugs/evaluate.py        # the original 0.1 scorer
```

## Limits

A run-time check sees only code your tests run; inputs must be read through tracked objects
(`kv.track`, `kv.source`/`kv.read`, or automatically for function arguments); the evaluation
re-expresses code from four languages in Python and was done by the author; re-runs require the
cached function and key to be free of side effects. 
Concurrent calls that miss the same key at the same moment may each compute the value, as with
`functools.lru_cache`; the library's lock protects its own records, not the cached computation.
Next: witness search on covered inputs too (TS-09), an
independent conversion of a sample of cases, framework adapters, and a static checker.

## License and author

Apache 2.0. Keerthikumar Sampathkumar, Independent Researcher, Chengalpattu, India
([ORCID 0009-0005-5615-015X](https://orcid.org/0009-0005-5615-015X)). Developed with the
assistance of Claude (Anthropic).

## How to cite

Sampathkumar, K. (2026). *Keyed Values: checking that cache keys cover what cached values depend on*
(Version 0.10.1) [Computer software]. Zenodo. https://doi.org/10.5281/zenodo.25788875
(All versions, resolves to the latest: https://doi.org/10.5281/zenodo.25232783)
(Version 0.10.0: https://doi.org/10.5281/zenodo.25752065)
(Version 0.9.1: https://doi.org/10.5281/zenodo.25748242)
(Version 0.9.0: https://doi.org/10.5281/zenodo.25711545)
(Version 0.8.0: https://doi.org/10.5281/zenodo.25628783)
(Version 0.7.0: https://doi.org/10.5281/zenodo.25627210)
(Version 0.6.0: https://doi.org/10.5281/zenodo.25626195)
(Version 0.5.0: https://doi.org/10.5281/zenodo.25602245; all versions: https://doi.org/10.5281/zenodo.25232783)
(Version 0.4.2, the version the evaluations below were run on: https://doi.org/10.5281/zenodo.25489153)

Report on a pre-registered test of this library (and of the witness-testing method behind it):
Sampathkumar, K. (2026). *Witness-based testing of four bug classes, and a prospective test of Keyed Values 0.4.2*
(Version 2) [Preprint]. Zenodo. https://doi.org/10.5281/zenodo.25597475
Its plans, harness, case files, logs and hashes are in the evidence kit (version 22):
https://doi.org/10.5281/zenodo.25597103

Real-world corpus: a pre-registered scan of the GitHub Advisory Database found 52 fixed public bugs of this type
(39 packages; labels not independently checked; it does not by itself show that this tool would catch them):
Sampathkumar, K. (2026). *Keyed Values: a real-world corpus of fixed cache-key bugs from the GitHub Advisory Database (2022 to 2026)*
(Version 1) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25568028

Fourth bug set (method, cases, results; the cases are Python models, not the real libraries):
Sampathkumar, K. (2026). *Keyed Values 0.4.2 on a fourth bug set drawn from a public advisory corpus: method, cases and results*
(Version 1) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25594265

Second external test (a pre-registered scan of the 5,000 most-downloaded PyPI packages; 1 usable project, 0 findings):
Sampathkumar, K. (2026). *Second external test of Keyed Values 0.4.2: a mechanical scan of the top 5000 PyPI packages*
(Version 1.0) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25599016

Third external test (a pre-registered scan of the 5,000 most used npm packages for memoizers whose key leaves out an input, in JavaScript; 8 packages declare one, 0 qualifying call sites, 0 findings; it tests the rule, not this Python library):
Sampathkumar, K. (2026). *Third external test: a pre-registered scan of the 5,000 most used npm packages for memoizers whose key leaves out an input (no findings)*
(Version 1.0) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25623757

Fourth external test (a pre-registered scan of 74 cloned Flask projects from a pinned public list; 7 real cache call sites in 4 projects, none leaves an argument out of its key, 0 qualified against a bar of 4, the tool was never applied, 0 findings):
Sampathkumar, K. (2026). *Keyed Values 0.8.0 on 74 Flask projects from a pinned public list: a pre-registered scan (fourth external test)*
(Version 1.0) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25629338

Advisory scan (a pre-registered scan of 31,898 reviewed advisories published since 2022; 367 candidates read by hand; 122 advisories in 100 packages describe a cached value that depended on something its key left out; PyPI is 20% of those packages and the most common omitted input is a request header; one researcher plus one AI labelled them, no independent re-score yet):
Sampathkumar, K. (2026). *Advisory scan: cache-key omission bugs in published security advisories (pre-registered study)*
(Version v1) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25708309

Recall check of the advisory scan (a pre-registered random sample of 150 of the 856 advisories that mention caching but were not candidates; 12 were key-omission or shared-cache cases; estimated filter recall 64%, interval 51% to 76%, so the scan's 122 is a floor that may be about 1.5 to 2 times higher; five of the 12 labels are borderline; one researcher plus one AI labelled them, no independent re-score):
Sampathkumar, K. (2026). *Recall check for the Keyed Values advisory scan: how many cache key and shared-cache advisories did the filter miss?*
(Version 1.0) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25712628

Static-rule test (a pre-registered test of one function-local rule on the 51 known npm advisories from the scan; 46 testable; the rule flagged some function in a changed file for 26, but only 9 advisories in 3 packages were right-place hits and in 12 of 13 right-place cases it did not name the omitted input; the usability bar failed; one researcher plus one AI wrote, ran and judged it, the right-place criterion was set after the run, no independent re-score):
Sampathkumar, K. (2026). *Can a simple static rule find known npm cache-key omissions? A pre-registered test of one rule on 51 advisories (negative result)*
(Version 1.0) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25719473

Advisory scan extension (a pre-registered census of the 706 remaining keyword-matching advisories plus a 150-item sample from 931 advisories matching a second keyword pattern; census: 37 in-class; with the recall sample all 856 keyword-matching advisories are read, 49 in-class; second pattern: 0 of 150; extended set 171 advisories in 141 packages; eight of ten written expectations met, two missed and reported; one researcher plus one AI labelled them, 37 of the 171 are borderline, no independent re-score):
Sampathkumar, K. (2026). *Advisory scan extension: a census of cache-keyword advisories and a broader-filter sample (pre-registered)*
(Version 1.0) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25720912

Django `cache_page` check (a pre-registered study: which request inputs Django's per-view cache leaves out of its key, tested on a made-up app on Django 4.2.30, 5.2.20 and 6.1.4, plus a hand read of the 19 `cache_page` views in 6 of 26 cloned projects from a pinned list; custom headers, cookies, `request.session` and `request.user` with session auth are shared between callers unless declared, `Authorization` only on 4.2; 0 of 19 real views read an undeclared caller-specific input, so the plan's rule gives documentation only, not a Django adapter; 7 of 11 written expectations met, 4 missed and reported; one researcher plus one AI read and judged them, no independent re-score, small non-random sample):
Sampathkumar, K. (2026). *Which request inputs does Django's cache_page leave out of its cache key, and do real projects read them? A pre-registered check*
(Version 1.0) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25755622

Open-cases check (a pre-registered study of which of the 98 npm and PyPI advisories in the 171-advisory set are still open on the latest release: 99 of 102 advisory-package pairs are fixed; 3 are inside a vulnerable range, of which 2 are range errors in the advisory database and 1, django-cms 5.1.3, has a fix commit not yet released, confirmed by a local reproduction on a made-up project; every case was already public, so nothing new was found; 5 of 9 written expectations met; one researcher plus one AI read and judged them, no second rater; the other 73 advisories are not covered):
Sampathkumar, K. (2026). *Of 171 published cache-scope advisories, which are still open on the latest release? A pre-registered check*
(Version 1.0) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25783563

Gateway and cache-library study (a pre-registered reading study: whether open-source AI gateways and LLM cache libraries leave something out of the key of their response or semantic cache; 838 candidates from three lists and npm searches, 382 read by hand, 113 with a model-request cache; 61 have a key that looked complete, 13 omit something but document it or turn it off by default, 28 omit an input the answer depends on with no mitigation found, 11 undecided; for 18 of the 28 the project's own cache code, run on made-up data, returned one caller's answer to another; 7 of 8 written expectations met, 1 missed and reported; ten projects whose omitted input includes the caller, tenant, user or session are shown anonymously until private notices have run 90 days, seven having been reported on 2026-12-31; one researcher plus one AI selected, read and scored them, shallow reading budget, no independent re-score, not a rate for all projects):
Sampathkumar, K. (2026). *Do open-source AI gateways and LLM cache libraries leave something out of their cache key? A pre-registered reading study of 382 projects*
(Version 1.0) [Dataset]. Zenodo. https://doi.org/10.5281/zenodo.25827673 (all versions: https://doi.org/10.5281/zenodo.25827672)

Related work by the same author: Reasoned Absence, https://doi.org/10.5281/zenodo.25051098;
Reasoned Freshness, https://github.com/KeerthikumarSampathkumar/reasoned-freshness
