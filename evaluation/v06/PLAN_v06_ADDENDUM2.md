# Plan 0.6.0, addendum 2

Written 2026-12-25, **after** the results were seen (after the airbyte acceptance run). Nothing here changes a rule, a test or a pass condition.

1. The plan's pass condition for the airbyte acceptance included "0 alarms". That figure was copied from the 0.5.0 acceptance, where it was never supported (the test body failed first, so the plugin could not show a finding). The condition stays as written and is reported as **not met**.
2. After the first run of `tests/test_deferred.py` (31 passed, 2 failed) I changed the implementation (ordered clear events). No test file was changed after the tests were committed (check: `TESTS_v06.sha256` still matches).
3. `--keyed-values=off` disables the plugin only; the library default stays `strict`. Recorded as an observation in `RESULTS_v06.md`; no code change.
