# Fourth external test: Keyed Values 0.8.0 on real Flask projects, sourced from a pinned public list

Written 25 December 2026 (IST), before any repository on the list below has been cloned, searched or read. Frozen by hash (`PLAN.sha256`) and committed to a public repository before anything is run. Never edited after hashing; changes go in numbered addenda that say whether they were written before or after a result was seen.
Author: Keerthikumar Sampathkumar, independent researcher, with the assistance of Claude (Anthropic). The author directs and publishes; Claude writes the scripts, runs them and classifies the results.

## 1. Questions

1. **Reach.** Among the projects on a pinned list of Flask software, how many use a cache library that Keyed Values can check, in a way it can check? Earlier scans found almost none in libraries (PyPI top 5,000: 1 project; npm top 5,000: 0). Applications may be different. This question can be answered even if no project qualifies.
2. **Fit for the next release.** How many of these projects cache Flask views with Flask-Caching's `@cache.cached`? Keyed Values cannot check those yet (it would need a tracker change, planned as 0.9.0). The count decides whether 0.9.0 is worth planning (section 7).
3. **Findings.** Does Keyed Values 0.8.0 find a cache whose key leaves out something the value depends on, in unmodified logic of projects I did not write?

## 2. What the method can and cannot see (carried over, stated before looking)

Keyed Values only sees inputs that reach the cached function through its arguments, or through `kv.read` / `kv.source` / `kv.track`. It can flag a cached function that receives an object (request, user, tenant, config, session) and reads part of it while the key leaves that part out. It cannot see reads of plain globals, context variables, thread locals, environment variables, Flask's global `request`, or database state. A negative result speaks only for the target class in section 4.

## 3. Sourcing (mechanical, no list from memory)

**Tool under test.** `keyed-values` tag `v0.8.0`, commit `00d6bf4d0b23a705709015eb7fef89ba6fcf4432`, with `core.py` sha256 `18649c9a723a7658cd5ece19e4d6bf0f4d12db30c59a2e8b27aca5282a2219a6`, `adapters/flask_caching_cache.py` `0e209aa095c3eaefcb5c5863ad23f2c8d893d347acfe885253a7513a1f072123`, `adapters/cachetools_cache.py` `57c60510aca8a7e8c8a95f9d03e9895ccc61ecaf7b46c872b0b238ea7791d79a`. Tested with Flask-Caching 2.5.1 and cachetools 8.0.5.

**Population.** `README.md` of `github.com/humiaozuzu/awesome-flask` at commit `029b42863f0976e15e486c09e0d12e2b252147d6` (2026-08-17), file sha256 `2d37cf3d0da08ee7031adf40592c86227f03c75f930cc31560a710479e5efd44`. Every distinct GitHub repository named in a URL of the form `https://github.com/<owner>/<repo>` in that file, in order of first appearance, with a trailing `.git` or `.` removed and compared case-insensitively. The list contains extensions, tools and applications; all are included. (The extraction was tried once while planning and gave 83 distinct repositories; the script's count is the one reported.)

**Excluded in advance.** A repository whose normalised name (lowercase, runs of `-`, `_`, `.` replaced by `-`) or normalised `owner-repo` equals an entry of `excluded_already_examined.txt` from the second external test (it contains, for example, `apache-superset`, `apache-airflow`, `flask-appbuilder`, `flask-caching`, `mlflow`) is skipped and logged `already_examined`. `flask-caching` and `flask-cache` themselves are therefore skipped.

**Stage 1, clone.** `git clone --depth 1` of each repository, timeout 300 seconds. Record the commit hash, its date, and the licence file name if any. A failed or timed-out clone is logged `clone_failed`; a clone larger than 600 MB is logged `too_large`. Both count as looked at.

**Stage 2, screen.** In non-test source (exclude paths containing `tests/`, `test/`, `testing/`, `docs/`, `examples/`, `migrations/`, `node_modules/`, `venv/`, and files named `*_test.py`, `test_*.py`, `conftest.py`), a project is a **candidate** if any `.py` file contains `flask_caching`, `Flask-Caching` or `cachetools`. Counts of `lru_cache` uses are reported descriptively only (an `lru_cache` key is all arguments, so there is nothing to omit).

**Stage 3, call sites.** For each candidate, a script lists every use of: `.memoize(`; `.cached(` (Flask-Caching); `cachetools` `cached(` / `cachedmethod(`. A hand read classifies each site as one of:
- `memoize_args_to_ignore`: `memoize` with `args_to_ignore` naming something other than `self` or `cls`.
- `memoize_default`: `memoize` without it.
- `ct_custom_key`: cachetools `cached`/`cachedmethod` with a `key=` function.
- `ct_default`: cachetools without `key=`.
- `view_cached`: Flask-Caching `.cached(` on a function that has a route decorator (`.route(`) within the 5 lines above it.
- `other_cached`: Flask-Caching `.cached(` not on a route.

**Stage 4, qualification.** A project qualifies only if ALL hold, for one target site (the first qualifying one in file-path order; at most one per project):
1. The site is `memoize_args_to_ignore` or `ct_custom_key`, and it leaves at least one argument, or part of one, out of the key.
2. The decorated function takes a request-, user-, tenant-, account-, session-, config- or context-like argument (by name or type).
3. The project's pytest suite installs and runs offline in the sandbox (no database server, no network, no credentials).
4. The latest commit is dated on or after 2025-01-01 and the licence is open source.

**Limits.** Stop when 8 projects have qualified, or when every repository on the list is looked at, or after 40 candidates have been read by hand, whichever comes first. A project too large or unable to install is logged `not_runnable`. Unused budget is not carried to other sources.

## 4. Procedure per qualified project

1. Record the commit and change no logic.
2. Convert mechanically: replace the cache decorator on the target with the Keyed Values equivalent (the Flask-Caching `checked(...)` wrapper where the cache is created, or the cachetools adapter import) and change nothing else. Save the diff. If this cannot be done mechanically, log `not_convertible` (this counts as data).
3. Run the project's own tests with `pytest --keyed-values=deferred` (deferred, so tests that count calls still pass). Record how many tests exercised the target. If none, log `not_exercised`; one probe call may be added and labelled `probe`, never counted in the headline.
4. Every alarm is classified (section 5) using a reproduction that does **not** use Keyed Values: call the project's own unmodified cache twice with inputs that differ only in the flagged part.
5. **Declarations.** `ignore=` may be added only where the project's own test or comment documents the omission as deliberate. The result is reported both without and with the declaration, in separate rows. The declaration is mine, not the maintainers'.

Third-party code runs only in the sandbox, in a fresh virtual environment per project, with no credentials.

## 5. Outcome classes (fixed before running)

- **A confirmed leak:** the unmodified cache returns one caller's result to another, and the project's real entry point can reach it, shown by a script that does not use Keyed Values.
- **B confirmed wrong result:** as A, without cross-caller exposure (a stale or wrong value only).
- **C unreachable:** the flagged input is constant or cannot differ in real use.
- **D benign:** the flagged input provably cannot change the result, including when the project's own test or comment says the omission is deliberate.
- **E tool artefact:** caused by my conversion or by a Keyed Values limitation.
- **F plausible, not shown reachable.**

Only A and B are findings.

## 6. Written expectations (my estimates, not data; written before running)

- At least 1 repository is `clone_failed`, `too_large` or `already_examined`: about 90% likely.
- At least 10 projects are candidates (use Flask-Caching or cachetools in non-test source): about 65% likely.
- At least 3 projects have a `view_cached` site: about 55% likely.
- At least 4 projects qualify (usability bar below): about 25% likely.
- At least 1 class A or B finding: at most 5% likely. Most likely outcome: 0 findings.
- At least one project is `not_runnable`, `not_convertible` or `not_exercised`: about 95% likely.

## 7. Usability bar, the 0.9.0 decision rule, stop rules

- **Usability bar:** at least 4 qualified projects are converted and have the target exercised by their own tests. If fewer, the conclusion is "not practical on this class of real code yet", reported as a result.
- **0.9.0 decision rule (fixed now):** if at least 3 cloned projects have a `view_cached` site, a plan for Flask `cached` views is justified by this scan. If fewer than 3, that plan is not started on this evidence and the count is reported.
- **Prevalence report:** the funnel as counts only: repositories on the list, excluded, cloned, candidates, with each site class, qualified, converted, exercised. These describe this list only; nothing is said about Flask projects in general.
- **No discovery bar.** Finding none is a valid result.

## 8. Disclosure and conduct

- Only the projects' own code, run locally. No test of live services or deployments.
- An alarm is never sent to a maintainer. A class A or B finding with a reproduction is, after checking the project's issue tracker for an existing report and its security policy.
- A class A finding, or any with possible data exposure, goes to the project's private security channel first (SECURITY.md or a GitHub private advisory), with no public issue, post or write-up for 90 days or until a fix. The owner of this research sends reports; I draft them.
- Class B findings may go in a normal issue with a minimal reproduction. Class F is not filed. Nothing is called a bug until it is class A or B with a reproduction.
- One researcher with one AI; no independent re-score; no peer review. Every classification is mine and Claude's.

## 9. Order of work, and what was seen before this plan

1. This plan is hashed and committed. 2. Scripts (`stage0_extract.py`, `stage1_clone.py`, `stage2_screen.py`, `stage3_sites.py`) and a `run_tests.py` on made-up data are written, tested and hashed, and committed, before any real run. 3. The run, from the committed copies, logging every project with a reason. 4. The results file, with expectations against outcome and every miss.

**Already seen before writing:** the `README.md` of the list above (83 distinct repositories; I read the headings and the first eight names, which include `Bogdanp/dramatiq`, `Frozen-Flask/Frozen-Flask`, `JackStouffer/Flask-Foundation`, `MongoEngine/flask-mongoengine`, `alisaifee/flask-limiter`, `anurag90x/flask-pundit`, `apache/airflow` and `apache/superset`); the earlier scans' counts; the 0.8.0 exploratory spike (Django and Flask-Caching on small made-up code). **No repository on the list has been cloned or read.**
