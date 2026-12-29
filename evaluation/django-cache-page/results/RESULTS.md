# Results: Django `cache_page` (Part M mechanism, Part P prevalence)

Run 2026-12-29 from a fresh clone of `keyed-values` at commit `3b9e6ae` (scripts, tests and `PLAN_ADDENDUM1.md` committed 17:40 IST; plan committed 17:20 IST; hashes verified; tests pass). Authors: Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic): Claude wrote the scripts, ran them, read the code and judged; the researcher directs and publishes; no second rater. This builds nothing in `keyed_values/`.

## Part M: which reads does `cache_page` separate? (made-up app, locmem)
Versions resolved on the day: Django 4.2.30 (DRF 3.17.2), 5.2.20 (DRF 3.18.3), 6.1.4 (DRF 3.18.3). Outcome = `shared` (the second caller got the first caller's response), `separate`, `not cached`. "declared" = the same view with `vary_on_headers` / `vary_on_cookie` for that input placed inside `cache_page`.

| read | 4.2.30 | 5.2.20 | 6.1.4 | declared (all three) |
|---|---|---|---|---|
| `headers['Authorization']` | shared | separate | separate | separate |
| `META['HTTP_AUTHORIZATION']` | shared | separate | separate | separate |
| DRF `TokenAuthentication` (`request.user`) | shared | separate | separate | separate |
| `headers['X-Tenant']` | shared | shared | shared | separate |
| `META['HTTP_X_TENANT']` | shared | shared | shared | separate |
| `headers.get('Accept')` | shared | shared | shared | separate |
| `COOKIES['theme']`, no sessions | shared | shared | shared | separate |
| `request.session['k']` | shared | shared | shared | separate |
| `request.user`, session auth | shared | shared | shared | separate |
| `get_language()` with `LocaleMiddleware` | separate | separate | separate | separate |
| `GET['q']` | separate | separate | separate | separate |
| `get_host()` | separate | separate | separate | separate |
| HEAD then GET | separate | separate | separate | separate |
| POST | not cached | not cached | not cached | not cached |

Full table: `mechanism_table.md`; raw bodies and `Vary` headers: `mechanism_results.json`. What it shows: `cache_page` keys on URL (query, host, scheme), method and the active language, plus headers named in `Vary` at the moment the view's response is stored. Django 5.2 and later add `Vary: Authorization` for requests bearing that header. Anything else read from a header or cookie is shared unless the view declares it. The session and `request.user` cases are shared because `SessionMiddleware` adds `Vary: Cookie` after the view decorator has stored the response (this corrects section 2 of the plan; see addendum 1).

## Part P: prevalence in the pinned list
- README pinned at `fac8466` (file hash matches). Section "Projects": 30 distinct URLs, 3 not on GitHub (skipped), 27 distinct GitHub repositories, none excluded as already examined.
- Cloned (depth 1): 26 of 27. PostHog was over the 600 MB cap (1,163 MB), logged and counted as looked at, not read.
- Screen (`screen.csv`): 8 candidates among 26. Six use `cache_page` (Flagsmith, OpenContracts, venueless, pretalx, pretix, baserow). Two matched only `cache_control(`/`patch_cache_control` (zulip, revel-backend), which sets HTTP headers and stores nothing in Django's cache. No project uses Django's per-site cache middleware (the middleware-name matches in Flagsmith and baserow are their own classes).
- Sites: 46 lines in `sites.csv`. The hand read of every `cache_page` view is in `views.csv`: **19 cached views in 6 projects: 16 class C, 3 class N, 0 class U, 0 class X.** Every one of them serves public or anonymous content (robots.txt, sitemaps, CSS, translations, OpenAPI spec, public schedules) or declares its key input.
- Flagsmith's two SDK endpoints (flags and identities) read the `X-Environment-Key` header, which selects the environment and so the response. They use `vary_on_headers` written above `cache_page`. The cache is opt-in there (default 0 s, dummy backend) and documented as an option. I checked the stack on a made-up DRF copy (`order_vary_outside_cache_page_drf.py`): separate on all three versions, because DRF's `Response` is rendered after the decorators have run. I classed them C. Section "After the plan" below has the same stack with a plain response.
- Counts and intervals: 0 of 19 views are class U (Wilson 95% upper bound about 17%; views in one project are not independent); 0 of 6 projects with `cache_page` have a U view (upper bound about 39%). Neither is a rate claim for Django projects: the sample is 26 repositories, mostly products with public pages.
- Nothing was sent to anyone. No code was run against a live service.

## Written expectations against outcome
| Expectation (plan section 6) | Said | Outcome |
|---|---|---|
| `X-Tenant` through `headers` and `META` are `shared` in every version | 90% | **Hit** |
| `COOKIES['theme']` without sessions is `shared` in every version | 80% | **Hit** |
| `session['k']` and `request.user` (session auth) are `separate` | 90% | **Miss**: shared in all three versions |
| `get_language()` with `LocaleMiddleware` is `separate` | 80% | **Hit** |
| `headers.get('Accept')` is `shared` in every version | 75% | **Hit** |
| `Authorization` through `headers` and `META` agree in each version | 85% | **Hit** |
| DRF `TokenAuthentication`: `shared` on 4.2, `separate` on 5.2 and latest | 80% | **Hit** |
| At least 5 of the listed repositories are candidates | 55% | **Hit** (8 by the screen; 6 genuine `cache_page` users) |
| At least one `U` view in a real project | 35% | **Miss** (0) |
| At least 3 `U` views in at least 2 projects | 10% | **Miss** (0) |
| A confirmed cross-caller leak on a project's real code | 8% | **Miss** (none) |

7 of 11 hit, 4 missed. The first miss is the one that taught something (the session finding); the 6.1.4 column of that row had been seen in a smoke run before the scripts were frozen (addendum 1), the 4.2 and 5.2 columns had not.

## Usability bar and decision rule (plan section 8)
Part M half: met. Several reads that real views commonly make (session, `request.user`, custom headers, cookies) give `shared` in the latest Django. Part P half: **not met**: no `U` view in any project. The rule therefore says: documentation only, not a Django adapter. In particular, the plan's rule is about what real projects do, and the real projects read nothing user-specific under `cache_page` except where they declare it.

## After the plan: one exploratory check (not pre-registered)
While reading Flagsmith, I asked whether the position of `vary_on_headers` matters. Made-up copy `order_vary_outside_cache_page.py` (plain `HttpResponse`, class-based view, same two decorators as Flagsmith): with `vary_on_headers` above `cache_page` the second caller with a different header value got the first caller's response on 4.2.30, 5.2.20 and 6.1.4; with `vary_on_headers` below `cache_page` the responses were separate. The Vary header on the returned response is the same in both orders, so it can look correct while the stored key is not. With a DRF `Response` (rendered later) the order did not matter. This was run after Part M and during the hand read, so it is exploratory and the plan did not predict it. It suggests a more specific check than "which inputs were read": which `Vary` declarations were applied before the response was stored.

## Limits
One researcher plus one AI selected, read and judged; no second rater and no independent re-score. 26 repositories in one curated list, many products with a public side; a small, non-random sample. A made-up app with locmem; no CDN or proxy. Django behaviour is version-specific and the table is for the three versions on the day. I read the code and ran minimal copies; I did not run the projects' real views. A read that goes through helper code I did not follow could be missed. No peer review.
