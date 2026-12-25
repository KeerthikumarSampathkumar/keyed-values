# Results: JavaScript key-omission scan (plan v1.0)

Run 2026-12-25 (UTC) from a fresh clone of `KeerthikumarSampathkumar/keyed-values`, after the plan (`aaf38ae`) and the scripts (`c3bd3ea`) were committed and their hashes verified. Written by the researcher with AI assistance (Claude, Anthropic). The AI wrote the scripts, ran them and read the code; one researcher plus one AI, with no independent re-score.

## Headline

**0 confirmed findings. 0 call sites qualified for a witness test. The usability bar (4 qualifying sites) was not met, so the conclusion is: not practical at this sample size.** Only 8 of the 5,000 packages (0.16%) declare one of the 11 memoizers as a dependency, far fewer than expected, and none of those uses a first-argument-keyed memoizer in a way that could leave an input out of its key.

## Stage 0: which memoizers key on the first argument only (default form)

| Library | Version | Class |
|---|---|---|
| lodash.memoize | 4.1.2 | **first_arg_only** |
| mem | 9.0.2 | **first_arg_only** |
| p-memoize | 9.0.0 | **first_arg_only** |
| memoizee | 0.4.18 | all_args |
| fast-memoize | 2.5.2 | all_args |
| @formatjs/fast-memoize | 3.1.8 | all_args |
| nano-memoize | 3.0.16 | all_args |
| moize | 6.1.7 | all_args |
| memoize-one | 7.0.0 | all_args |
| memoizerific | 1.11.3 | all_args |
| micro-memoize | 5.2.4 | probe_error (my adapter; see Addendum 2) |

## Stage 1: metadata screen

- List: npm-high-impact `lib/top.js`, commit `caacc114`, hash verified. Ranks 1 to 5,000: 5,000 fetched, 0 not found, 0 failed.
- **Candidates: 8 (0.16%).** `@formatjs/fast-memoize` 4 (intl-localematcher, intl-messageformat, ecma402-abstract, use-intl), `memoize-one` 3 (react-native, react-select, react-native-web), `lodash.memoize` 1 (ts-jest). None for `mem`, `p-memoize` or the others.

## Stage 2: call sites (pre-registered script)

8 packages scanned, 22 call sites: `custom_key` 5, `all_args_default` 8, `single_param` 2, `unresolved` 7, **`default_multiparam` 0**. Two packages had no site: `ts-jest` (a detector gap; see below) and `react-native` (170 of 656 files did not parse, so the result there is unreliable).

## Stage 3: qualification (by reading the code)

The 5 `custom_key` sites, the only ones that could qualify:

| Package | Site | What the key is | Parameter left out and read in the body? |
|---|---|---|---|
| @formatjs/intl-localematcher | `canonicalize`, `maximal` | the single parameter `tag` | no, only one parameter |
| @formatjs/intl-localematcher | `findMatchingDistance(desired, supported)` | `args[0]|args[1]` | no, both are in the key |
| use-intl (development build) | `serializer: JSON.stringify` | all arguments | no |
| use-intl (production build) | `serializer: JSON.stringify` | all arguments | no |

No site passes R2. **0 qualified; 0 harnesses written; no `W`, `D`, `N`, `U` or `B` outcomes exist.**

## Sensitivity run (written after the result; Addendum 2)

With a detector that also reads TypeScript-compiled imports, `ts-jest` shows 10 sites, all wrapping TypeScript compiler functions (for example `this._ts.sys.readFile`) with `lodash.memoize`. All are `unresolved`: the wrapped functions are not readable in the same file, so none can qualify under R1. Total sites 32. Conclusion unchanged. `react-native` still has 170 unparsed files.

## Expectations against outcome

| Written expectation | Outcome |
|---|---|
| Stage 0: at least 3 of 11 are first_arg_only (85%) | **Met**: exactly 3 |
| Stage 0: all 11 probe without error (50%) | **Missed**: 1 probe error (adapter) |
| Stage 1: 100 to 400 candidates (55%) | **Missed**: 8 (the "fewer than 50", 15% outcome) |
| Stage 2: at most 15 default_multiparam sites (65%) | Met: 0 (the "none at all", 20% outcome, also happened) |
| Stage 3: at least 1 site qualifies (60%) | **Missed**: 0 |
| Stage 3: at least 4 qualify, the usability bar (15%) | **Not met** |
| Stage 4: at least one W (15%) or B (8%) | Not reached: nothing to test |

## What this shows

- Among the 5,000 most used npm packages, **direct dependence on a dedicated memoizer is rare** (8 packages), and the few that do use one either key on all arguments or use a key that includes every parameter the function reads.
- The default behaviour does differ between libraries: `lodash.memoize`, `mem` and `p-memoize` key on the first argument only; seven others keyed on all arguments in the probe, and an eighth, `micro-memoize`, did so in a supplementary check after its adapter error.

## What it does not show

- It does not show that JavaScript key-omission bugs do not exist. The design reaches only packages that **declare** a dedicated memoizer as a dependency. It does not reach hand-made caches, `lodash`/`underscore` `memoize`, memoizers bundled into a package's own build (common for popular tools), or code outside the top 5,000.
- 22 call sites in 8 packages is too small a sample for any rate.
- The detector missed one form (TypeScript-compiled imports) and could not parse part of `react-native`. A better detector would find somewhat more sites but would not change the 0.16% order of magnitude.
- It tests the rule, not the Keyed Values library, and not Java.
- One researcher plus one AI selected, ran and classified everything. No independent re-score.

## Files

`results_stage0_probe.jsonl`, `results_stage1_log.jsonl` (all 5,000 packages, one line each), `results_stage1_candidates.jsonl`, `results_stage2_sites.jsonl`, `results_stage2_packages.jsonl`, `results_sens_stage2_sites.jsonl`, `results_sens_stage2_packages.jsonl`, `results_summaries.json`, `stage2_callsites_sensitivity.js`, `PLAN_ADDENDUM2.md`. Hashes are in `RESULTS.sha256`.
