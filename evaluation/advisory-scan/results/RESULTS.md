# Advisory scan: results

Study: how often do published security advisories describe a cached value that depended on something its cache key left out? Plan: `PLAN.md` (sha256 starts `9ace37c4`), addendum `PLAN_ADDENDUM1.md`, scripts `SCRIPTS.sha256`. Run date 2026-12-25 from the committed copies, on `github/advisory-database` commit `df91aad44a430352511d51e3ffd36889f47f3d86`.

Authors: Keerthikumar Sampathkumar (selected the question, owns the decisions) with Claude (an AI assistant made by Anthropic) which wrote the plan, scripts and tests, ran the filter, and read and labelled the advisories. The labels are one researcher's plus one AI's judgement. No independent person has re-scored them yet.

## 1. Funnel

| Step | Count |
|---|---|
| Reviewed (github-reviewed) advisories in the pinned snapshot | 31,898 + 1,220 withdrawn + 5,759 published before 2022 |
| Used (published 2022-01-01 or later, withdrawn excluded) | 31,898 |
| Candidates by the frozen filter | 367 (rule a only 10, rule b only 321, both 36) |
| Read by hand | 367 (all, since 367 < the 400 cap) |
| Labelled K (a key left out an input) | 101 |
| Labelled S (a private response made storable in a shared cache) | 21 |
| Labelled N (not this class) | 234 |
| Labelled U (unclear, one-line advisories) | 11 (3.0%) |
| **K or S** | **122 advisories, 100 distinct packages** |

Of the 122: 85 leaks (one user's or tenant's content shown to another), 37 poisonings (an attacker's content served to others). 

## 2. Where they are

Distinct packages with a K or S advisory, by ecosystem: npm 31, PyPI 20, Go 18, Packagist 16, Maven 8, NuGet 5, crates.io 1, RubyGems 1. PyPI is 20% of the packages.

By year (K or S advisories): 2022: 12, 2023: 5, 2024: 9, 2025: 15, 2026: 81. Per 1,000 advisories reviewed that year: 1.39, 1.53, 2.54, 4.2, 6.3.

Input the key omitted (most common first): request header 47, user 22, function argument 15, other 12, tenant 11, query string 11, role 3, unknown 1.

## 3. Decision rules from the plan

1. Python tool relevant only if PyPI >= 30% of K or S packages: **No** (20%).
2. A static rule is worth planning for an ecosystem with >= 10 K or S packages: **Yes for npm, PyPI, Go, Packagist.**
3. Recurring if each of 2023, 2024, 2025 has >= 5 K or S advisories: **Yes** (5, 9, 15), but 2023 is exactly at the bar (see section 5).
4. Top three omitted inputs: **header, user, argument.**
5. Dataset worth releasing if >= 40 K or S from >= 20 packages: **Yes** (122 from 100).
6. "No strong demand signal": **Not triggered.**

## 4. Written expectations against outcome

| # | Expectation (probability I wrote) | Outcome |
|---|---|---|
| 1 | 150 to 1000 candidates (70%) | 367. Hit. |
| 2 | K or S >= 40 (70%) | 122. Hit. |
| 3 | PyPI < 30% of K or S packages (80%) | 20%. Hit. |
| 4 | At least one non-PyPI ecosystem with >= 10 packages (60%) | Three of them. Hit. |
| 5 | Three or more such ecosystems (20%) | npm, Go, Packagist: three. **The unlikely case happened; my 20% was too low.** |
| 6 | Recurring in 2023, 2024, 2025 (60%) | Yes, 5/9/15. Hit, narrowly. |
| 7 | Top omitted input is user, tenant or role (55%) | Header was first (47), user second (22). **Miss.** The 35% outcome (header or query) happened. |
| 8 | Unclear (U) <= 25% (60%) | 3.0%. Hit, by a wide margin (one-line advisories were rarer than I feared). |
| 9 | 2026 K or S per 1,000 lower than the 2022 to 2025 average (55%) | 6.3 against about 2.4. **Miss.** 2026 is the highest year. |

Six of the nine expectations came out as I put them most likely (1, 2, 3, 4, 6, 8). Three did not: 5 (the 20% case happened), 7 and 9 (the less likely outcome happened).

## 5. Limits and sensitivity

- **Labels are judgement.** 20 of the 122 K or S labels are flagged "borderline" in the note column. Without them: 102 advisories, 83 packages (npm 26, PyPI 17, Go 16, Packagist 14, Maven 3, NuGet 5). Rules 1, 2 and 5 hold unchanged. **Rule 3 fails** (2023 drops to 4 advisories) and the second and third most common omitted inputs swap (user and argument tie at 14). So the "recurring" finding is fragile; the ecosystem and size findings are not.
- **Advisory text only.** I did not check any code. An advisory can name a cache key problem that the fix commit does not match.
- **Floor counts.** The filter needs the words cache, memoize or similar; advisories that describe the bug without them were not found. Real totals are higher, not lower.
- **Collisions are out of class.** 16 hash, serialisation or delimiter collisions were labelled N by convention (the key was built, but badly). Counting them would add to the total and push header and argument higher.
- **2026 is a large share (81 of 122).** The database also grew in 2026 (see `denominators.csv`), and I cannot tell whether the rise is real, a reporting change (for example automated scanners now filing advisories) or both. Rate per 1,000 rose too, so growth alone does not explain it, but I did not test the cause.
- **Labelling time.** Candidates were hashed before reading (`RUN_HASHES_before_reading.sha256`). Labels were assigned afterwards, over several sittings. One id in `labels.csv` was mistyped while saving (`2jfx` for `2jfj`); the id was corrected after the tables run showed one unlabelled candidate, with the label unchanged. The tables were then regenerated.
- One researcher plus one AI. No second reader yet. `reviewer_sample.csv` holds 20 advisory ids for an independent person to label with the plan's definitions; `reviewer_answer_key.csv` holds my labels for those 20 and should not be shown to that person first.

## 6. What this shows and does not show

It shows that, in published advisories from 2022 on, "a cache key left something out" is a recurring bug class in at least 100 packages, mostly in npm, Go, PHP and Python, and mostly about request headers and per-user data, not about the function arguments a Python memoize decorator sees. It does not show how many unreported cases exist, how many of these a static rule would have caught, or that any tool of mine would have prevented them.

## 7. What it means for the next step (one researcher's reading)

The demand signal is in web response and HTTP caching (header, user, tenant, query), across four ecosystems, not in Python function caching. The Python tool as built covers the smaller part of the class. The most defensible next steps are a released, labelled dataset of these advisories (rule 5 met) and, separately and only after a new pre-registered plan, a narrow static-rule experiment for one ecosystem. Neither is started.
