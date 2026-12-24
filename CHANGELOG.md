# Changelog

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
