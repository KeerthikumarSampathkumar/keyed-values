"""Record of the glue code run on 2026-12-30 between the committed clone and screen scripts.
Not part of the frozen scripts and not unit-tested; it only splits and joins files. Reproduced here so the steps can be checked.

Why it exists: the first clone pass ran the workspace out of disk space. Clones that failed with a disk-related message were retried; the screen was then run in batches
(committed s1_screen.py, unchanged) and the batch outputs were joined. Steps, in order:

1. clone_log_pass1.csv = the log of the first pass, unchanged.
2. retry set = candidates whose pass-1 status was clone_failed with a note other than "could not read Username" (disk-related: "invalid index-pack output",
   "cannot copy ... templates", "git restore", "unable to update", "error closing file", etc.), plus the 5 candidates not reached before the process was stopped.
   Cloned again with the committed s1_clone.py into clone_log_retry.csv.
3. clone_log_final.csv = for each of the 838 pending candidates, the retry row if one exists, else the pass-1 row.
4. Screen run with the committed s1_screen.py three times: batch 1 (pass-1 ok rows), batch 2 (retry ok rows), and the failed rows (clone_failed, too_large).
5. screen_all.csv = the three outputs joined, sorted by owner and repo (case-insensitive). Cross-batch rule: if two qualifying rows share a commit hash, keep the first in sorted
   order and mark the other duplicate_head. Found: none.
6. no_hint_sample.csv = random.Random(20261230).sample(sorted list of (owner, repo) with reason no_cache_hint, 10), the same call the screen script makes, over the joined list.
7. lang_of_qualifying.csv = dominant language per qualifying project (most files by extension, outside test, vendor, docs and build folders). Derived after the screen; used only to describe the population.
"""
