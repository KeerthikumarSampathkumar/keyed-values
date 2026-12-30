# Stage 1a log: clone and screen (gateway and cache-library study)

Run 2026-12-30 (UTC afternoon) from the committed scripts (repository commit fce6437). Candidates: results/candidates.csv, 838 pending.

## What happened

- First clone pass: 833 of 838 were logged before I stopped it. The workspace ran out of disk space during the pass, so some clones failed for that reason. 674 cloned, 8 too large, 151 failed.
- Of the 151 failures: 100 were "could not read Username", which is what GitHub answers for a repository that does not exist, was renamed or is private. I checked that an arbitrary public repository clones fine and a made-up one gives the same message, so these are counted as clone_failed (real). 51 were disk-related and were retried, together with the 5 not reached, 56 in all.
- Retry: 52 cloned, 3 too large, 1 failed again (a checkout error specific to that repository).
- Final clone log: 726 cloned, 101 failed, 11 too large (clone_log_final.csv). The first-pass log is kept unchanged (clone_log_pass1.csv).
- The screen (committed s1_screen.py, unchanged) was run in three batches because of disk space, and the outputs joined (s1_glue_record.py). Cross-batch duplicates: none.

## Screen result (screen_all.csv, 838 rows)

| Outcome | Count |
|---|---|
| Qualifies for reading (cache hint found) | 382 |
| no_cache_hint | 257 |
| clone_failed | 101 |
| licence_not_recognised | 54 |
| archived_banner | 22 |
| too_large | 11 |
| too_old | 8 |
| duplicate_head | 3 |

## Check on the screen (PLAN_ADDENDUM2 section C)

10 of the 257 no_cache_hint projects were drawn with seed 20261230 and read by hand: none has a model-request cache (no_hint_sample.csv says what each cache is: tool-list cache, model-metadata cache, VM image cache, token accounting, circuit-breaker state, OAuth session cache, decision-pack cache, or no cache code). Result 0 of 10, so the rule says the screen stands and the 257 stay excluded.

## Population described (derived after the screen, not used to choose anything)

Dominant language of the 382: TypeScript/JavaScript 245, Python 60, Go 45, Rust 25, Java/Kotlin 4, C# 1, Lua 1, other 1. Blood: none. Source: lists 167, npm only 215.

## Not yet decided

PLAN section 6 reads each qualifying project. 382 is more than can be read carefully (the plan expected about 30, expectation E1). The reading rule for this many is to be written as Addendum 3 before any code is read. Nothing has been read yet except the 10 no-hint projects above.
