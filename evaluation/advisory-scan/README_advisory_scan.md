# Advisory scan: cache-key omission in published security advisories

A pre-registered study. Question: how often do published security advisories describe a cached value that depended on something its cache key left out, and in which ecosystems?

Data: `github/advisory-database`, commit `df91aad44a430352511d51e3ffd36889f47f3d86`, folder `advisories/github-reviewed/`, advisories published 2022-01-01 or later, withdrawn excluded (31,898 used).

Result: 367 candidates by a frozen filter, all read by hand. 122 advisories (100 packages) labelled K (key left out an input) or S (private response made storable in a shared cache). PyPI is 20% of those packages; npm, Go and Packagist each have 10 or more. Most common omitted input: request header. Full tables, written expectations against outcome (three missed) and limits are in `RESULTS.md`.

Files
- `PLAN.md`, `PLAN.sha256`, `PLAN_ADDENDUM1.md`: the plan, hashed and committed before any run, and one clarification written before the run.
- `stage0_snapshot.py` to `stage3_tabulate.py`, `run_tests.py`, `SCRIPTS.sha256`: scripts and tests (tested on made-up data only).
- `advisories.csv`, `denominators.csv`, `candidates.csv`, `RUN_HASHES_before_reading.sha256`: run outputs, hashed before reading.
- `labels.csv`: my labels for all 367 candidates (label, kind, omitted input, note).
- `ks_advisories.csv`, `tables.md`, `RESULTS.md`, `RESULTS.md.sha256`: results.
- `reviewer_sample.csv`: 20 advisory ids for an independent person to label with the plan's definitions. My labels for these are held back until a reader has finished.

Limits: one researcher plus one AI selected, read and labelled; no independent re-score yet; advisory text only (no code checked); floor counts (the filter needs cache-related words); 20 K or S labels are borderline and the recurrence finding does not survive dropping them; the 2026 rise is untested for cause.

Authors: Keerthikumar Sampathkumar (ORCID 0009-0005-5615-015X), with Claude (Anthropic AI assistant), which wrote the plan, scripts and tests and did the reading and labelling. Repo: https://github.com/KeerthikumarSampathkumar/keyed-values (folder `evaluation/advisory-scan`).
