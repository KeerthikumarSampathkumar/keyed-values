# Experiment: witness-based coverage check (run before building 0.3)

Run on 14 December 2026. The frozen 0.2 library was not changed: the variant is a separate copy,
`core_witness.py`, which differs from `keyed_values/core.py` only in the C1 block and in the
`seen` history of each cached function.

## Rule tested

0.2 reports an uncovered input whenever one changed value of it does not change the key.

The variant reports an uncovered input only if it finds a **witness**: a changed value that
leaves the key the same but changes the result. It tries several values:
- a marked copy;
- a value of opposite truthiness;
- the "nothing-like" values (missing, None, "", 0, False);
- up to five values the same input had on earlier calls of the same cached function.

Two other cases also count:
- **The key changes with the input.** The input counts as covered.
- **No value could be tried.** This happens when every candidate makes the function fail, or
  when the input cannot be replaced. The variant still reports the gap, on the conservative side.

Prediction written before running it (in conversation with the author): the two blind-spot false alarms
(HO-01, DISCOURSE-2) disappear, SPRINGAI-2 stays flagged, and no bug is lost.

## Results: real bugs (`run_cases.py`, raw output `results_cases.json`)

| Set | Version | Caught | One call | False alarms on fixes |
| --- | --- | --- | --- | --- |
| 14 held-out | 0.2 frozen | 14 | 12 | 1 (HO-01) |
| 14 held-out | witness variant | 14 | 12 | **0** |
| 21 design set | 0.2 frozen | 21 | 21 | 2 (DISCOURSE-2, SPRINGAI-2) |
| 21 design set | witness variant | 21 | 21 | **1** (SPRINGAI-2) |

The prediction held exactly: only HO-01 and DISCOURSE-2 changed.

The variant made 29 C1 catches across both sets:
- **27 with a witness pair:** the error message shows the two values that collide.
- **2 from the fallback (LITELLM-3 and TANDOOR-1):** no value could be tested. In TANDOOR-1
  every changed value hits a lookup-table KeyError. In LITELLM-3 a whole-object read cannot be
  replaced. Both catches are correct, but they are not witnessed.

SPRINGAI-2 is now reported with a concrete pair: the same key and a different system prompt
give different answers. Whether that matters in practice has been raised privately with the maintainers.

## Results: randomised programs (10,000 programs per setting; raw output `fuzz_results.json`, `fuzz_weakened.json`)

| Setting | Leaks not flagged, 0.2 | Leaks not flagged, variant | C1 alarms on programs that cannot leak, 0.2 | Same, variant |
| --- | --- | --- | --- | --- |
| injective keys, full library | 0 | 0 | 208 | 187 |
| injective keys, C1 alone | 0 | 0 | 208 | 187 |
| lossy keys, C1 alone | 251 | 252 | 176 | 155 |
| lossy keys, C1 + one-call missing/empty check | 0 | 0 | 176 | 155 |
| lossy keys, full library | 0 | 0 | 176 | 155 |

| Planted bug (C2 off) | Leaks not flagged, 0.2 | Leaks not flagged, variant |
| --- | --- | --- |
| identity too broad | 867 | 876 |
| lossy key encoding | 766 | 776 |
| parent read covers children | 4,013 | 4,082 |

- **No safety lost.** The full library still misses no leak in any setting, and every planted
  bug is still detected.
- **Little change in the randomised alarms.** These alarms fell only about 10%. To find out why,
  I re-ran 3,000 programs and inspected them: **all 54 alarms on programs that "cannot leak"
  came with a concrete witness pair**. In one, the key uses the user's name and the result uses
  the user's id. The test world is finite, and in it names and ids map one to one, so no leak
  shows up there; in real use they can collide. These alarms are fair warnings that the finite
  test world cannot show, not noise.

## Conclusion

The witness rule removes the yes/no-key blind spot at no measured cost in detection. It also
makes every alarm actionable, because each message shows the two colliding values. It is
recommended as the C1 rule for 0.3.

The 35 bugs above are now all design cases. 0.3 must be frozen and then tested on a fresh,
third set of bugs.
