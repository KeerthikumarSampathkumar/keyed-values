# Addendum 4 to PLAN.md — written 2027-01-01 AFTER the probe runs and after seeing outcomes

_Paths such as `results/probes/` and `apps/` in this file and in PLAN_ADDENDUM4.md are relative to the folder `probe_run/`._

PLAN.md (sha256 77cf608d44dead0229dd67440b2429f0f493a1723d595abafd1178a5e66bd606) and Addenda 1–3 are unchanged. This addendum records how the probe stage was carried out and every choice made after outcomes were visible. Nothing here changes a scored rule; where a choice was made after seeing results it says so.

## 1. What was run
The 20 qualifying packages from `results/qualified.csv` and `results/stageB/qualified_B.csv`, each in a made-up app (`apps/`), started by the committed `serve_and_probe.py` using the committed `probe.py`, driven by `run_all_probes.sh` over `apps.tsv` (ports 4201 up, one package at a time). Tool versions: `results/toolchain.txt`. Installed package and framework versions: `results/versions_installed.csv` (all equal the pinned versions). All apps use the shared echo handler of Addendum 1 §3 (`apps/echo.js`, `apps/echo_py.py`) and the package's quick-start settings; the only additions are a route `/p/{id}`, a slash variant where the router allows it, and the request/response hooks needed by the app contract.

## 2. Build notes and deviations (disclosed)
- `salvo-cache` was tested at **2.0.0-rc.4** with sub-crates pinned `=2.0.0-rc.4`; the latest rc.5 needs rustc 1.100 and the workspace has rustc 1.97.0.
- `http-cache-tower-server` 0.2.8: `http-cache` pinned `=1.0.0-alpha.11` (with manager-moka); the handler sets `cache-control: max-age=60` as its quick-start does.
- `F03` 2.0.6: Nest 11, cache-manager 6, keyv 5 (its peer versions), CommonJS build.
- `@sunxjs/http-cache` 0.0.6 runs on Bun with `defineController` + `HttpModule.forRoot({middleware:[cache({ttl:60_000})]})`.
- `fastapi-cache2` needed `jinja2`, which it does not declare; installed.
- `F04`: the default key includes the repr of Request/Response arguments, so the app passes the request through a context variable and a middleware so the endpoint takes only the path parameter.
- `@nestjs/cache-manager` remains excluded (Addendum 3).

## 3. Run 1, run 2 and app edits made after seeing run-1 results
The probes were run twice. Run 1 is kept unchanged in `results/probes_run1/`. Before run 2 I changed the apps after seeing run-1 outcomes, for these reasons only:
1. **cacheable-response:** removed my explicit `ttl: 60000`. It was shorter than the package's default stale TTL (1 h), so every entry was immediately stale and a background refresh changed the hit id, which the harness read as "separate". Run 2 uses the package default. This moved 11 cells from separate to shared.
2. **trailing_slash ERR** (router returned 404 or redirect because the slash route did not exist): added explicit slash-variant routes to Flask-Caching (`strict_slashes=False`), fastapi-cache2, fastapi-cachex, fastapi-intelligent-cache, F04, fastapi-caching-route (stacked decorator), bottle-file-cache (route list), axum-response-cache and http-cache-tower-server (extra route). Nine cells changed from ERR.
3. **@sunxjs/http-cache:** adding the slash variant caused a route-collision startup error (the framework treats `/p/:id/` as the same route), so the run-1 app was restored and only this package re-probed; outcomes identical to run 1 and its slash cell stays ERR.
Run 2 is the scored run. The full list of changed cells is in RESULTS.md §7.

## 4. Measurement limits found
HEAD is unmeasurable for route-cache (no hit id replayed: ERR); sunxjs slash is ERR; Django smart cache bypasses anonymous callers by default, so all probes read "not cached" (its non-default `vary_on_user=False` was not tested). Hit ids fall back to the response body where no `X-Hit-Id` header is replayed.

## 5. Documentation reading (interpretation chosen after seeing outcomes)
- **Text corpus:** README plus docs files (.md/.rst/.mdx/.txt under `docs/`) and crate/rust docs; for monorepos only files whose path names the package. Four PyPI packages (fastapi-intelligent-cache, F04, fastapi-caching-route, django-smart-cache-313) have no repository recorded, so only the registry README was read. `@sunxjs/http-cache`: registry README only.
- **Mapping (fixed after outcomes were visible):** a package's docs count as covering Authorization, Cookie and X-Tenant if they state the default key, or say the input is ignored/varied, or show a per-user, per-session or custom-header example of adding something to the key. The plan's wording ("documented if the paragraph says the cache shares, ignores or varies on that input, or tells the user how to add it") was read this way. `doc_check.py` only found candidate paragraphs; the judgement is mine (with the AI's first pass) and is in `results/doc_judgement.csv` with a reason per package.
- **Sensitivity:** under the strict alternative (docs must name that input) 17 of 20 packages would have an undocumented shared input, and E4 flips from miss to hit (30 of 33 pairs). Both are reported in RESULTS.md. The lenient reading is the one used for security-type IDs because it gives the smaller, less arguable set.
- A `dependsOn`-style option (invalidation) was judged not to be key guidance; NestJS examples using JWT/session wording that are unrelated to the cache key were judged not to be key guidance.

## 6. Security-type IDs and the public copy
Security-type = shared on Authorization, Cookie or X-Tenant and undocumented under §5: **four packages**, IDs F01–F04. The ID-to-package map, the four apps' sources and their application logs are private. The public copy was made with `redact.py` (which fails if a mapped name survives); the scripts in the public folder therefore contain IDs, not names, and `score_results.py` was additionally changed to take its results folder from `FC_RESULTS` (default `results`). Re-running it on the public copy reproduces the same scores, shown in `results/SCORE_OUTPUT.txt`. The other 16 packages are named because no security-type finding applies to them by the plan's rule.

## 7. Files added with this addendum
`apps/` (16 apps + shared echo), `apps.tsv`, `run_all_probes.sh`, `score_results.py`, `results/probes/` (run 2), `results/probes_run1/`, `results/doc_judgement.csv`, `results/versions_installed.csv`, `results/toolchain.txt`, `results/expectations_scored.json`, `results/SCORE_OUTPUT.txt`, `RESULTS.md`. The README excerpts used in the doc reading are not republished; `results/doc_candidates.csv` (matched README lines) is kept private for that reason.
