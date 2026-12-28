# Plan: advisory scan extension, a census of the cache-mentioning advisories and a second recall check

Written 2026-12-28 before any advisory outside the earlier samples was read for this study. Author: Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic), which drafted this plan, will write the scripts and read and label the advisories. Folder: `evaluation/advisory-extension/`. Follows the advisory scan (DOI 10.5281/zenodo.25708309) and its recall check (DOI 10.5281/zenodo.25712628).

## 1. Question
The scan's headline, 122 key-omission or shared-cache advisories, is a floor. The recall check estimated that its filter found about 64% (interval 51% to 76%) of the cases among advisories that mention caching. This study asks two things:
- **A (census).** Exactly how many such advisories are there among all advisories that mention caching? The recall check's population had 856 advisories and 150 are already labelled; this reads the other 706.
- **B (second recall check).** How many are there among advisories that do not use the caching words but use other cacheability or key terms (a broader pattern)? This is a sample.
It then recomputes the scan's tables on the extended set and says which of the scan's findings still hold.

## 2. Data (same snapshot)
`github/advisory-database` commit `df91aad44a430352511d51e3ffd36889f47f3d86`, `advisories/github-reviewed/`, published 2022-01-01 or later, withdrawn excluded: 31,898 advisories. Scan candidates: 367 (122 labelled K or S). Recall population P: 856 advisories not in the candidates whose lowercased summary and details match `\bcach(e|ed|es|ing)\b|memoiz`; 150 of P were read and labelled in the recall check (12 K or S).

## 3. Study A: census
Set A = P minus the 150 recall-sample ids (706 advisories). All 706 are read and labelled K, S, N or U with the scan's conventions (below). No sampling; the result is a count, not an estimate. Labels are written once; saved labels are never changed after the tables run.

## 4. Study B: broader-pattern sample
Pattern B (lowercased summary plus newline plus details):
`\bvary\b|\betag|\bcdn\b|content delivery|deduplicat|\bstale\b|session (store|storage)|\bkeyed\b|same key|another tenant|other tenants|cross-tenant|other users'|different users|\bttl\b|\blru\b`
Population Q = advisories that are not scan candidates, not in P and match B. At plan time its size was 931 (a count made while choosing the pattern; no text was read). Sample: sort Q by id, `random.Random(20261229).sample(Q, 150)`, sort. All 150 are read and labelled.
Outputs: m_B = K plus S in the sample; estimated count in Q = m_B x |Q| / 150 with a 95% Wilson interval for the share (not corrected for finite population). If m_B = 0: reported as "none found in 150; upper limit about 2.5% (about 23 advisories)". No rate is claimed from fewer than 3 cases. Advisories matching neither the caching words nor B are not examined and the report says so.

## 5. Labels (same conventions as the scan)
K when the text says or clearly implies the key or scope left out an input (including an unkeyed header, missing Vary, namespace, tenant or user left out). S when a private or per-user response is made storable in a shared cache (Cache-Control private ignored, Set-Cookie stored, Vary * cached, no-store missing). N for hash, serialisation, delimiter or lossy-decode collisions (note starts `collision:`), key injection, DNS cache poisoning, request smuggling with the cache only as impact, unbounded cache DoS, staleness or invalidation, client-side or browser caches, timing side channels, cache path traversal, malware that mentions cache-busting. U when the mechanism is not stated. Borderline cases are marked "borderline" in the note. Fields: label, kind (leak or poison), omitted input (header, user, argument, tenant, query, role, other, unknown).

## 6. Analysis on the extended set
Extended set E = scan K or S (122) plus recall-sample K or S (12) plus census K or S (Study A). Study B finds are reported separately, not added to E (they are a sample).
Recompute for E: by ecosystem, year, kind, omitted input; per package; the share of PyPI; the borderline sensitivity (E without borderline labels).
Re-test the scan's decision rules on E (same wording as the scan plan): rule 1 Python relevant is false; rule 2 static rules for npm, PyPI, Go, Packagist; rule 3 recurring over years (fails without borderline in the scan: say what happens now); rule 4 top three omitted inputs are header, user, argument; rule 5 dataset worth releasing; rule 6 no strong signal. State for each whether it holds unchanged, flips, or is borderline.

## 7. Written expectations (probabilities set now)
| Expectation | Probability |
|---|---|
| Census finds between 38 and 80 K or S (the recall check implies about 56) | 70% |
| E has at least 170 advisories | 75% |
| Header remains the most common omitted input in E | 55% |
| PyPI share of packages in E is 25% or less | 80% |
| At least 3 non-PyPI ecosystems with 5 or more packages each | 70% |
| S makes up a larger share of the census finds than of the scan's 122 (21 of 122, 17%) | 70% |
| Study B finds at least 1 K or S in 150 | 60% |
| m_B is 3 or fewer | 70% |
| U is 10% or less in both studies | 70% |
| Scan rule 3 (recurring over years) holds on E without borderline labels | 70% |

## 8. Stop rules and honesty
- Reading is done in batches of 25 with the scan's display script; labels are saved after each half batch. If a batch cannot be finished, the study is reported as partial with the exact count read, and no census total is claimed.
- A result that contradicts the scan (for example a different top omitted input) is reported as such, with the scan's published files left unchanged and a dated note added.
- Nothing about any package is sent to maintainers from this study; it labels published advisories only.

## 9. Already seen
I read 367 scan candidates and the 150-advisory recall sample (all labels known). I read no advisory of Set A or of Q. For choosing pattern B I looked at counts only for several candidate patterns on the non-candidate advisories (for example "vary" 53, "etag" 13, "cdn" 111, "stale" 140), not at any text. Pattern B was chosen from my general knowledge of cache-related vocabulary, which was shaped by the 134 advisories above.

## 10. Limits stated in advance
One researcher plus one AI chose, labelled and scored; the same AI that made the earlier labels, who knows them. No second rater. Advisory text only; no code. Borderline labels move the answers. Study B is a sample from a population that was chosen by a pattern; advisories that never use caching or B words stay unexamined. The extended set is still a floor.

## 11. Steps
1. This plan, hashed and committed by the researcher.
2. Scripts (population and sample, tabulation with combined labels, tests on made-up data), hashed and committed.
3. Run from the committed copies; hash the lists before reading.
4. Read and label (A: 706; B: 150). Tabulate. Results with expectations against outcome, misses included.
5. Zenodo (new upload, Dataset), then README, CITATION, profile updates, and a dated note in the scan folder.
