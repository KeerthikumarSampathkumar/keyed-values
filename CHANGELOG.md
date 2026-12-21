# Changelog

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
