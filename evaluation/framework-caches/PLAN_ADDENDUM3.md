# Addendum 3 to PLAN.md: Stage B sourcing and decisions

Written 2027-01-01, after the Stage B candidate list and decisions existed, and **before any package was installed, built into an app or probed**. Stage A (plan, addenda 1 and 2, candidate list and decisions) was committed and verified before Stage B was run (commits of 2027-01-01, 15:53 to 16:01 IST). Plan hash: 77cf608d44dead0229dd67440b2429f0f493a1723d595abafd1178a5e66bd606.

## 1. What was run
`p0b_stageB.py` from the committed copy, exactly as fixed in Addendum 2 section 5: 276 candidate rows (npm 125, crates.io 125, PyPI name filter 25, found-by-reading 1; 294 PyPI names matched the filter before the 25 newest-release cut). `p1_run_B.py` (declared here, a driver only: same resolution as `p1_run.py` for registry rows) resolved them. 31 were already decided in Stage A and keep that decision; 201 were new; 14 were excluded by the stale rule. Every one of the 201 has a decision in `results/stageB/decisions_B.csv`.

## 2. Result
Thirteen new packages qualify: npm `express-response-cache-middleware`, `http-cache-middleware`, `cacheable-response`, `@nestjs-kitchen/cache-manager`, `@sunxjs/http-cache`; PyPI `fastapi-cachex`, `fastapi-caching-route`, `fastapi-intelligent-cache`, `fastapi-cachekit`, `django-smart-cache-313`, `bottle-file-cache`; crates.io `axum-response-cache`, `http-cache-tower-server`. None appears in the gateway study's result files.
Pooled with Stage A: 20 packages (npm 9, PyPI 8, crates.io 3). Stage A alone stays at 7 and keeps the verdict in Addendum 2 section 4 (bar not met, E1 missed). The pooled set meets the bar's numbers (at least 10 packages in at least 2 ecosystems); that result is labelled exploratory everywhere it appears. Per-ecosystem rates are allowed only for ecosystems with at least 3 packages in the set being reported.

## 3. Things stated now so they cannot look like later choices
- `@nestjs/cache-manager` is excluded as `no_quickstart`: its README has an install line only and the interceptor example lives on docs.nestjs.com, which Addendum 2 section 2.1 does not count. It is among the most used of these packages, so this is a real gap in the sample; the fix would be a rule change, not a reclassification, and it is not made here.
- 151 of the 201 exclusions were decided from the registry description alone (the note says so). The README was read for the 50 others. A package whose description hides an HTTP response cache would be missed; this is a limit of the sample.
- Borderline keeps: `fastapi-cachekit` (function-result caching decorator shown on routes; kept for consistency with `fastapi-cache2`), `fastapi-caching-route` (README says proof of concept), `@sunxjs/http-cache` (its framework, a Bun server, is niche), `http-cache-tower-server` (found by reading, not by a query).
- `fastapi-cache-stable` is excluded as `duplicate`: a fork of `fastapi-cache2` with the same module, so not an independent case.

## 4. Next
Apps are built for all 20 qualifying packages from each package's own quick-start, versions pinned at the latest release on the run date and recorded, and probed with the committed harness. Disclosure rules (plan section 8, Addendum 1 section 6) apply to both stages. Files: `p1_run_B.py`, this file (`SCRIPTS3.sha256`); `results/stageB/` (`RESULTS_FILES_B.sha256`).
