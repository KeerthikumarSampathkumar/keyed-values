# evaluation/open-cases: scripts

Plan: `PLAN.md` (frozen by `PLAN.sha256`) and `PLAN_ADDENDUM1.md`. Written by Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic): the AI wrote and ran the scripts and read the cases; the researcher directs, sends anything to anyone, and publishes.

Run order (Part A)
1. `python3 stage0_snapshot.py DB_DIR` fetches the pinned advisory-database commit (shallow).
2. `python3 a_status.py ../advisory-extension/results/ks_extended.csv DB_DIR status.csv --cache registry_cache.json` (npm and PyPI registries only).
3. `python3 a_tabulate.py status.csv tables.md`.
4. Part B: hand reading of each `OPEN_LATEST` pair; reproduction scripts per case, hashed before they are run (addendum 1).

`run_tests.py` checks the scripts on made-up data (no real lookup); last output in `TESTS_OUTPUT.txt`. Needs Python 3.9+ and `packaging`.
