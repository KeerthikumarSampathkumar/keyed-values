# Plan 0.7.0, addendum 1

Written 25 December 2026, **after** the tests were written and run against the unmodified 0.6.0 adapter and against a reference shim, and **before** any implementation is committed. No result about 0.7.0 on real code has been seen.

1. **Test layout.** `tests/test_adapter_ignore.py` has 36 test cases. Plan items 2 to 6 and 8 are run in strict, warn and deferred mode (parametrized); item 4 has three variants (name prefix, attribute reads, item reads); item 6 has a second test that reads of `self` stay unchecked.
2. **Item 9 detail.** `core.py` and `__init__.py` may differ from the stored 0.6.0 copies by **zero or one** replaced line (the version label); the stored copies (`core_0.6.0_reference.py`, `init_0.6.0_reference.py`) are checked against the 0.6.0 hashes first.
3. **Run against unmodified 0.6.0:** 29 failed, 7 passed (`TEST_OUTPUT_before_implementation.txt`). All 29 failures are `TypeError: ... got an unexpected keyword argument 'ignore'`. The 7 passes are the 3 control cases (without `ignore` an omitted input is reported, in all three modes) and the unchanged-file checks (items 9 and 10).
4. **Reference run.** To check the tests can be satisfied, I ran them against a scratch copy of the adapter with the obvious change (`reference_shim_adapter_v07.py`: pass `ignore` through, convert a bare string to one entry, add it to the `self` entry for methods): 36 passed (`TEST_REFERENCE_RUN_shim.txt`). No test was changed after that run. The shim is not the implementation; the implementation is judged by a run from a fresh clone after it is committed.
5. Nothing in the plan's pass conditions, expectations or scope changes.
