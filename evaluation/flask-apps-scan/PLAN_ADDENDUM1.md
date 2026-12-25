# Addendum 1 to PLAN.md (fourth external test)

Written 25 December 2026 (IST), **before any real repository was cloned, searched or read**. PLAN.md (sha256 `0bd6a5ee…4126`) is unchanged. This addendum only records how the scripts implement the plan where the plan left room, and how they were tested.

1. **Scripts and test file.** `stage0_extract.py`, `stage1_clone.py`, `stage2_screen.py`, `stage3_sites.py` and `run_tests.py` are hashed in `SCRIPTS.sha256`. `run_tests.py` builds six made-up repositories locally (no network, no real project) and checks 24 behaviours. First run: 23 passed, 1 failed; the failure was a mistake in my made-up sample (it did not import `flask_caching`), fixed in the test fixture before hashing. The scripts did not change. Final run: 24 of 24 pass.
2. **Directories skipped in Stage 2 and 3** are the plan's list plus `.venv`, `.git` and `site-packages` (vendored environments are not the project's own code).
3. **Stage 3 classes are provisional.** The script classifies from the syntax tree; the hand read in the plan decides the final class. A file that cannot be parsed falls back to a text match and is listed as `unparsed` (never silently dropped). A bare `cached`/`cachedmethod` decorator is treated as cachetools only if the file contains the word `cachetools`; if it contains `aiocache` it is listed as `unsupported_lib` and counted descriptively only.
4. **`view_cached`** means a Flask-Caching-style `.cached(` decorator with a `.route(` decorator on the same function and above it, within 5 lines. A `.cached(` receiver is only assumed to be Flask-Caching when it is not literally `cachetools`; the hand read corrects mistakes.
5. **Caller-like** is a name pattern (request, user, tenant, account, session, config, context, org, team, client, auth, identity, principal) on a parameter name or annotation. It is a screening aid; qualification rule 2 is decided by the hand read.
6. **Clone stage** runs 4 clones at a time, 300 seconds each, `--max-mb 600`. A repository already in the clone log is not cloned again, so an interrupted run resumes.
7. Nothing in this addendum changes a rule, a bar, a stop rule or an expectation of the plan.
