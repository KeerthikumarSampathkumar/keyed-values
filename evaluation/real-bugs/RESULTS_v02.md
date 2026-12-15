# Real-bug results for Keyed Values 0.2

Run on 14 December 2026 with `python3 evaluation/real-bugs/evaluate_v02.py`. Raw output is in
`results_v02.json`.

Order of work:
1. The 0.2 library was frozen first (`FROZEN_v02.sha256`).
2. The 14 held-out bugs were chosen by a written rule and frozen (`heldout.json`, `HELDOUT_METHOD.md`).
3. The cases were converted (`cases_heldout.py`).
4. Scoring was done last.

The scorer refuses to run if either frozen library has changed.

## What changed in 0.2

0.1 counted a key read only if the value read appeared in the key text. That rule caused 7
false alarms on fixed code, because those fixes hash, flag or transform an input before putting
it in the key. 0.2 asks a different question: **if this input had a different value, would the
key change?** It answers by running the key function again with only that input replaced.

0.2 also does three more things:
- **Checks plain values from one call.** It swaps "nothing-like" values (missing, None, "", 0,
  False) for one another. If the key stays the same but the result changes, it raises a
  consistency error after a single call.
- **Asks before alarming about a plain argument.** It alarms only if changing that argument
  changes the result.
- **Fixes a 0.1 bug.** 0.1 never recorded plain-value arguments.

## Held-out set: 14 bugs, new to this study

| | Caught | From one call | Pair only | Missed | False alarms on the 14 fixes |
| --- | --- | --- | --- | --- | --- |
| **0.2 (frozen)** | **14** | **12** | 2 | 0 | **1** |
| 0.1 (frozen) | 14 | 12 | 2 | 0 | 1 |
| 0.1-lenient (post hoc) | 14 | 11 | 3 | 0 | 0 |
| Identity-word rule | 5 | | | | 1 |
| All-arguments rule | 0 | | | | 0 |

How each 0.2 catch was made:
- **C1 coverage, one call (11):** HO-02, HO-03, HO-04, HO-05, HO-09, HO-10, HO-11, HO-12,
  HO-13, HO-14, and HO-01.
- **C3 private, one call (1):** HO-08, the Django session cookie.
- **Pair only (2):** HO-06 and HO-07, both key concatenation collisions. This was predicted
  while converting. No boundary-shift check was added, to avoid tuning to the held-out set.

The one false alarm is HO-01, the Discourse XHR header, and it was predicted while converting.
The fixed key reduces the header to the same yes/no test that the page renderer uses. Adding a
marker to the header value does not change that yes/no answer, so the re-run cannot see that
the key depends on the header.

**HO-07, the Django concatenation case.** The *fixed* version still encodes a missing header and
an empty header the same way. Django fixed that gap separately later; it is case DJANGO-2 of the
original set, which 0.2 catches from one call. Before scoring I predicted that 0.2 would flag
HO-07's fix for this gap. It did not, because the HO-07 scenarios never send a request where the
header is missing or empty. The prediction was wrong, and a test only sees inputs its calls
reach.

## Original 21 bugs (not independent: 0.2 was designed while looking at them)

| | Caught | From one call | Pair only | False alarms on the 21 fixes |
| --- | --- | --- | --- | --- |
| **0.2 (frozen)** | **21** | **21** | 0 | **2** |
| 0.1 (frozen) | 21 | 21 | 0 | 7 |
| 0.1-lenient (post hoc) | 21 | 19 | 2 | 1 |
| Either pattern rule | 10 | | | 6 |

0.2 now catches NUXT-2 and DJANGO-2 from a single call, using the synthesised missing-versus-empty
check. In 0.1-lenient these two needed a pair of calls.

The two remaining false alarms:
- **DISCOURSE-2.** This is the same blind spot as HO-01. The key stores
  `cookie == "1"`. On the call where the cookie is `"0"`, a marked value is still not `"1"`, so
  the key does not change and the read looks uncovered.
- **SPRINGAI-2.** The fixed key drops the system prompt while the cached answer still reads it.
  Under the method's strict definition this counts as a false alarm. Whether it matters in
  practice has been raised privately with the maintainers.

## Against the pass bar written before scoring

| Condition | Required | 0.2 | Met |
| --- | --- | --- | --- |
| Held-out caught from one call | ≥ 10 of 14 | 12 | yes |
| Held-out caught in total | ≥ 11 of 14 | 14 | yes |
| False alarms on held-out fixes | ≤ 2 | 1 | yes |
| Better than the better pattern rule | > 5 | 14 | yes |
| Original 21: no case lost compared with 0.1 | 21 | 21 | yes |
| Original 21: false alarms on fixes | ≤ 1 | 2 | **no** |
| Kill condition (< 8 of 14, or not better than the rules) | | | not triggered |

**Verdict: passes on the held-out set and is not killed, but misses one condition on the
original set by one false alarm.** This counts as a partial pass, not a clean one.

## What this does and does not show

- **Detection carried over to unseen bugs.** On 14 bugs from 6 projects, chosen by rule after
  the freeze, 0.2 caught all 14 (12 from one ordinary call). The best pattern rule caught 5.
- **The held-out set did not separate 0.1 from 0.2.** Both had 1 false alarm on it. The fixes
  in this set happen not to hash or transform key parts, and that was the cause of 0.1's false
  alarms. So 0.2's drop from 7 to 2 false alarms is shown only on the 21 bugs it was designed
  around.
- **One blind spot is now known.** Keys that reduce an input to a yes/no test, or to a
  category, before keying on it. One marked counterfactual value can stay in the same category.
  It caused 2 of the 3 false alarms across both sets. A candidate 0.3 rule is to try several
  values, including the values seen on other calls. It has not been scored, and must be tested
  on a fresh set.
- **Same author throughout.** One person (with Claude) collected, converted and scored every
  case. Code from Ruby, TypeScript and Java was re-expressed in Python. An independent
  conversion is still the most valuable next check.
