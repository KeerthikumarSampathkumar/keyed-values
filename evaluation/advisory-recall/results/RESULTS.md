# Advisory recall check: results

Plan: `PLAN.md` (sha256 starts `4eb22a1d`), `PLAN_ADDENDUM1.md`, scripts `SCRIPTS.sha256`; all committed 2026-12-28 before the run. Run 2026-12-28 from the committed copies on the same pinned snapshot as the advisory scan (`github/advisory-database` commit `df91aad44a430352511d51e3ffd36889f47f3d86`).
Authors: Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic), which wrote the plan, scripts and tests and read and labelled the advisories. The researcher chose the question and the decisions. No independent re-score. The same AI that labelled the main set labelled this one and knew the earlier labels.

## 1. What was done
Population: 856 advisories that mention caching but are not candidates of the main scan. Sample: 150 by a seeded draw (seed 20261228). All 150 read with the main scan's labels and conventions. The sample list was hashed before reading (`RUN_HASHES_before_reading.sha256`); labels were made afterwards.

## 2. Result
| | Count |
|---|---|
| Sample | 150 of 856 |
| K (key omission) | 8 |
| S (private response in shared cache) | 4 |
| N (not this class) | 134 |
| U (unclear) | 4 (2.7%) |
| **K or S found (m)** | **12** (8.0%; 95% Wilson interval 4.6% to 13.5%) |

Estimated K or S among the unread 856: **about 68** (interval 40 to 115). Added to the 122 found by the filter, the filter's estimated recall is **64%** (interval 51% to 76%).

Of the 12: 10 leaks, 2 poisonings. Omitted input: header 4, user 3, argument 2, other 2, role 1. Five of the 12 are labelled borderline in the notes.

## 3. Decision rule
Rule 2 applies (recall at least 50% but below 70%): **the main scan's totals are a floor that may be about 1.5 to 2 times higher** (point estimate: 122 + 68 = 190, about 1.6 times). The main scan's published files are unchanged; a dated note carries this.

## 4. Written expectations against outcome
| Expectation (my probability) | Outcome |
|---|---|
| At least one K or S in the sample (90%) | 12. Hit. |
| m is 10 or fewer (70%) | 12. **Miss.** |
| Estimated recall 70% or more (60%) | 64%. **Miss.** |
| Estimated recall below 50% (15%) | 64% (interval lower end 51%). Did not happen. |
| Header is the most common omitted input among those found (50%) | Yes, 4 of 12 (user 3). Hit, narrowly. |
| U is 15% or less (70%) | 2.7%. Hit. |

## 5. Sensitivity and what the misses look like
- **Borderline labels decide the rule.** Without the 5 borderline labels, m = 7, estimated missed about 40, recall about 75% (rule 1). Dropping the borderline labels from the main set as well (102 instead of 122) gives about 72%, also rule 1. With them included the answer is 64% (rule 2). So the verdict "floor, perhaps 1.5 to 2 times higher" holds only if borderline cases count.
- **The filter's gaps.** Two of the misses use wording the scope pattern did not cover (for example "a key that omits" instead of "key omits"; "cached ... variables"). Four of the 12 are cacheability cases (S): private headers marked public, Set-Cookie stored, a cached CSRF token, case-sensitive Cache-Control. The scope pattern had no terms for those, so S advisories look under-covered (4 found in the sample against 21 in the main set; about 23 missed S estimated from 4 cases, an unreliable number). K looks better covered (8 in the sample, about 46 estimated missed against 101 found). These per-kind figures rest on very few cases and are descriptive only.
- **Not covered:** advisories that never use a cache word; advisories outside the snapshot.

## 6. What it means
The advisory scan's counts are floors, and probably a clearly low one: plausibly 150 to 240 matching advisories instead of 122. The ranking found there (header first, then user; npm, Go, Packagist ahead of PyPI) is not tested by this sample, which has only 12 cases. A follow-up that wants a better count needs a broader filter (cacheability terms, "key that omits", "cached ... variables").

## 7. Limits
One researcher plus one AI; no second rater; advisory text only; 12 cases; five borderline labels; the reader knew the earlier labels.
