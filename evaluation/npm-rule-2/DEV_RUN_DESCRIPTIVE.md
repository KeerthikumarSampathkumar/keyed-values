# Development run of R2 (descriptive; not a result)

2026-12-29, after `RULE2.md` was written and before the freeze. R2 (unchanged afterwards) was run on the 71 eligible cases (46 advisories) of the first npm study (`../npm-static-rule/results/cases_final.csv`). These advisories were already read and used to design R2, so nothing here is a measure of R2. It only shows that the code runs on real packages and how noisy it is.

| | R2 | R1 (first study) |
|---|---|---|
| Eligible cases | 71 (same cases) | 71 |
| Advisories with a flag in a changed file of the vulnerable version | 31 of 46 | 26 of 46 |
| Advisories hit by R2 and not by R1 / by R1 and not by R2 | 5 / 0 | |
| Flags in changed files of the vulnerable version | 2,770 (1,625 local, 1,145 caller) | |
| Median noise flags per package (flags in unchanged files) | 0 | 0 |
| Largest mean noise per package | 254 | 91.5 |

Reading: R2 flags more, mostly through the `caller` rule, and is noisier on large bundled packages. Whether the extra flags are in the right place and name the omitted input is exactly what the hold-out test measures; it was not judged here. The run took about 45 minutes on two CPU cores for 142 package versions and used 5.5 GB of downloaded packages.
