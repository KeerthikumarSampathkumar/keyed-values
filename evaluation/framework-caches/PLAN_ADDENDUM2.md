# Addendum 2 to PLAN.md

Written 2027-01-01 after the Stage A candidate list and decisions existed, and **before any package was installed, built into an app or probed**. It records one tool deviation, two clarifications, one finding about the sample size and what it forces, and a second sourcing round (Stage B) whose rules are fixed here, before that round has been run. Plan hash: 77cf608d44dead0229dd67440b2429f0f493a1723d595abafd1178a5e66bd606.

## 1. Deviation: README file name
`p0_candidates.py lists` reads `README.md`. The `awesome-nodejs` repository names it `readme.md`, so the committed script stopped there. The committed script was not changed. A copy named `README.md` was placed next to it in the working clone (content unchanged), and the script was re-run. No rule or result was involved.

## 2. Clarifications made while qualifying candidates (no probe had been run)
1. The quick-start may be in the README, in the repository's `docs/` folder when the README points there (Flask-Caching), or, for Rust crates, in the crate-level documentation in the source (salvo-cache). The plan said "in its README"; this reads it as where a developer would look first. It admits two packages the strict reading would have dropped, so the effect is disclosed: Flask-Caching and salvo-cache.
2. "Default key computed by the package itself" excludes caching tools where the user must declare the key parts before anything is cached (Hitbox: reason `key_not_computed_by_package`).
3. A client-side HTTP cache is excluded even when its crate name sounds server-side (`http-cache`). While reading its README I noticed a separate crate, `http-cache-tower-server`. It was not returned by any sourcing rule, so it is not in Stage A; it is listed in Stage B and flagged `found_by_reading`.

## 3. Stage A sourcing result and the driver
`p1_run.py` resolves list entries to registry packages with the committed `detect_manifest` and `fetch_registry`, and falls back to a `crates.io/crates/<name>` link in the list entry for workspace roots. It is a driver only. All 154 candidates (143 resolved packages plus 11 list entries that resolve to none) have a decision in `results/decisions.csv` (reason codes from the plan's fixed set). Repository commits used: `results/list_commits.txt`, `results/repo_commits.txt`.

**Seven packages qualify:** `apicache`, `cache-express`, `@irrelon/cache-express`, `route-cache` (npm); `Flask-Caching`, `fastapi-cache2` (PyPI); `salvo-cache` (crates.io). None appears in the gateway study's result files. The other 147 are excluded: 105 not HTTP response caches (mostly unrelated registry search hits), 13 stores, 13 not installable, 9 stale, 4 client-side HTTP caches, 2 ORM caches, 1 with no default key.

## 4. What the count forces, stated before any result
- Usability bar (plan section 7: at least 10 qualifying packages in at least 2 ecosystems): **Stage A fails it, whatever the probes show.** E1 (at least 15 qualifying) is a miss on Stage A. Stage A is therefore reported as underpowered: every outcome is shown, and there are no per-ecosystem rates (only npm has at least 3 packages) and no pooled share rates from fewer than 3 cases.
- E2 to E8 are still scored on Stage A as counts over 7 packages, with that caveat attached to each.
- The bar and E1 are never re-scored on a different set and then presented as passed: anything from Stage B is labelled as such.

## 5. Stage B: a second sourcing round, rules fixed now
Purpose: a larger, separately labelled sample. Nothing in Stage B changes a Stage A result, and Stage B was not run when this addendum was written.
- `p0b_stageB.py` (tested on made-up names in `run_tests_b.py`). npm search, size 25 each, registry order: "response cache middleware", "http cache middleware", "nestjs cache", "hono cache", "koa cache". crates.io, 25 each, sorted by downloads: "axum cache", "actix cache", "tower cache", "rocket cache", "warp cache". PyPI: from the full simple index, every name containing "cach" and one of flask, django, fastapi, starlette, sanic, aiohttp, tornado, pyramid, falcon, bottle, quart, litestar; drop packages with no release since 2021-01-01; take the 25 most recently released (ties by name). Plus `http-cache-tower-server` (found by reading).
- Same qualification rules, reason codes, decisions file and cap (40) as Stage A. Packages already decided in Stage A keep their Stage A decision and are not counted twice.
- The Stage B candidate list and decisions are committed before any probe of any package is run.
- Reporting: Stage A alone (pre-registered scoring), Stage B alone, and A plus B pooled (exploratory). The usability bar is applied to the pooled set as a second, labelled check; it does not change the Stage A verdict. E1 to E8 are scored on Stage A and shown again for the pooled set.
- Disclosure (plan section 8, addendum 1 section 6) applies to both stages.

## 6. Files
`p1_run.py`, `p0b_stageB.py`, `run_tests_b.py`, `TESTS_B_OUTPUT.txt`, this file (hashed in `SCRIPTS2.sha256`); `results/` with the candidate lists, raw registry responses, the README texts read, resolved, unresolved, decisions and qualified tables (hashed in `results/RESULTS_FILES.sha256`).
