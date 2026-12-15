# Results

**Version 0.3 (14 December 2026):** on a third set of 10 new bugs from 5 projects never used
before, chosen after 0.3 was frozen, 0.3 caught 10 of 10 (9 from one call) with 1 false alarm on
the fixes, and passed the pre-written bar. Its randomised-test results are in
`results/fuzz_results_v03.json` (no leak went unflagged with the full library). See
[RESULTS_v03.md](evaluation/real-bugs/RESULTS_v03.md).

The figures below are for version 0.2, from the run of 14 December 2026. Raw output is in `results/`. The
real-bug studies are in [evaluation/real-bugs/RESULTS_v02.md](evaluation/real-bugs/RESULTS_v02.md)
(0.2, held-out set) and [evaluation/real-bugs/RESULTS.md](evaluation/real-bugs/RESULTS.md) (0.1).

## Unit tests (`tests/test_core.py`)

28/28 pass.

## Randomised soundness test (`tests/fuzz_soundness.py 10000`)

Random cached functions and keys over a world of 2,304 possible requests. A *leak* is a call where the cache returned a value different from what the function computes for that request. 'Can leak' is decided exhaustively over all 2,304 requests.

| Setting | Programs | Can leak | Leaked during run | Leaks not flagged | C1 flagged on first call | C1 alarms on programs that cannot leak |
| --- | --- | --- | --- | --- | --- | --- |
| injective keys, full library | 10,000 | 6,245 | 5,476 | **0** | 6,213 | 208 |
| injective keys, C1 alone | 10,000 | 6,245 | 5,476 | **0** | 6,213 | 208 |
| lossy keys, C1 alone | 10,000 | 6,937 | 5,884 | **251** | 6,269 | 176 |
| lossy keys, C1 + one-call missing/empty check | 10,000 | 6,937 | 5,884 | **0** | 6,269 | 176 |
| lossy keys, full library | 10,000 | 6,937 | 5,884 | **0** | 6,269 | 176 |

- With injective keys, C1 alone flags every leaking program, almost always on the first call (one ordinary test).
- With lossy keys (`value or ''`), C1 alone misses 251 leaks. That is more than 0.1's 27,
  because 0.2 no longer uses the value-in-key-text rule, which happened to catch some of these.
  The one-call missing/empty check catches all 251, so the full library still misses none.
- Compared with 0.1, C1 alarms on programs that cannot leak fell from 382 to 176 with lossy
  keys. With injective keys they stayed at 208.
- C1 alarms on programs that cannot leak come from branch conditions that never vary in this world, or keys that use `user.name` where only `.id` is treated as identifying.

## Planted bugs (`--weakened`, C2 switched off so C1's own failures show)

| Planted bug | Leaks not flagged |
| --- | --- |
| identity too broad (any field covers its siblings) | 867 |
| lossy key encoding (str-join, missing == empty) | 766 |
| parent read covers children | 4,013 |

Every planted bug produces unflagged leaks, so the test can see C1 failures.

## Real bugs

| Set | 0.2 caught (one call) | 0.2 false alarms on fixes | 0.1 false alarms | Best pattern rule |
| --- | --- | --- | --- | --- |
| 14 held-out bugs | 14 (12) | 1 | 1 | 5 caught |
| 21 design-set bugs | 21 (21) | 2 | 7 | 10 caught |

Against the pass bar written before scoring, 0.2 passes every condition on the held-out set but
misses one condition on the design set by one false alarm. See
[RESULTS_v02.md](evaluation/real-bugs/RESULTS_v02.md).
