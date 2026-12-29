# evaluation/django-cache-page: scripts

Plan: `PLAN.md` (frozen by `PLAN.sha256`), `PLAN_ADDENDUM1.md`. Written by Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic); the AI wrote and ran the scripts and judged, the researcher directs and publishes.

Part M (mechanism, made-up app)
- `mechanism.py`: 14 request-input reads, each in a plain and a declared (`vary_on_headers`/`vary_on_cookie`) version; runs in the current Python environment.
- `run_mechanism.py OUT_DIR`: builds one virtual environment per Django version (latest 4.2.x, latest 5.2.x, latest stable, each with the latest DRF that installs), runs `mechanism.py --all` in each, writes `mechanism_results.json` and `mechanism_table.md`. Needs `uv` and PyPI.

Part P (prevalence)
1. `git clone https://github.com/wsvincent/awesome-django` and `git checkout fac8466421af696b215cc321c392fc3477bc3ab7`; check `sha256sum README.md` equals `a4b4a757d0eb90d77fea4ce5709b9afddded82bda757d13a2388ab5c169631d4`.
2. `python3 p0_extract.py README.md excluded_already_examined.txt repos.csv`
3. `python3 p1_clone.py repos.csv clones clone_log.csv` (depth 1, timeout 300 s, 600 MB cap; copy of the earlier Flask-scan clone script)
4. `python3 p2_screen.py clones clone_log.csv screen.csv`
5. `python3 p3_sites.py clones screen.csv sites.csv`
6. Hand read of each cached view (classes U, C, N, X as in PLAN.md section 4), recorded in `views.csv`.

`run_tests.py` checks every script on made-up data (no listed project is touched). Last output: `TESTS_OUTPUT.txt`.
