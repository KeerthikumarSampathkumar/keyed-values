# Plan: can a simple static rule find the known npm cache-key omissions?

Written 2026-12-28 before any package source was downloaded or read. Author: Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic), which drafted this plan and will write the scripts, run them and make the judgements below. Folder: `evaluation/npm-static-rule/`. Follows the advisory scan (DOI 10.5281/zenodo.25708309) and its recall check (DOI 10.5281/zenodo.25712628).

## 1. Question
The advisory scan found 51 advisories in 30 npm packages where a cached value depended on something its cache key left out. If one fixed, simple, syntactic rule is run over the vulnerable version of each package, how often does it point at the code that the fix later changed, and how much noise does it make?

This tests one rule on known cases. It is not a bug hunt: no current package version is scanned and nothing new is claimed about any package.

## 2. What the method can and cannot see
Can see: whether a function in published JavaScript reads a request-derived input that is missing from the key it uses for a cache lookup in the same function.
Cannot see: causes spread over several functions or files (frameworks like next, nuxt, hono often split key and read), inputs read in a callee, keys built by a helper, minified or bundled code, runtime behaviour. A miss therefore says little about the bug class; it says something about this rule. A hit shows the rule points at the right place, not that the code is vulnerable.

## 3. Cases (mechanical, no judgement)
- Source list: `evaluation/advisory-scan/results/ks_advisories.csv`, rows whose `ecosystems` is exactly `npm` (51 advisories, 30 packages; next 11, undici 6, hono 4, others 1 or 2).
- For each advisory, from the pinned advisory-database snapshot (`df91aad4…`), take every `fixed` event of the npm package. One case per (advisory, fixed version). Fixed version F = that event. Vulnerable version V = the highest version listed on the npm registry that is strictly lower than F by semver, is not a prerelease (unless F is one), and lies inside the advisory's affected range. If none exists, the case is ineligible (logged).
- Code = the published npm tarball of V and of F (not git).
- Diff set = files that differ between the V and F tarballs, keeping only `.js .mjs .cjs .jsx .ts .tsx`, not `.d.ts`, not under `test`, `tests`, `__tests__`, `docs`, `examples`, and not `*.min.js`. If the diff set is empty, ineligible (logged).
- A case is also ineligible if more than 30% of diff-set files fail to parse in V. Parse failures are logged by file.
- Every ineligible case is logged with its reason. Expectations are on eligible cases.

## 4. The rule (frozen)
One rule, called R1. Its exact text is committed as `RULE.md` and hashed together with the scripts and tests before any package is downloaded. Summary:
- Work per function (declaration, expression, arrow, method) in the parsed file.
- A cache lookup is a call `X.get(K)`, `X.has(K)`, `X.peek(K)`, `X.match(K)` or `X.set(K, …)`, or an index read `X[K]`, where the source text of X contains `cache`, `memo`, `lru` or `store` (case-insensitive).
- The key's inputs are the identifiers and member chains inside K, expanded through simple local assignments in the same function, one level deep, including template literals.
- Request-derived reads in the same function: member chains starting at `req`, `request`, `ctx`, `context`, `event`, or `c`, or containing `.headers`, `.query`, `.searchParams`, `.cookies`, `.params`, `.user`, `.session`, `.body`, plus `headers.get(…)`.
- R1 flags the function when it has a cache lookup and a request-derived read that is not among the key's inputs.
- Output per flag: file, function name, line, the key text, the missing read.
No second variant is tried after seeing results. A changed rule is a new study with a new plan.

## 5. Measures
Per eligible case:
1. **Hit**: R1 flags at least one function in a diff-set file of V.
2. **Strong hit**: a hit where that file has fewer flags in F than in V.
3. **Right place** (judgement by the AI after the run, advisory text and diff hunk in hand): the flagged function is the code the advisory describes or the fix changes. Only hits are judged. Each judgement gets a one-line reason in `judgements.csv`.
Per package (V of each case): **noise** = flags in files outside the diff set. A seeded sample of 20 noise flags (`random.Random(20261228)` over flags sorted by file and line) is hand-labelled "looks like a real omission", "not an omission" or "cannot tell".
Reported both with and without next (11 advisories would dominate otherwise), and per package (a package counts once, as hit if any of its cases hit).

## 6. Usability bar (set now)
R1 counts as a usable lead-finder for npm only if all hold:
- at least 8 right-place hits among eligible cases and in at least 4 distinct packages;
- at least 80% of right-place hits are strong hits;
- the median number of noise flags per package is 5 or fewer.
A failed bar is reported as failed. Nothing is tuned afterwards.

## 7. Written expectations (probabilities set before any run)
| Expectation | Probability |
|---|---|
| At least 35 of the 51 advisories give an eligible case | 70% |
| At least one right-place hit | 80% |
| Hit rate (any hit) 25% or more of eligible cases | 45% |
| At least 8 right-place hits and in 4 packages | 30% |
| Median noise flags per package 5 or fewer | 40% |
| Usability bar met in full | 15% |
| If there are hits, next accounts for more than 40% of them | 50% |
| Most hand-labelled noise flags are "not an omission" | 80% |

## 8. Stop rules
- If fewer than 20 cases are eligible, report the study as underpowered and stop; no rate is claimed.
- No rate is claimed from fewer than 3 cases in any subgroup.
- A package that cannot be downloaded from the npm registry is logged and skipped; nothing is fetched from other hosts.

## 9. Conduct
- Only public, already-published advisories and package versions are used. No current versions are scanned; no new vulnerability is claimed or reported. If a noise flag in a historical version looks like a real unreported problem, it is not reported from this study; it is noted and checked against the package's current version separately, with a reproduction that does not use my tool, and sent privately first.
- Scripts and tests are written and tested on made-up code only, hashed and committed before the run. Plan, rule and tests are never edited after hashing; clarifications go in dated addenda stating whether they were written before or after a result.
- The run uses the committed copies from a fresh clone.

## 10. Already seen (stated so it can be judged)
I read the text of all 51 advisories during the scan (summaries and descriptions, not code and not diffs), so I know the described mechanisms and which inputs were omitted (header most common). I have not read any package source, tarball or fix commit for these cases for this study. The rule was designed after knowing that headers and user data are the most common omitted inputs.

## 11. Limits stated in advance
One researcher plus one AI chose, wrote and judged; no independent second reader. The "right place" and noise labels are the AI's judgement. 51 advisories is a small set, next is a large share, and the cases are the ones that were reported, which favour cases that are findable by reading. The rule's name patterns (`cache`, `memo`, `lru`, `store`) were chosen with those cases' descriptions in mind.

## 12. Steps
1. This plan, hashed and committed by the researcher.
2. `RULE.md`, scripts and tests (made-up code only), hashed and committed.
3. Run from the committed copies; results with expectations against outcome, misses included.
4. Zenodo (new upload, Dataset), then README, CITATION and profile updates.
