# Results: fourth external test (Keyed Values 0.8.0 on Flask projects from a pinned list)

Run 25 December 2026 (IST), from the committed copies of the scripts (commit `b269a55`, 17:51 IST; plan commits 17:46 and 17:47). Plan `PLAN.md` sha256 `0bd6a5ee…4126` and `PLAN_ADDENDUM1.md` were not changed. Author: Keerthikumar Sampathkumar, independent researcher, with the assistance of Claude (Anthropic): Claude wrote the scripts, ran them and classified the call sites; the researcher directed and published.

## Headline

**The usability bar failed: 0 projects qualified; the target needed 4. Keyed Values was never run on any of these projects, because no call site was of a class it can check and that omits something from the key.** The pre-registered rule for the 0.9.0 view-caching release also says no: only 1 project has a view-cached site, the rule needed 3. No findings (none was possible, since the tool was not applied).

## Funnel (counts for this list only)

| Step | Count |
|---|---|
| Distinct GitHub repositories in the pinned README (commit `029b4286…`, README sha256 `2d37cf3d…efd44`, verified) | 83 |
| Skipped, already examined in the earlier scan (Quart, Flask-Admin, Flask-RESTX, Authlib, Flask-Caching, Flask-AppBuilder, Airflow, Superset, Indico) | 9 |
| Cloned (all 74 pending; no failures, none too large; largest 126 MB) | 74 |
| Candidates: Flask-Caching or cachetools text in non-test source | 7 |
| Of those, with an actual cache decorator site (the other 3 mention it only in a docstring/comment, import, or a settings template) | 4 projects, 7 sites |
| Sites by hand-read class | memoize_default 3, other_cached 2, view_cached 1, ct_default 1; **memoize_args_to_ignore 0; ct_custom_key 0** |
| Projects with a `view_cached` site | 1 |
| Qualified | 0 |
| Converted / exercised by the project's tests | 0 / 0 |

Descriptive only: 11 of the 74 projects use `functools.lru_cache` (51 uses in total); its key is all arguments, so there is nothing for Keyed Values to find.

The seven sites are in `hand_read.csv`. Each takes no arguments, or takes arguments that the default key already includes. Qualification rule 1 (a site that leaves an argument out of the key) failed for all seven, so rules 2 to 4 were not reached for them. One further observation, not a finding: `get_smtp_server` in SimpleLogin reads a global setting that the cache key cannot see, which is outside what the method can detect (plan section 2).

## Written expectations against outcome

| Expectation (plan section 6) | Estimate | Outcome |
|---|---|---|
| At least 1 repo clone_failed, too_large or already_examined | ~90% | **Held**: 9 already_examined, 0 failed or too large |
| At least 10 candidates | ~65% | **Missed**: 7 (and only 4 with a real decorator) |
| At least 3 projects with a `view_cached` site | ~55% | **Missed**: 1 |
| At least 4 projects qualify | ~25% | **Missed**: 0 |
| At least 1 class A or B finding | at most 5% | **Held**: 0 (the tool was not applied) |
| At least one project not_runnable, not_convertible or not_exercised | ~95% | **Missed**: 0, because no project reached the conversion step; my estimate did not allow for everything stopping at qualification |

Four of six expectations missed; the two that held are the "nothing happens" ones.

## Decision rules fixed before the run

- Usability bar (4 converted and exercised): **failed**, stated as the conclusion "not practical on this class of real code yet" for this list.
- 0.9.0 view-caching release: **not justified by this scan** (1 project, rule needed 3). No plan for it is started on this evidence.

## What this shows and does not show

- Shows: in 74 cloned Flask projects (mostly extensions, tools and templates), real use of a cache that omits arguments from its key was not found by a mechanical screen followed by a hand read of every candidate site. Flask-Caching's `args_to_ignore` appears in 0 of them; a cachetools `key=` function in 0.
- Does not show: that Flask projects in general lack the pattern. The list is curated, old in places (25 of the 74 have no commit since 2025), popularity-biased and extension-heavy; applications that are not on it were not looked at. The screen reads text and syntax trees only. It does not see caches reached by other helpers or custom decorators, and it does not see `lru_cache`-like wrappers in other libraries, so zero here is a lower bound on the pattern's presence.
- Does not show anything about whether Keyed Values finds real bugs: it was not applied to a single project in this test. The tool's evidence remains the earlier results (Python models of bug classes; the airbyte-cdk run with a declared `ignore=`).
- Limits as before: one researcher plus one AI selected, classified and scored; no independent re-score; no peer review.

## Deviations and notes (all disclosed)

1. The clone stage was run with `--timeout 120` instead of the plan's 300 seconds. Nothing timed out, so the outcome is unaffected.
2. Stages 0 to 2 were run with `python3 -I`; Stage 3 imports a neighbouring script and had to be run without `-I` (first two attempts failed on the import before any output; the committed script was not changed).
3. The three screened-in candidates without a decorator site: `flask-dance` (docstring mention of Flask-Caching), `apm-agent-python` (a cachetools `lru_cache` import), `cookiecutter-flask` (a cache object in a project template, no decorated functions).
4. No repository was edited, and no third-party code was executed (the scan only read files). Nothing is sent to any maintainer.

## Files

`repos.csv`, `clone_log.csv` (commit hash and date for each of the 74 clones), `screen.csv`, `sites.csv` (script output), `hand_read.csv` (my classification), and this file.
