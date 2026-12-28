# Advisory recall check: how many matching advisories did the frozen filter miss?

Status: plan, written 2026-12-28 before any sampling or reading. Folder: `evaluation/advisory-recall/`.
Author: Keerthikumar Sampathkumar, independent researcher, with the assistance of Claude (Anthropic). The author directs and publishes; Claude writes the scripts, reads the advisories and assigns the labels.

## 1. Why
The advisory scan (DOI 10.5281/zenodo.25708309) found 122 key-omission or shared-cache advisories (labels K or S) among 367 filter candidates, and stated that all counts are floors because the filter needs cache words plus scope words. This study measures how far below the truth that floor may be, so the claim "floor" gets a number.

## 2. What it can and cannot show
It estimates, from a random sample, how many K or S advisories sit among advisories that mention caching but were NOT candidates (cache pattern matched, scope pattern did not, CWE-524 absent). It cannot see advisories that never mention caching in their text (they cannot be labelled K or S from text), nor advisories outside the pinned snapshot. One researcher plus one AI labels; no second rater. The same AI that read the main set reads this one and knows the main labels; this is a known bias, stated.

## 3. Sourcing (mechanical)
Same pinned snapshot: `github/advisory-database` commit `df91aad44a430352511d51e3ffd36889f47f3d86`, the 31,898 advisories of `advisories.csv` (sha256 `cb3a8590b06f13512f15243e87fe8610f99dde44a92a0f4a4cd199fc707aaf95`). Population P = advisories that are not in `candidates.csv` and whose lowercased summary + newline + details match the cache pattern of the scan (`\bcach(e|ed|es|ing)\b|memoiz`). Measured while planning, before any sampling: |P| = 856.
Sample: sort P by id, take `random.Random(20261228).sample(P, 150)`, then sort by id. All 150 are read. No other advisory is read in this study.

## 4. Reading and labels
Identical to PLAN.md section 6 of the advisory scan: summary, first 1,500 characters of details, CWE list, package; labels K, S, N, U; for K and S the kind and omitted input; the same conventions (hash or serialisation collisions are N; staleness is N; notes mark borderline). Labels are made once and not changed after the table is produced.

## 5. Outputs
With m = number of K or S in the sample (n = 150, N = 856): estimated missed K or S in P = m x 856 / 150, with a 95% Wilson interval on m/150 scaled by 856. Estimated recall of the filter = 122 / (122 + estimated missed), with the interval carried through. Also: counts of N and U, and the omitted input and kind of the K and S found.

## 6. Decision rules (fixed now)
1. If estimated recall is 70 percent or more (point estimate), the filter is called adequate and the scan's "floor" wording stays as it is.
2. If estimated recall is below 70 but at least 50 percent, the scan's totals are called "a floor that may be about 1.5 to 2 times higher", and the dataset README gets a dated note.
3. If estimated recall is below 50 percent, the scan's totals are called a poor floor, and the dataset note says so; any follow-up study must use a broader filter.
4. If m is 0, the result is stated as "none found in 150; upper 95 percent limit about 2.4 percent of P (about 21 advisories)" and rule 1 applies.
Whatever the result, nothing from the scan's published files is changed; a dated addendum and a new Zenodo version carry the note.

## 7. Written expectations (my estimates, not data)
- At least one K or S in the sample: about 90%.
- m is 10 or fewer (7 percent of the sample): about 70%.
- Estimated recall 70 percent or more: about 60%.
- Estimated recall below 50 percent: about 15%.
- Among K and S found, header is the most common omitted input: about 50%.
- U is 15 percent or less of the sample: about 70%.

## 8. Conduct
Public data only; no testing of any system. No maintainer is contacted. Plan, scripts and tests are hashed and committed before the run; changes go in dated addenda that say whether they were written before or after a result. The study is reported even if the result is uninteresting.

## 9. Already seen before writing this plan
The main scan's results and labels; the population size 856 (counted once to size the sample). No advisory in P was read.
