# Plan: which request inputs do HTTP response-cache middlewares leave out of their default key?

Written 2027-01-01, before any package on the lists below has been looked at, installed or run. Folder: `evaluation/framework-caches/` in `KeerthikumarSampathkumar/keyed-values`. Frozen by hash (`PLAN.sha256`) and committed before anything runs. Never edited after hashing; changes go in dated addenda that say they were written after a result and why.
Authors: Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic). Claude writes the scripts, runs them and judges; the researcher directs and publishes. No second rater.
Scope: this folder only. It changes nothing in `keyed_values/` or any release file.

## 1. Question
For HTTP response-cache middlewares and decorators that ship with or plug into popular web frameworks, with default settings, which request inputs can make a second caller receive the first caller's cached response, and does the package's own documentation say so?

The rule under test is the Keyed Values rule: a cached value must not depend on anything its cache key leaves out. Here the "value" is the response body, and the inputs are the parts of an HTTP request.

## 2. What was already seen (stated before the plan was frozen)
- The Django `cache_page` study (Zenodo 10.5281/zenodo.25755622) already measured Django's per-view cache on a made-up app: custom headers, cookies, `request.session` and `request.user` with session auth were shared unless declared; `Authorization` was shared on 4.2 only. Django `cache_page` is therefore out of this study.
- From general knowledge, not tested: the Express middleware `apicache` keys on the URL by default; Flask-Caching's `cached` decorator keys on the request path. I write predictions for these in section 6 before running.
- The gateway study (Zenodo 10.5281/zenodo.25827673) read LLM-request caches, not HTTP page caches. If a package in this study was also read there, it is flagged "possibly seen" and rates are shown with and without it.
- Not seen: anything else on the lists below.

## 3. Population (mechanical, not from memory)
Ecosystems: npm, PyPI and crates.io (Rust). RubyGems, Packagist, NuGet and the Go module proxy are not reachable from the workspace, so Ruby, PHP, .NET and Go are out of scope by the tooling, not by choice. This is stated as a limit.

Sources, all pinned on the day of the run (commit hash or query date recorded):
- **L (curated lists):** every package link in the caching-related entries (description or section contains "cache" or "caching", case-insensitive) of `awesome-django`, `awesome-flask`, `awesome-fastapi`, `awesome-nodejs` and `awesome-rust`, each at the default-branch commit on the run date.
- **R (registries):** npm search, text "`<framework>` cache middleware" for framework in express, koa, fastify, hapi, first 25 results in the registry's own order per query; crates.io search "cache middleware" sorted by downloads, first 25.
Union, deduplicated. Every candidate is logged with a reason for keeping or excluding it.

**Qualifying:** an HTTP response cache (middleware, decorator, plugin or route wrapper) whose default key is computed by the package itself, that installs from its registry, and that has a quick-start in its README that a minimal made-up app can follow. Excluded: stores only (Redis clients), ORM or query caches, client-side HTTP caches, CDN configuration, packages with no install path, packages last released before 2021-01-01, and Django `cache_page`.
Cap: if more than 40 qualify, take the first 40 in order of source (L before R), then name. If fewer than 6 qualify, the study is reported as underpowered.

## 4. Method
For each qualifying package, Claude builds one minimal made-up app for its framework, using the package's README quick-start and default settings, with a handler that returns a body containing the value of the input under test. Each probe sends two requests that differ only in one input, and records both bodies, the response headers (`Vary`, `Cache-Control`, `Age` or similar) and whether the second response came from the cache.

**Inputs probed (14):** query-string value; `Authorization` header; `Cookie` value; a custom header (`X-Tenant`); `Accept`; `Accept-Language`; `Accept-Encoding`; `Host`; `X-Forwarded-Proto`; HTTP method (HEAD against a cached GET); request body (for POST, only where the package caches POST); path case; trailing slash; and one check that a response header `Vary: X-Tenant` set by the handler is honoured.

**Outcome per package and input:** `shared` (second caller got the first caller's body), `separate`, `not cached`, or `error`.
**Documentation check:** for each `shared` outcome, the README or docs page either says so (`documented`) or does not (`undocumented`), judged by a fixed text search for the input name and the words cache, key, vary, user, auth, cookie, recorded with the matching line.
Versions: the latest release on the run date, installed from the registry and recorded in a lock file. Everything runs locally on made-up data; no live service.

## 5. Outputs and measures
A table of (package × input) outcomes; per input, the count of packages that share it by default; per package, the list of shared inputs; how many shared outcomes are documented; the two-request transcript for every `shared` outcome involving `Authorization`, `Cookie` or a custom header.

## 6. Written expectations (my estimates, before anything runs)
- E1: at least 15 qualifying packages (60%).
- E2: at least 3 packages share responses across different `Authorization` values by default (70%).
- E3: at least 3 packages share responses across different `Cookie` values by default (65%).
- E4: the majority of `shared` outcomes involving `Authorization` or `Cookie` are undocumented (45%).
- E5: at least one package ignores a handler-set `Vary: X-Tenant` (55%).
- E6: at least one package serves a gzip-encoded body to a caller that did not accept gzip (25%).
- E7: at least one shared outcome in each of the three ecosystems (50%).
- E8: at least one package that I predicted to separate on an input shares it, or the reverse (predictions for `apicache` and Flask-Caching `cached`: both share `Authorization` and `Cookie`) (60%).

## 7. Usability bar
At least 10 qualifying packages in at least 2 ecosystems; every probe outcome shown; every `shared` outcome for `Authorization`, `Cookie` or a custom header has a two-request transcript; E1 to E8 scored including misses; a per-ecosystem rate only where at least 3 packages qualified; a pooled share rate only with at least 3 shared cases. Otherwise the result is reported as underpowered.

## 8. Stop rules, disclosure and conduct
- Made-up apps only; no live site or service is contacted. Each package is installed once; if it cannot be made to run in 30 minutes it is logged as `error` and counts as looked at.
- If a package serves one caller's response to another under default settings (Authorization, Cookie or custom header) and its documentation does not warn, that is a possible security issue. It goes first to the maintainers' private channel, with 90 days before the package is named publicly, and the archive names it only by an anonymous ID until then. This is decided now, before any result, so the archive does not publish names early.
- Other findings (an ordinary documented or low-impact omission) may be raised as a public question, as in the gateway study.
- Nothing is sent to maintainers without a reproduction that does not use Keyed Values.
- AI assistance is disclosed in the author line and on each record.

## 9. Limits stated in advance
One researcher and one AI. Default settings only; a package configured correctly may behave differently. Made-up apps test the package, not how projects use it, so no claim is made about deployed sites or how often real projects are exposed. Ruby, PHP, .NET and Go are not covered. The lists are curated and the registry results depend on each registry's ordering, so the sample is not random.
