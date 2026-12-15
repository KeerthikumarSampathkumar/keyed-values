# Real-bug results for Keyed Values 0.3

Run on 14 December 2026 with `python3 evaluation/real-bugs/evaluate_v03.py`. Raw output is in
`results_v03.json`.

Order of work:
1. 0.3 was frozen (`FROZEN_v03.sha256`).
2. The method and pass bar for a third set were written and hashed (`THIRD_SET_METHOD.md`, `.sha256`).
3. Ten projects not used before were searched by that rule.
4. Every judged candidate was recorded and hashed (`third_set.json`).
5. The cases were converted and hashed (`cases_third.py`).
6. Scoring was done last.

The scorer refuses to run if any of these files has changed.

## What changed in 0.3

0.3 raises a coverage alarm only when it can show a **witness**: two values of an input that give
the same cache key but different results. It tries several values: a marked copy, the opposite
truthiness, the "nothing-like" values, and values the input had on earlier calls.

If no value can be tested, it still reports the input. This is the conservative side, used for
example when every changed value makes the function fail. The rule was tested as an experiment
before 0.3 was built (`experiments/witness/EXPERIMENT.md`). The 0.3 core is byte-identical to that
experiment's copy, so the experiment's 10,000-program results are 0.3's
(`results/fuzz_results_v03.json`, `results/fuzz_weakened_v03.json`).

## Third set: 10 new bugs from 5 projects never used before

The 10 commits are in Superset, Mastodon, Outline, Ghost and n8n. All 10 were checked in each
project's own git history: each exists, and its title and date match.

| | Caught | From one call | Pair only | Missed | False alarms on the 10 fixes |
| --- | --- | --- | --- | --- | --- |
| **0.3 (frozen)** | **10** | **9** | 1 | 0 | **1** |
| 0.2 (frozen) | 10 | 9 | 1 | 0 | 1 |
| Identity-word rule | 2 | | | | 0 |
| All-arguments rule | 0 | | | | 0 |

| Pass-bar condition (written before the set was chosen) | Needed | 0.3 | Met |
| --- | --- | --- | --- |
| Caught | ≥ 8 of 10 | 10 | yes |
| False alarms on fixes | ≤ 1 | 1 | yes |
| More than the better pattern rule | > 2 | 10 | yes |
| No earlier bug lost compared with 0.2 | none lost | none lost | yes |
| Kill (< 6 caught, or not better than the rules) | | | not triggered |

**Verdict: 0.3 passes the third set.**

## The two results that need explaining

- **TS-03 (Superset): false alarm on the fix.** The fixed key uses the username, which identifies
  the user one to one, while the converted computation reads the user id from a small lookup
  table. Every changed id fails that lookup, so 0.3 cannot test the input and reports it on the
  conservative side. The alarm carries no witness pair. It comes from the fallback rule combined
  with a narrow conversion, not from the fixed Superset code.
- **TS-09 (n8n): caught only with two calls.** The bug is a key that normalizes `SHA256:` and an
  empty fingerprint to the same value. 0.3 searches for witnesses only on inputs whose first
  changed value leaves the key unchanged. Here the first changed value does change the key, so
  the input counts as covered, and the collision shows only when a second call sends the other
  value. 0.2 behaves the same. **Candidate change for 0.4:** run the witness search on covered
  inputs too, at the cost of more re-runs. It must be tested on fresh bugs.

## Earlier sets (all design cases now)

| Set | 0.3 caught (one call) | 0.3 false alarms on fixes | 0.2 false alarms |
| --- | --- | --- | --- |
| 14 held-out | 14 (12) | **0** | 1 |
| 21 original | 21 (21) | **1** (SPRINGAI-2, raised privately with the maintainers) | 2 |

## All 45 real bugs together

0.3 caught 45 of 45: 42 from one ordinary call, 3 needing a pair of calls. It raised 2 false
alarms on the 45 fixed versions. One of them (SPRINGAI-2) is under private discussion with the
maintainers. The better pattern rule caught 17 of 45 (10 + 5 + 2).

## Limits

- **Same author.** The same author (with Claude) selected and converted all 45 bugs, including
  the third set. The selection rule, the pass bar and the conversions were each fixed before
  scoring, but an independent conversion of a sample is still the most important missing check.
- **Possible bias toward easy conversions.** A conversion can make a bug easier to see than in
  the original code, for example TS-04's modelled object address.
- **Few candidates.** Only 10 bugs met the rule in the 10 projects searched, fewer than the
  target of 15.
