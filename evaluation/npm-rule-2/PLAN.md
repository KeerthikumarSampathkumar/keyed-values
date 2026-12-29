# Plan: does a cross-function static rule find npm cache-key omissions on advisories it has never seen?

Written 2026-12-29, before any rule R2 exists and before any test advisory exists. Folder: `evaluation/npm-rule-2/` in `KeerthikumarSampathkumar/keyed-values`.
Authors: Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic). Claude writes the plan, rule, scripts and tests, runs them, and makes the judgements. The researcher sets the question and publishes. There is no second rater unless an independent reviewer joins (section 11).

## 1. Question
The first npm study (`evaluation/npm-static-rule/`, Zenodo 10.5281/zenodo.25719473) failed its usability bar: a function-local rule (R1) flagged cache code broadly but named the omitted input in 1 of 13 right-place cases. Its own results suggest a rule that follows the key and the request-derived reads through helper functions. Question: **does such a rule (R2) find, in the right place and naming the right input, the omission in fresh npm cache-key advisories that nobody (including its author) has seen when the rule is frozen?**

## 2. Why a future hold-out
The 51 npm advisories of the first study, and the 7 npm advisories added by the advisory extension, have all been read, and R1's flags and judgements on the 51 are known. A rule shaped by them and scored on them proves nothing. So those 58 are the **development set** (section 5) and are never a result. The **test set** is npm advisories published after R2 is frozen.

## 3. What was already seen (stated before the rule exists)
- All 51 advisories of the first npm study, their cases, R1's flags, the judgements and the noise sample.
- The 7 npm advisories from the extension that are not among the 51 (GHSA-224p, c59h, f3fg, hhq4, r4w5, rr4x, vc7v).
- The advisory-database snapshot `df91aad4` and the scan's labels up to that snapshot.
- Not seen: any npm advisory published on or after 2027-02-01.

## 4. Test set
- **Source:** `github/advisory-database`, directory `advisories/github-reviewed/`, ecosystem npm, `published` from **2027-02-01 to 2027-07-31** inclusive, withdrawn excluded. The database is pinned at a commit chosen on or after **2027-08-15** and recorded before reading.
- **Candidates:** the advisory scan's frozen candidate filter (`advisory-scan/PLAN.md`, hash in `PLAN.sha256`) plus the extension's cache pattern (`advisory-extension/PLAN.md`, set P regex). Every candidate is read and labelled K, S, N or U by the unchanged label rules of the scan. A K or S advisory with an npm package is a **test advisory**.
- **Cases and eligibility:** as in the first study: vulnerable and fixed versions from the advisory, downloaded with `npm pack`; ineligible if no fixed version, an empty diff, a vulnerable version missing from the registry, a failed download, or more than 30% of analysed files failing to parse.
- **Size rule:** at least 10 eligible test advisories are needed for a verdict on the bar. If the window yields fewer than 10, it is extended by three months at a time (to at most 2028-01-31) before anything is scored, and the extension is recorded in a dated addendum written before reading the new advisories. If it is still below 10, the result is reported as underpowered with the exact count, and no bar verdict is given.

## 5. Development set and the freeze
- Development may use the 58 advisories above and any code the researcher or Claude writes. R2's behaviour on them is **descriptive only** and is never reported as a result.
- **R2 is frozen before 2027-02-01.** Freezing means: `RULE2.md`, the scripts and their tests are committed to the public repo with sha256 files, and the commit is verified from a fresh clone. After the freeze nothing in them changes. A needed change goes in a dated addendum stating it came before or after a result.
- Guard: the script refuses to run the test set unless the frozen hashes match, as in the earlier studies.

## 6. What R2 is allowed to be (details go in `RULE2.md` at the freeze)
R2 extends R1 (`npm-static-rule/RULE.md`, unchanged and reused as the baseline) in these ways only:
1. A cache key built by a helper: follow calls that return the key or part of it, up to 3 call levels, within the package.
2. The cache lookup in a helper whose key is a parameter: the reads that count are those in the callers' own bodies, up to 3 call levels, resolved from static imports within the package.
3. Header and argument names are kept apart (`req.headers.get('a')` and `req.headers.get('b')` are different reads), fixing R1's known crudeness.
Not allowed: any dependence on advisory text, package names, or a list of known-vulnerable packages; any flag that needs a registry or network lookup at analysis time.

## 7. Measures (criteria fixed now, not after the run)
For each eligible test advisory, with V = last vulnerable version and F = first fixed version:
- **Hit:** R2 flags some function in a file changed between V and F.
- **Right place:** a flag in a function that contains a changed hunk, or a function that the changed code calls or is called from within the 3-level reach, **and** the changed code is part of the fix for the described bug (judged by reading the advisory and the diff, with a one-line reason recorded). This is written now so it cannot be tuned after seeing flags.
- **Names the omitted input:** among right-place flags, the flag's "missing reads" include a read of the kind the advisory says was left out (header, user or session, argument or body, tenant, query or params, role), judged from the advisory text.
- **Strong:** the flag count in that file is lower in F than in V.
- **Noise:** flags in functions of files not changed between V and F, counted per package; 20 sampled at random (seeded) and labelled not an omission, real, or cannot tell.
- **Baseline:** R1 (unchanged) run on the same cases with the same measures.

## 8. Usability bar (set before the run)
All three must hold, with at least 10 eligible test advisories:
1. Right place for at least 40% of eligible advisories, in at least 4 packages.
2. Names the omitted input in at least 50% of right-place hits.
3. Median noise flags per package at most 5.
And R2 must beat R1 on the number of advisories where the omitted input is named. If the bar fails, that is the result.

## 9. Written expectations (probabilities, before anything runs)
| Expectation | Probability |
|---|---|
| At least 10 eligible test advisories by the end of the first window (2027-07-31) | 60% |
| R2 hit rate at least 50% of eligible advisories | 60% |
| Right place at least 30% of eligible | 45% |
| Names the omitted input in at least 50% of right-place hits | 30% |
| R2 beats R1 on advisories naming the omitted input | 70% |
| At least one test advisory where R2 finds the place and R1 does not | 65% |
| Median noise per package at most 5 | 50% |
| Bar met in full | 15% |
| Most hand-labelled noise is "not an omission" | 80% |

## 10. Stop rules, disclosure and conduct
- If R2 is not frozen by 2027-01-31, the study is not run as planned. It is abandoned with a one-line note, or re-planned with a later window.
- Only advisory versions (V and F) are scanned. No current code of any project is analysed. If anything looks like a new vulnerability, it goes private to the maintainers first with a 90-day disclosure and a reproduction that does not use R2.
- Nothing goes to maintainers from this study otherwise. No rate is claimed from fewer than 3 cases. Only own or public material is used.

## 11. Limits stated in advance
One researcher plus one AI selects, labels and judges. The same AI writes the rule, so it may fit its own reading. The test set is small and depends on how many such advisories are published in six months. Advisories describe fixes that are findable by reading, so recall here says little about unreported bugs. Bundled and compiled packages (such as next) produce flags in nearly every changed file; their results are reported with and without them. An independent re-score of a random sample of the judgements is wanted and will be added as a separate dated addendum if a reviewer joins.

## 12. Timeline
- By 2027-01-31: freeze R2 (scripts, tests, `RULE2.md`, hashes), committed and verified.
- 2027-02-01 to 2027-07-31: the publication window. Nothing runs on the test set.
- On or after 2027-08-15: pin the database, build candidates, hash them, read and label, run R2 and R1, judge, report, publish.
