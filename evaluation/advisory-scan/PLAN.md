# Where are cache-key omission bugs reported? A pre-registered scan of the GitHub Advisory Database (2022 to 2026)

Written 25 December 2026 (IST), before any advisory text was searched or read. Frozen by hash (`PLAN.sha256`) and committed to a public repository before the scripts run. Never edited after hashing; changes go in numbered addenda that say whether they were written before or after a result was seen.
Author: Keerthikumar Sampathkumar, independent researcher, with the assistance of Claude (Anthropic). The author directs and publishes; Claude writes the scripts, reads the advisories and assigns the labels.

## 1. Why this study

The three earlier scans (PyPI, npm, Flask projects) found that the pattern Keyed Values can check (a cache key that leaves out an input) is almost absent from the real code it can reach. Yet advisories about this bug keep appearing, including in Go and TypeScript, where the Python tool does not work. This study asks where the reported bugs are, so the next step (a different tool, a static rule, a dataset, or stopping) is chosen from data and not from my guess.

## 2. Questions

1. **How many** fixed, GitHub-reviewed advisories describe a cache-key omission or a private response stored in a shared cache, per year, 2022 to 2026?
2. **In which ecosystems** (npm, Go, PyPI, Maven, others), counting distinct packages?
3. **What did the key leave out?** (tenant, user, role/authorization, header or host, query or parameter, locale, other argument, unknown.)
4. **Is the Python runtime tool where the demand is?** (decision rules, section 7.)

## 3. What this can and cannot show

It sees only bugs that someone reported as a security advisory, GitHub reviewed, with the text available in the advisory. It misses bugs fixed silently, bugs filed only as ordinary issues, and bugs whose advisory text does not mention the cache. All counts are floors for "reported", not rates of the bug in software. The labels come from advisory text alone (no fix commit is opened); one researcher plus one AI assigns them and there is no second rater. Nothing here says anything about whether a tool finds these bugs.

## 4. Sourcing (mechanical)

**Snapshot.** `github.com/github/advisory-database`, commit `df91aad44a430352511d51e3ffd36889f47f3d86` (committed 2026-12-25T12:37:02Z), directory `advisories/github-reviewed/` only (the unreviewed directory has no reliable package data and is not used). The script checks out exactly this commit and refuses to run on any other.

**Population.** Every JSON file there with `published` dated 2022-01-01 or later and not later than the snapshot. Withdrawn advisories (a `withdrawn` field present) are excluded and counted. Directory file counts seen while checking feasibility (before this plan): 2022: 8,756; 2023: 3,376; 2024: 3,682; 2025: 3,692; 2026: 13,612.

**Denominators (mechanical).** For every ecosystem and year: the number of reviewed advisories and distinct packages.

## 5. Stage 1: the frozen filter

For each advisory, the text is `summary` + newline + `details`, lowercase. An advisory is a **candidate** if EITHER:

- **(a)** `database_specific.cwe_ids` contains `CWE-524`, OR
- **(b)** the text matches the cache pattern AND the scope pattern, where
  - cache pattern: `\bcach(e|ed|es|ing)\b|memoiz`
  - scope pattern (any of): `cache[ -_]?key|key (does not|doesn't|did not|didn't|omit|omits|omitted|ignore|ignores|ignored|lack|lacks|lacked|missing|without)|(does not|doesn't|did not|didn't|fail|fails|failed|failing) to (include|vary|account|consider|differentiate)|\bvary\b|shared cache|cache poison|cache deception|(other|another|different) (user|users|tenant|tenants|account|accounts|role|roles)|cross[- ](tenant|user|account)|collid|collision|served (from|out of) (the )?cache|(another|other|different) (user|tenant)'s`

The patterns are fixed in `stage1_filter.py` and are not changed after the first run. Candidates found by (a) are always read.

**Read cap.** If there are more than 400 candidates, all (a) candidates are read, plus candidates from (b) chosen by a seeded shuffle (seed `20261225`, Python `random.Random`, candidates sorted by advisory id first) until 400 are read. The unread (b) candidates are counted. Sample counts are reported as such, with the fraction read; distinct-package counts come from the read set only.

## 6. Stage 2: the hand read and labels

For each read candidate I read the summary, the first 1,500 characters of the details, the CWE list and the package. I do not open fix commits or other pages. One label from this fixed list:

- **K** key omission: a value was cached under a key (or cache scope) that left out an input the value depends on, so a lookup in another context could get it. Includes web cache poisoning through an input the key excludes.
- **S** shared/private: a private or per-user response was marked or stored as shareable (for example a wrong cache-control or a shared cache), with no key described.
- **N** not this class: staleness or invalidation only, timing side channel, denial of service, cache configuration unrelated to scope, browser history or disk cache, or the cache is incidental.
- **U** unclear from the advisory text.

For K and S, tags: **leak** (data of one context served to another) or **poison** (attacker input stored and served to others); and **omitted input**: `tenant`, `user`, `role`, `header` (including host, cookie, accept, vary), `query` (parameter, URL, path), `locale`, `argument` (a function argument), `other`, or `unknown`. Ecosystem and package come from the record, not from me.

Labels are made once; none is changed after the tables are produced. A file of 20 randomly chosen decisions (seeded) is published without my labels so that an independent reader can re-score them (same arrangement as in the other studies).

## 7. Decision rules (fixed now)

Let **KS** be the read advisories labelled K or S. Counts are of distinct packages.

1. **Python tool still relevant** only if PyPI holds at least 30 percent of KS packages. Below that, the Python runtime tool is not where the reported bugs are.
2. **A static rule or checklist for ecosystem E is worth planning** if E has at least 10 KS packages.
3. **Recurring** if each of 2023, 2024 and 2025 has at least 5 KS advisories.
4. **Targets for rules:** the three most common omitted inputs among KS are reported as the first targets.
5. **Dataset worth releasing** if KS has at least 40 advisories from at least 20 packages (the earlier corpus had 52 from 39 under a different filter and window; no claim of equality is made, and I cannot read that record's list from my environment).
6. If none of 1, 2 and 5 holds, the conclusion is "no strong demand signal in reviewed advisories", reported as the result.

## 8. Written expectations (my estimates, not data)

- At least 150 and at most 1,000 candidates: about 70%.
- KS has at least 40 advisories: about 70%.
- PyPI holds less than 30 percent of KS packages (rule 1 fails): about 80%.
- At least one ecosystem other than PyPI has at least 10 KS packages: about 60%.
- At least 3 ecosystems have at least 10 KS packages: about 20%.
- Recurring (rule 3): about 60%.
- The most common omitted input is `user`, `tenant` or `role`: about 55%; `header` or `query`: about 35%; other: 10%.
- The share of U (unclear) among read candidates is 25 percent or less: about 60%.
- The 2026 share of KS advisories per 1,000 reviewed advisories is lower than the 2022 to 2025 average (because the 2026 volume is much larger): about 55%.

## 9. Conduct and disclosure

- Public data only; nothing is run or tested; no maintainer or reporter is contacted.
- The released dataset contains advisory ids, the mechanical fields and my labels with a short note of my own words, not advisory text.
- One researcher plus one AI; no independent re-score yet; no peer review.
- **Already seen before this plan:** the directory counts per year (above); the structure of one 2026 record (field names); web-search results in this session mentioning advisories about a Directus cache key (GHSA-2mh4-2jfx-3h7r), a Go Fiber cache middleware default key, and a litellm semantic cache; the earlier collection of 21 cases and the 52-advisory corpus (counts only). **No keyword search, filter or tabulation has been run on the snapshot.**

## 10. Order of work

1. This plan is hashed and committed. 2. Scripts (`stage0_snapshot.py`, `stage1_filter.py`, `stage3_tabulate.py`) and `run_tests.py` on made-up advisories are written, tested, hashed and committed. 3. Run from the committed copies; candidates file hashed. 4. The hand read, in batches, labels saved to `labels.csv`. 5. Tables and results with expectations against outcome, including misses; packaging and Zenodo (new Dataset).
