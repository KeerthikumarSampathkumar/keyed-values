# Keyed Values 0.8.0 on 74 Flask projects from a pinned public list (fourth external test)

A pre-registered scan, 25 December 2026. Author: Keerthikumar Sampathkumar, independent researcher, with the assistance of Claude (Anthropic): Claude wrote the scripts, ran them and classified the results; the researcher directed and published. One researcher plus one AI, no independent re-score, no peer review.

**Result in one line:** the usability bar failed. Of 83 repositories on the pinned list, 74 were cloned; 4 projects have 7 real cache call sites; none leaves an argument out of its cache key; 0 qualified (the bar was 4), so the tool was never applied. No findings. The pre-set rule for a Flask-views release also said no (1 project, needed 3).

Read first: `RESULTS_flask_scan.md` (funnel, expectations against outcome including 4 misses, deviations, limits).

Order of events (hashes and commit times are in the GitHub repository `KeerthikumarSampathkumar/keyed-values`, folder `evaluation/flask-apps-scan/`): plan hashed and committed 17:46–17:47 IST; scripts and tests (24 checks on made-up repositories) committed 17:51; run; results committed 17:54–17:55.

Files: `PLAN.md`, `PLAN_ADDENDUM1.md` (plan and addendum; hashes in `PLAN.sha256`, `SCRIPTS.sha256`), `excluded_already_examined.txt`, `stage0_extract.py` to `stage3_sites.py`, `run_tests.py`, and the outputs `repos.csv`, `clone_log.csv`, `screen.csv`, `sites.csv`, `hand_read.csv` (checked by `RESULTS.sha256`).

Check: `sha256sum -c PLAN.sha256 SCRIPTS.sha256 EXCLUDED.sha256 RESULTS.sha256` in the folder holding the files. Software: Python 3 only (standard library). Third-party code was only read, never executed. Licence: CC BY 4.0.

Limits: the list is curated, extension-heavy and partly old; nothing is said about Flask projects in general. Not a test of whether the tool finds real bugs.
