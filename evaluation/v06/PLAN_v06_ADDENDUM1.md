# Addendum 1 to PLAN_v06.md

Written 2026-12-25 (UTC), **before any test file or implementation code for 0.6.0 exists**, after reading how the evaluation scorer and `core.py` read hidden state.
PLAN_v06.md is unchanged (sha256 `d73bbefd79754151c7d6bc414dcc55796f53740fe206922f0724de2cbec28905`).

## 1. A gap found while designing the tests

Many of the library's own scenarios change hidden state (a registered `kv.source`, or a mutated argument) between two calls. If checks are replayed at `flush()`, a replay would see the state of the
later time, and a leak that depends on the earlier state would be missed. The plan said state may change between the call and the flush; for the two cheapest cases that is avoidable, so this addendum adds them to the scope.

## 2. Added to the scope

- **Source snapshot.** When a call is queued, the value returned by every registered source getter is captured. During that call's replay, the registered getters are temporarily replaced by getters that return the captured values (and restored after, even on error). A getter that raises at capture time is left live for that replay.
- **Argument snapshot.** When a call is queued, `copy.deepcopy` of its arguments is attempted. If it succeeds, the replay uses the copy. If it fails, the replay uses the original objects and the call is counted as `uncopied`.
- **Report.** `flush()` returns an object with `.replayed`, `.dropped`, `.uncopied` and `.violations` (the list of findings recorded during the replay). `pending()` returns the number of queued calls.
- Violations found during a replay are also added to `violations()`, so existing scoring code that reads `violations()` works after a flush.
- During a replay the mode is temporarily "warn", so every finding is recorded; `flush()` then raises the first one unless `raise_on_violation=False`.

## 3. Equivalence claim, restated

Detection equals strict mode for state read through registered sources and for arguments that can be deep-copied. It is not claimed for other ambient state (environment variables, files, the clock, global variables) unless the project reads it through `kv.source`.

## 4. Added acceptance tests

12. **Source snapshot:** a same-key, different-state pair of calls whose state changes between the calls is flagged after the flush exactly as in warn mode.
13. **Argument snapshot:** an argument mutated after its call is replayed with its call-time values; and an argument that cannot be deep-copied is counted as `uncopied` and still replayed.

## 5. Changes to existing test files

- `tests/test_cachetools_adapter.py`: the test `test_files_unchanged_since_0_4_2` compared four library files with 0.4.2 hashes. Version 0.6.0 deliberately changes `core.py`, `__init__.py` and `pytest_plugin.py`. In the 0.6.0 copy of that file, the `FROZEN` list keeps only `adapters/lru.py` (still expected unchanged) and the label rule for `core.py` and `__init__.py` is removed. Nothing else in the file changes. The additive check in `tests/test_deferred.py` takes over for `core.py`. The diff is stored in `test_diff_for_addendum1.txt`.
- All other existing test files are untouched.

## 6. Written before or after results?

Written before any 0.6.0 test or code and before any result of 0.6.0.
