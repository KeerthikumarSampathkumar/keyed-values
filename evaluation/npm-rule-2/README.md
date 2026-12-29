# npm rule 2: a hold-out test of a cross-function static rule

Pre-registered. Read `PLAN.md` first (sha256 in `PLAN.sha256`), then `RULE2.md`.

Question: does a rule that follows the cache key and the request reads through helper functions find, in the right place and naming the right input, the omission in npm cache-key advisories published after the rule was frozen?

Status (2026-12-29): the rule, scripts and tests are frozen (`SCRIPTS.sha256`). The test window is advisories published 2027-02-01 to 2027-07-31; the run is on or after 2027-08-15. Nothing has been run on the test set.

## Files
| File | What it is |
|---|---|
| `PLAN.md`, `PLAN.sha256` | the plan, committed first |
| `RULE2.md` | rule R2 and its known limits |
| `r2.js` | R2 |
| `run_cases2.js` | downloads vulnerable and fixed versions and runs R2 over the whole package |
| `build_window.py` | candidate list for the publication window (uses the scan's frozen filter) |
| `tabulate_npm2.py` | measures and the usability bar |
| `run_tests2.js`, `run_tests_py.py`, `TESTS_OUTPUT.txt` | acceptance tests on made-up data |
| `DEV_RUN_DESCRIPTIVE.md` | R2 on the development cases (not a result) |
| `package.json` | typescript 5.9.3 and semver 7.8.6, as in the first study |

## Running the tests
```
cd evaluation/npm-static-rule && npm install
cd ../npm-rule-2 && npm install
sha256sum -c SCRIPTS.sha256
node run_tests2.js
python3 -I run_tests_py.py
```

## Running the study (from 2027-08-15)
1. Pin `github/advisory-database` at a commit on or after 2027-08-15 and write the commit down.
2. `python3 ../advisory-scan/stage0_snapshot.py DB OUT --expect-commit SHA --since 2027-02-01`
3. `python3 build_window.py DB OUT/advisories.csv OUT 2027-02-01 2027-07-31`, hash `OUT/candidates.csv`, then read and label every candidate (K, S, N, U) by the scan's rules.
4. Write the K and S npm advisories as a CSV in the format of `../advisory-scan/results/ks_advisories.csv`, build cases with `node ../npm-static-rule/stage1_cases.js KS_CSV DB CASES_CSV`.
5. `node run_cases2.js CASES_CSV WORK OUT2` and, for the baseline, `node ../npm-static-rule/run_cases.js CASES_CSV WORK OUT1`.
6. Judge right place and naming, one line each, in `judgements.csv` in each output folder. Then `python3 -I tabulate_npm2.py OUT2 OUT1 TABLES`.
