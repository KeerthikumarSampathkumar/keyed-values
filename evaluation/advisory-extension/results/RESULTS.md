# Advisory scan extension: results

Plan: `PLAN.md` (sha256 `bac0bab012998c97fbe2b61b030bd6b8f12df5854b4ff03caff809efdbf79e2f`), committed before any advisory in these sets was read.
Scripts and tests: committed and verified before the run (`SCRIPTS.sha256`, `TESTS_OUTPUT.txt`).
Run from the committed clone. Candidate-file hashes were taken before reading (`RUN_HASHES_before_reading.sha256`).
Every number below is produced by `tabulate_ext.py` (`tables_ext.md`, `ks_extended.csv`). No label was changed after the tables were run.

Who did what: one researcher plus one AI. The AI read and labelled every advisory; the researcher set the question and the rules and publishes the result. No second labeller, no peer review.

## What was done

- **Study A (census).** Every one of the 706 advisories that match the cache keyword filter but were not in the recall sample (population P = 856, minus the 150 already read) was read and labelled. 706 of 706 done.
- **Study B (broader filter).** A different keyword pattern (vary, etag, CDN, dedup, stale, session store, keyed, tenant words, TTL, LRU). 931 advisories match it and are in neither the scan candidates nor P. A seeded sample of 150 was read. 150 of 150 done.
- **Extended set E** = scan K/S (122) + recall-sample K/S (12) + census K/S (37) = **171**. Study B finds would be reported separately (there were none).

## Headline numbers

| Item | Result |
|---|---|
| Census (Study A) | 706 read: K 28, S 9, U 11, N 658. **K/S = 37 (5.2%, Wilson 3.8 to 7.1%)**. 12 of the 37 are marked borderline. |
| Population P fully read | 856 read in total (706 + 150): **49 K/S (5.7%)**. |
| Earlier recall estimate vs this count | The recall check estimated about 68 missed (8.0%, 4.6 to 13.5%). The count is 49, inside that interval, on the low side. |
| Filter recall, by this count | 122 of 171 K/S found by the original scan = **71%** (estimate was 64%, 51 to 76%). Only for advisories that mention caching in the way P does. |
| Study B | **m_B = 0 of 150.** Share in Q at most about 2.5% (upper 95%), at most about 23 of 931. No rate is claimed (m_B < 3). |
| Extended set E | 171 K/S in 141 packages. Leak 112, poison 59. S = 34. |
| Unclear (U) | Census 11 of 706 (1.6%). Study B 0 of 150. |

## Written expectations against outcome

| # | Expectation (probability) | Outcome | Verdict |
|---|---|---|---|
| 1 | Census K/S between 38 and 80 (70%) | 37 | **MISS (by one)** |
| 2 | E has at least 170 advisories (75%) | 171 | hit (by one) |
| 3 | Header remains the most common omitted input in E (55%) | header 54, next user 35 | hit |
| 4 | PyPI share of packages in E at most 25% (80%) | 17.0% (24 of 141) | hit |
| 5 | At least 3 non-PyPI ecosystems with 5+ packages in E (70%) | 5 (npm 35, Go 29, Packagist 25, Maven 12, NuGet 8) | hit |
| 6 | S share of census finds above the scan's 21/122 = 17% (70%) | 9 of 37 = 24% | hit |
| 7 | Study B finds at least one K/S (60%) | 0 | **MISS** |
| 8 | m_B at most 3 (70%) | 0 | hit |
| 9 | U at most 10% in both studies (70%) | 1.6% and 0% | hit |
| 10 | Scan rule 3 holds on E without borderline (70%) | holds (2023: 9, 2024: 9, 2025: 14) | hit |

8 of 10 hit, 2 missed. Expectations 1 and 2 are both decided by a single advisory, so they say little about calibration either way.

## Scan rules re-tested on E (rules from the scan plan)

| Rule | E (171) | E without borderline (134) | Scan only (122) |
|---|---|---|---|
| 1. PyPI at least 30% of packages | no (17%) | no (19%) | no (20%) |
| 2. Ecosystems with at least 10 packages | npm, Go, Packagist, PyPI, Maven | npm, Packagist, PyPI, Go | npm, PyPI, Go, Packagist |
| 3. Recurs in 2023, 2024, 2025 (5+ each) | yes | yes | yes |
| 4. Top three omitted inputs | header, user, other | header, user, argument | header, user, argument |
| 5. At least 40 advisories and 20 packages | yes | yes | yes |

Rule 4 is the one that moves: in E the third place is "other" (27) just ahead of "argument" (25). Without borderline cases it is "argument". Treat the third place as unsettled. Header first and user second hold in all three.

The scan's rule 1 ("Python-relevant") still fails. Most of the pattern is outside PyPI.

## What this shows and does not show

- Reading all of P, the cache-keyword filter missed 49 K/S advisories, fewer than the earlier sample estimated. The scan's 122 is still a floor, now about 29% short on the best available count (122 of 171), not 36%.
- The second filter (Study B) found nothing in 150. At 95% the share in that pool is at most about 2.5%. That does not show the pool is empty. It shows it is small. A pool of 931 with a rate under 2.5% could still hold a few.
- The extended set is the scan plus what P holds. It is not a census of all advisories. Advisories that describe the bug without any cache word are not covered by either study.
- The omitted-input and kind (leak/poison) tables are from one labeller. 12 census finds, and 37 of the 171 in E, are marked borderline. The "without borderline" column is the sensitivity check.
- The label rules (kept fixed throughout) put delimiter-key collisions, invalidation and staleness, unbounded growth, browser caches and shared connection or socket handlers in N. Someone who counts those as in-class would get a different total. The three Study B items marked as collision-convention (5324, 6hmw, xxvh) are the ones where that choice could matter; even if all three counted as finds, m_B would be 3, which would still be a small number, not a measured rate.
- No independent re-score has been done. The reviewer sample for the scan is still parked.

## Files

- `tables_ext.md`, `ks_extended.csv` (171 rows: id, source, published, ecosystem, package, label, kind, omitted, note).
- `census_labels.csv` (706), `census_candidates.csv`; `broadb_labels.csv` (150), `broadb_candidates.csv`, `broadb_population.csv`. To re-run `tabulate_ext.py`, put the census files in a folder as `labels.csv` and `candidates.csv`, the Study B files likewise, and pass those folders.
- `RUN_HASHES_before_reading.sha256`.
- The advisory table used is the same file as `advisory-scan/results/advisories.csv` (sha256 `cb3a8590b06f13512f15243e87fe8610f99dde44a92a0f4a4cd199fc707aaf95`) and is not copied again.

## Note on earlier releases

The published scan (25708309) and recall check (25712628) are unchanged. A dated note pointing to this result will be added in the scan folder.
