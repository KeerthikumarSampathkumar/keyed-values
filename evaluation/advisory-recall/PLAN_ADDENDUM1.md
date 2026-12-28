# Addendum 1 to PLAN.md (advisory recall check)

Written 2026-12-28 after the plan was committed, before any sampling or reading. PLAN.md is not edited.

1. Plan section 6, rule 4 says the upper 95 percent limit for m = 0 is "about 2.4 percent of P (about 21 advisories)". The Wilson upper limit that `tabulate_recall.py` computes for 0 of 150 is 2.50 percent (about 21.4 advisories of 856). The script's value is the one used. The rules' thresholds are unchanged.
2. Reading uses the advisory scan's `stage2_show.py` unchanged (batches of 25; six batches for 150), pointed at the output folder of `sample_recall.py`, which holds `advisories.csv` (a copy), `candidates.csv` (the 150 sampled ids in the format that script reads) and `population.csv`.
3. `tabulate_recall.py` takes the main scan's K or S count as an argument, default 122.
4. Intervals are Wilson 95 percent intervals on the sample share, scaled by 856; the recall interval is carried through the same scaling. Sampling is without replacement from a finite population and no finite-population correction is applied, which makes the intervals slightly wider than necessary.
5. Tests (26 checks on made-up data) all pass; file hashes are in `SCRIPTS.sha256`.
