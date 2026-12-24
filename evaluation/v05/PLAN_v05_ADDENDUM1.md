# Addendum 1 to PLAN_v05.md

Written 2026-12-24, AFTER the 21 acceptance tests passed and after the airbyte run (7 passed, 4 failed), BEFORE release.

**What changes:** one test. Plan section 2 says `core.py`, `__init__.py`, `pytest_plugin.py` and `adapters/lru.py` stay byte-identical to 0.4.2, and that version labels change.
The version label lives inside two of those files (`__version__` in `__init__.py`, line 1 of the `core.py` docstring), so the two statements conflict. I noticed this when preparing the release.

**Resolution:** the test `test_files_unchanged_since_0_4_2` is relaxed for those two files only: the hash is checked after replacing the string `0.5.0` by `0.4.2`, and the file must contain `0.5.0` exactly once.
`pytest_plugin.py` and `adapters/lru.py` are still compared byte for byte. The other 20 test cases are unchanged. The exact diff is `test_diff_for_addendum1.txt`.
The original test file in this folder is not edited; the amended file is `tests/test_cachetools_adapter.py`.

**Written after seeing results:** yes. The change does not affect any other test and does not make a failing test pass for another reason; the check on the two files was passing before the version bump.
