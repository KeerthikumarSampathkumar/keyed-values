# Plan: which request inputs does Django's `cache_page` key leave out, and do real projects read them?

Written 2026-12-29, before the mechanism script exists and before any project on the list below is cloned or read. Folder: `evaluation/django-cache-page/` in `KeerthikumarSampathkumar/keyed-values`. Frozen by hash (`PLAN.sha256`) and committed before anything is run. Never edited after hashing; changes go in numbered addenda that say whether they were written before or after a result.
Authors: Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic). Claude writes the scripts, runs them and judges; the researcher directs and publishes. No second rater.
Scope: this folder only. It does not change `keyed_values/` or any release file. Whether a Django adapter is built is decided by the other Keyed Values chat, using the decision rule in section 8.

## 1. Questions
1. **Mechanism.** Django's cache key for `cache_page` is the URL, the method, and the headers named in the response's `Vary`. For each kind of request input a view can read, in each Django version tested, does a second caller with a different value of that input get the first caller's cached response?
2. **Prevalence.** In the open-source Django projects of a pinned list, how many views are cached with `cache_page` (or the per-site cache middleware), and how many of them read an input that is not in the key?
3. **Fit.** Is a check at the `cache_page` level (compare the inputs a view read with the `Vary` set) worth building into Keyed Values?

## 2. What was already seen (stated before the plan was frozen)
A spike on a made-up app (Django 4.2.30, 5.2.x and 6.1.4, locmem cache, Django test client, DRF 3.18.3), run 2026-12-29:
- A view that returns `request.headers['Authorization']`, decorated with `cache_page` and without `vary_on_headers`: with Django 4.2 the second caller got the first caller's response (`Vary` absent); with 5.2 and 6.1 the response varied on `Authorization`, because the cache middleware adds `Vary: Authorization` when the request bears that header and the response is not `Cache-Control: public` (`django/middleware/cache.py`, 5.2).
- A view that returns `request.META['HTTP_X_TENANT']`: the second caller with a different tenant got the first caller's response in all three versions.
- A view that reads `request.user` with session authentication: `Vary: Cookie` was added.
- A view that reads `request.GET['q']`: different queries gave different responses (the query string is part of the URL key).
- A DRF `@api_view` view with `TokenAuthentication` under `cache_page`: Django 4.2 gave bob alice's response; 5.2 and 6.1 varied on `Authorization`.
Not seen: cookies read directly, the session read directly, locale, `Accept` and other headers read through `request.headers`, per-site cache middleware, `cache_control` combinations, POST and `Cache-Control: public`.

## 3. Part M: the mechanism table (made-up app)
- A script `mechanism.py` builds one made-up Django project per version tested and, for each read in the list below, makes two requests that differ only in that input and records the two response bodies and the `Vary` header.
- **Versions:** the latest 4.2.x, the latest 5.2.x, and the latest stable release on the day of the run, each from PyPI, plus the latest DRF that installs on each.
- **Reads:** `request.headers['Authorization']`; `request.META['HTTP_AUTHORIZATION']`; `request.headers['X-Tenant']`; `request.META['HTTP_X_TENANT']`; `request.headers.get('Accept')`; `request.COOKIES['theme']` without sessions; `request.session['k']`; `request.user` with session auth; `request.user` with DRF `TokenAuthentication`; `get_language()` with `LocaleMiddleware` and `Accept-Language`; `request.GET['q']`; `request.get_host()`; `request.method` with HEAD and GET; `request.POST` (POST is not cached: the result is recorded, not a finding).
- **Outcome per read and version:** `shared` (second caller got the first caller's body), `separate`, or `not cached`. Each pair is repeated with a decorator `vary_on_headers` or `vary_on_cookie` for that input to check that the declared version separates.
- Written predictions for reads not yet seen are in section 6.

## 4. Part P: prevalence (real projects)
- **Population (mechanical):** every distinct GitHub repository URL of the form `https://github.com/<owner>/<repo>` in the section "Projects" (both "Boilerplate" and "Open Source Projects") of `README.md` of `github.com/wsvincent/awesome-django` at commit `fac8466421af696b215cc321c392fc3477bc3ab7` (2026-12-20), file sha256 `a4b4a757d0eb90d77fea4ce5709b9afddded82bda757d13a2388ab5c169631d4`, in order of first appearance. At the pinned commit that is 31 URLs, some inside repository subfolders (the repository is cloned whole). Non-GitHub URLs and repositories already examined in earlier Keyed Values studies are logged and skipped.
- **Clone:** `git clone --depth 1`, timeout 300 s; record commit, date and licence. Failed or over 600 MB repositories are logged and count as looked at.
- **Screen:** in non-test source (exclude `tests/`, `test/`, `docs/`, `examples/`, `migrations/`, `node_modules/`, `venv/`, `test_*.py`, `*_test.py`, `conftest.py`), a project is a **candidate** if some `.py` file contains `cache_page`, `UpdateCacheMiddleware`, `FetchFromCacheMiddleware`, `CacheMiddleware` or `cache_control(`.
- **Sites:** for each candidate, a script lists every `cache_page(` use and the per-site middleware lines in settings; each decorated view is found by reading.
- **Per view, a hand read records:** the Django version the project pins (requirements or lockfile; unknown if none); each request input the view's own code and the code it calls read (headers, META, cookies, session, user, host, language, other); whether each is covered by the key under the project's Django version according to Part M; and whether the project declares a `vary_on_*` for it.
- **Classes (fixed before reading):** `U` an uncovered read whose value changes the response, in the project's real code path; `C` covered by the key or by `Vary` under the pinned Django version; `N` the read does not change the response; `X` cannot tell. Only `U` counts toward the rule in section 8.
- **Limits:** at most 40 candidate projects are read; the list is stopped when every URL is looked at. Third-party code is never run unless the project's own tests install offline, and this study does not need them to.

## 5. Outputs and measures
- Part M: the table (read x version x outcome) and the commit of this folder it came from.
- Part P: counts of repositories looked at, candidates, cached views, views by class, and projects with at least one `U`. No rate is stated from fewer than 3 cases; a rate comes with a 95% Wilson interval.
- A reproduction that does not use Keyed Values for every `U` that is reported: the project's own view, or a minimal copy of it with the same reads, called twice with a difference only in the uncovered input.

## 6. Written expectations (my estimates, before anything runs)
| Expectation | Probability |
|---|---|
| In every version, `META['HTTP_X_TENANT']` and `headers['X-Tenant']` give `shared` | 90% |
| `request.COOKIES['theme']` without sessions gives `shared` in every version | 80% |
| `request.session['k']` and `request.user` with session auth give `separate` (via `Vary: Cookie`) | 90% |
| `get_language()` with `LocaleMiddleware` gives `separate` | 80% |
| `request.headers.get('Accept')` gives `shared` in every version | 75% |
| `Authorization` through `headers` and through `META` give the same outcome in each version | 85% |
| DRF `TokenAuthentication` under `cache_page` gives `shared` in 4.2 and `separate` in 5.2 and the latest | 80% |
| At least 5 of the 31 listed repositories are candidates (use `cache_page` or the cache middleware) | 55% |
| At least one `U` view in a real project | 35% |
| At least 3 `U` views in at least 2 projects (the rule in section 8 is met) | 10% |
| At least one `U` that is a confirmed cross-caller leak shown by a reproduction on the project's real code | 8% |

## 7. Stop rules, disclosure and conduct
- A `U` in a real project is first checked against the project's own tests and docs for a deliberate choice. If it is a cross-caller leak in a deployed product, it goes private to the maintainers first, with a reproduction that does not use my tools and a 90-day disclosure. Nothing else is sent to maintainers.
- No code is run against anyone's live deployment. Only public source and made-up apps.
- If part P cannot be finished (clone problems, over 40 candidates), the study reports the exact counts read and claims no total.

## 8. Decision rule for a Django feature in Keyed Values (made before the data)
The Django check is worth building only if both hold: Part M shows at least one read that real views commonly make and that gives `shared` in the latest Django, and Part P finds `U` views in at least 2 projects (at least 3 views). Otherwise the result supports documentation only: a short note listing which reads `cache_page` covers by version. This rule is for the other chat's use; this study builds nothing.

## 9. Limits stated in advance
One researcher plus one AI selects, reads and judges. The list has 31 repositories, many of them starter templates, so Part P is a small sample and is not a rate for Django in general. The mechanism table is for a made-up app with locmem; real deployments add CDNs and reverse proxies, which are out of scope. Django behaviour changes by version; the table is for the versions named and the day of the run. A read that Django tracks in a way I did not think to test will be missed.
