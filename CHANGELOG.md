# Changelog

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

### Unchanged
- The checking logic. `core.py` and `__init__.py` differ from 0.4.2 only in the version label; `pytest_plugin.py` and `adapters/lru.py` are byte-identical.


## 0.4.2 - 2026-12-21

### Fixed
- The `lru_cache` adapter: `cache_clear()` now also clears the Keyed Values
  cache in strict and warn modes. Before, clearing the cache and then changing
  the underlying data still returned the old value in those two modes. Off mode
  was not affected. A regression test covers all three modes.

### Changed
- Version labels are consistent at 0.4.2 (package, library docstring, README).
- README: the Python requirement now matches `pyproject.toml` (3.9+).

## Unreleased
- Adapter docstring: corrected what is detected (plain globals are not seen) and documented
  the differences between test modes and `off` mode (cache_info, maxsize, unhashable arguments).
