# Addendum 1 to PLAN.md (advisory scan)

Written 25 December 2026 (IST), **before any script was run on the real snapshot and before any advisory was searched or read**. PLAN.md (sha256 `9ace37c4…`) is unchanged.

1. **A character class in the plan's scope pattern.** The plan writes `cache[ -_]?key`. In a regular expression `[ -_]` is a range (characters from space to underscore), not the three characters space, hyphen and underscore that I meant. The script implements the pattern **literally as written in the plan**, so it also matches `cache/key`, `cache.key`, `cache:key` and similar. This only makes the filter slightly broader than intended. It is tested in `run_tests.py` and not changed.
2. **Population and fields.** `published` of 2022-01-01 or later (the date part is compared as text). Records with a `withdrawn` field are excluded and counted. A package is identified as `ecosystem:name`. A record naming several ecosystems counts once in each ecosystem's denominator. Distinct packages in the denominators are counted per ecosystem and year.
3. **Candidate (a)** means the exact string `CWE-524` is in `database_specific.cwe_ids`.
4. **Reading.** `stage2_show.py` prints the read-set candidates in id order in batches of 25: id, date, packages, CWE list, summary, and the first 1,500 characters of the details. No other page is opened. Labels go in `labels.csv` (`id,label,kind,omitted,note`), written by me, never changed after the tables are produced.
5. **Reviewer sample.** 20 ids from the read set, seeded with 20261225 over the id-sorted list, published without my labels; the answers are kept in a separate key file.
6. **Tests.** `run_tests.py` builds made-up advisories (including 450 synthetic ones to test the 400 read cap and its seeded choice) and checks 35 behaviours. Result: all pass (the first run of the three main scripts passed 33 of 33; two checks for `stage2_show.py` were added before hashing and pass).
7. Nothing here changes a rule, decision threshold or expectation of the plan.
