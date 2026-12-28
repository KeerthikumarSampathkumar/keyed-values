# Can a simple static rule find the known npm cache-key omissions? Results

Plan `PLAN.md` (sha256 starts `b61ed138`), `PLAN_ADDENDUM1.md`, `RULE.md`, scripts: all committed 2026-12-28 before any run (scripts commit `2e7a92e`, 18:28 IST). The run used a fresh clone of that commit, rule R1 unchanged, TypeScript 5.9.3 as parser, 51 advisories from the advisory scan (pinned snapshot `df91aad4`). `PLAN_ADDENDUM2.md` was written after the run and before the judgements (it says what was looked at first).
Authors: Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic). Claude wrote the plan, rule, scripts and tests, ran them, and made the "right place" and noise judgements. There was no second rater.

## 1. Headline
**The usability bar failed.** R1 flagged some function in a changed file for 26 of 46 eligible advisories, but only 9 of those flags (3 packages: undici, next, hono) were in the code the fix actually changed for the described bug, and in only one of the 9 did the rule's "missing input" name the input the advisory says was left out. It points at cache code, not at the omission. None of 20 sampled noise flags looked like a real omission.

## 2. Funnel
| Step | Count |
|---|---|
| Advisories (npm, from the scan) | 51 |
| Cases (advisory, package, fixed version) | 80 |
| Ineligible cases | 9 (no fixed version 3, empty diff set 2, parse failures over 30%: 2, no vulnerable version on registry 1, download failed 1) |
| Eligible cases | 71 |
| Eligible advisories | 46 (30 packages in the scan; 26 packages among eligible cases) |

## 3. Measures (all advisories; without next in brackets)
| | All | Without next |
|---|---|---|
| Eligible advisories | 46 | 35 |
| Hit (R1 flags a function in a changed file of V) | 26 (57%) | 15 (43%) |
| Strong hit (that file has fewer flags in F) | 5 | 3 |
| Right place (judged) | 9 (20%) | 3 |
| Right place and strong | 2 | 0 |
| Packages with a hit / right place | 9 / 3 | 8 / 2 |
| Median noise flags per package | 0 | 0 |

Noise flags per package (descriptive, not the bar): median 0, mean 6.1, maximum 91.5 (next); 16 of 26 packages 0, 4 packages above 5 (next, ghost, n8n, hono). The median is low because most packages are small; next, ghost and n8n carry most of the noise.

Right place (9 advisories): undici 2jfj (Set-Cookie stored in shared cache), undici 4w7w (cross-origin redirect stored under original key), next 68g3 (fetch cache ignores body), next 3w37 (draft mode), next h694 (root params), next mfr8 (root params via unstable_cache), next vvgp (placeholder params), next gp8f (pages-router poisoning), hono p77w (Vary: Authorization). `judgements.csv` has a one-line reason for each of the 37 hit cases. For 24 hit cases the answer was "no", mostly because the changed lines inside a flagged function belonged to other changes in the same release, or the flags were only in bundles.
Mechanism match (descriptive): the rule's missing input named the advisory's omitted input in 1 of the 13 right-place cases (vvgp, `params`), partly in 1 (3w37, cookies). In the other 11 it flagged the right function for the wrong reason (for example response fields, not the omitted request input).

## 4. Usability bar (set before the run)
| Condition | Outcome |
|---|---|
| at least 8 right-place hits in at least 4 packages | **No**: 9 advisories, but 3 packages |
| at least 80% of right-place hits are strong | **No**: 2 of 9 (22%) |
| median noise flags per package 5 or fewer | Yes (0), but see the note above |
| **Bar met** | **No** |

## 5. Written expectations against outcome
| Expectation (probability) | Outcome |
|---|---|
| At least 35 of 51 advisories give an eligible case (70%) | 46. Hit. |
| At least one right-place hit (80%) | 9. Hit. |
| Any-hit rate 25% or more of eligible cases (45%) | 52% of cases, 57% of advisories. Hit, but "any hit" is cheap (see below). |
| 8 right-place hits in 4 packages (30%) | 9 in 3 packages. **Miss.** |
| Median noise 5 or fewer (40%) | 0. Hit, with the caveat above. |
| Bar met in full (15%) | No. As expected. |
| If hits: next more than 40% of them (50%) | 11 of 26 hit advisories (42%) and 6 of 9 right-place ones. Hit. |
| Most hand-labelled noise is "not an omission" (80%) | 16 of 20 not an omission, 4 cannot tell, 0 real. Hit. |
So the written probabilities were roughly right except that "any hit" was more common than I expected, because the rule fires on any function near cache code.

## 6. What the hits do and do not mean
- A hit is easy in this design. Bundled and compiled packages (next, ghost, openclaw) rewrite whole files each release, so almost any flag lands in a changed file. This is why "right place" was judged against the fix hunks, with a post-run criterion (`PLAN_ADDENDUM2.md`).
- The right-place hits found the function that stores or keys the cache, not the omitted input. Eight of the nine right-place advisories are in two packages (undici 2, next 6).
- The cases the rule cannot see (key built in a helper, read in another file, framework split) are most of the set: many eligible advisories had no flag in any changed function (for example the @angular/common, nuxt, directus, n8n and fast-jwt advisories show zero V flags in their changed files).
- Noise sample: 20 of the flags outside the changed files, labelled by me: 16 not an omission, 4 cannot tell, 0 real. A real omission may exist among the unsampled flags; the sample is too small to say how many.

## 7. Limits
One researcher plus one AI; the AI wrote the rule, chose the judging criterion after seeing the flags, and judged. The criterion for right place was set after the run (addendum 2). The case set is 51 advisories, next is a large share, and reported cases favour code that is findable by reading. Only vulnerable and fixed versions of known cases were scanned; this says nothing about how R1 behaves on current code. 142 of 85,781 analysed files did not parse or were too large (`file_status_failures.csv`).

## 8. What it means
A function-local rule like R1 is not a usable lead-finder for npm cache-key omissions: it flags cache code broadly and rarely the omission. A next step that still makes sense is a rule that follows the key through helpers (cross-function), or a much narrower rule for one pattern (for example `Vary` handling in HTTP cache middleware), each with its own new plan. This study does not test either.
