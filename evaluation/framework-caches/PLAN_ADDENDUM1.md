# Addendum 1 to PLAN.md (plan hash 77cf608d44dead0229dd67440b2429f0f493a1723d595abafd1178a5e66bd606)

Written 2027-01-01, **before any candidate package, list entry or registry result was looked at**. The only outside check made while writing the scripts was `git ls-remote` on the five list repositories to confirm the names resolve (all five do); no list content was read. Everything below is a clarification of the plan or a rule the plan left open. Nothing here changes a question, a probability or a threshold.

## 1. Scripts and tests (all tested on made-up data only)
`refapp.py` (made-up reference cache server with a configurable key, used only to test the harness), `probe.py` (three requests per probe, classification), `serve_and_probe.py` (starts an app, probes it, saves transcript and log), `doc_check.py`, `p0_candidates.py`, `p1_resolve.py`, `redact.py`, `flag_seen.py`, `run_tests.py` and its output `TESTS_OUTPUT.txt` (170 checks, all pass; a mutation check confirmed the tests fail on wrong expectations). Hashes are in `SCRIPTS.sha256`. The run uses the committed copies.

## 2. Sourcing mechanics
- Lists: each of the five is shallow-cloned at the default-branch head; the commit is logged. An entry is a markdown list item with a link. It is kept when its description or any heading above it contains `cach` (this covers cache, caching and cached; the plan's "cache or caching" is read that way). Entries are kept with their section path.
- Registries: npm search text "express|koa|fastify|hapi cache middleware", `size=25`, registry order; crates.io "cache middleware", sorted by downloads, 25. Raw responses are saved with the date.
- A list entry is resolved to a registry package by the shallow-cloned repo's manifest (`package.json`, `pyproject.toml` or `setup.py`, `Cargo.toml`; private npm packages skipped). Entries linking straight to npmjs.com, pypi.org, crates.io or docs.rs are taken as that package. Any other link with no manifest is logged `no_install`. Duplicates are merged by (ecosystem, package); a package found in both a list and a registry query counts as L.
- Every candidate gets a line in `decisions.csv` with `keep` or `exclude`, a reason from a fixed set (`ok, store_only, orm_query_cache, client_http_cache, cdn_config, no_install, stale, no_quickstart, not_http_response_cache, key_not_computed_by_package, django_cache_page, duplicate, other_logged`) and a note saying what was read. `stale` is applied by script (latest release before 2021-01-01 by registry date).
- The cap of 40 is applied by script: L before R, then name (case-insensitive).
- Candidates whose GitHub repo appears in the gateway study's result files are flagged `possibly_seen` by `flag_seen.py`; rates are shown with and without them.

## 3. App contract and probe rules
- Each app binds 127.0.0.1 on the port in the `PORT` variable. It follows the package's own quick-start with default settings; where the quick-start needs a store, the simplest documented default is used (in-memory if the package has one). Where the package only caches responses that carry certain headers or a content type, the app sets exactly what the quick-start shows, and the choice is logged.
- Routes: `GET, HEAD, POST /p/<id>` and `GET /v/<id>`. The response body is JSON `{"hit_id": n, "inputs": {...}}`, and the header `X-Hit-Id: n`. `n` rises by one each time the handler itself runs, so an equal `n` means the cache answered. `/v/<id>` also sends `Vary: X-Tenant`.
- Each probe uses a new random path id. Requests: A, then A again after 50 ms, then B (B differs from A in one input only). If A and A disagree, one more A is sent after 300 ms; the probe is `not cached` only if that also fails (some stores save after the response).
- Base request headers: `Accept: application/json`, `Accept-Language: en`, `Accept-Encoding: identity`, no other headers. Probe values are in `probe.py` (`build_probe`) and are the values used.
- Outcome: `error` if any needed response has status 0 or 300 and above, or no hit id; `not cached` if identical requests never share a hit id; `shared` if B's hit id equals the cached one; otherwise `separate`.
- `gzip_to_identity` is true only on the Accept-Encoding probe when B asked for `identity` and the response says `Content-Encoding: gzip` (this is the measure for E6).
- Time limit: 30 minutes per package from install to first probe; otherwise `error`, logged as looked at.

## 4. Scoring clarifications for the written expectations
- E8 was ambiguous. Read as follows: my only written predictions are that `apicache` and Flask-Caching's `cached` share `Authorization` and `Cookie` by default. E8 is a hit if either of those two, if it qualifies and is tested, does **not** share on at least one of those two inputs. If neither qualifies, E8 is reported as not scorable.
- E4 counts (package, input) pairs with outcome `shared` on `Authorization` or `Cookie`.
- E7 counts a package as having a shared outcome if any of the 14 probes is `shared`. That is lenient, so the results also report it for `Authorization`, `Cookie` and `X-Tenant` only. The E7 score stays as defined.
- Per-input rates use packages with outcome `shared` or `separate` as the denominator; `not cached` and `error` are reported separately and not counted.

## 5. Documentation reading rule
- Text searched: the registry README and every `docs/**/*.md` in the repository at the default-branch head. External documentation sites are not searched; that is a stated limit.
- `doc_check.py` finds paragraphs holding the input's term and one of: cache, key, vary, user, auth, cookie. A match is only a candidate. I read each matched paragraph, and the shared outcome is `documented` only if the paragraph says the cache shares, ignores or varies on that input, or tells the user how to add it to the key. Otherwise it is `undocumented`. Reading notes are kept with the matching line.

## 6. Disclosure mechanics, fixed now
- A "security-type" outcome is `shared` on `Authorization`, `Cookie` or `X-Tenant` with the documentation judged `undocumented`. Each such package gets an ID (F01, F02, ...) and goes first to its maintainers' private channel; day 0 is the day a private channel is reached.
- The public repository never holds those names. I keep the ID-to-package map and the apps privately. `redact.py` builds the public results copy from the private one: names are replaced by IDs, and the logs and app sources of those packages are left out. The script stops if any name is still found. The user commits only the public copy.
- Other findings follow section 8 of the plan.

## 7. Limits added
The doc search covers README and `docs/` only. `redact.py` refuses binary files and very short or generic package names may need hand handling; it stops rather than publish.
