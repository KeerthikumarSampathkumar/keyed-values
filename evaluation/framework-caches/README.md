# framework-caches: which request inputs do HTTP response-cache middlewares leave out of their default key?

A pre-registered study of 20 response-cache packages (npm 9, PyPI 8, crates.io 3). Each ran in a small made-up app at quick-start settings; 14 request inputs (query string, Authorization, Cookie, a custom X-Tenant header, Accept*, Host, X-Forwarded-Proto, HEAD, POST body, path case, trailing slash, handler-set Vary) were varied one at a time, and each package's documentation was read for whether it says so.

**Start with `RESULTS.md`**, then `PLAN_ADDENDUM4.md` (everything decided after outcomes were visible).

- `PLAN.md` + `PLAN.sha256` — the plan, hashed before anything ran. `PLAN_ADDENDUM1–3.md` — scripts, Stage B rule, Stage B run; `PLAN_ADDENDUM4.md` — probe stage.
- `results/`, `results/stageB/` — how the 20 packages were found and why others were excluded (every candidate has a reason).
- `probe_run/` — apps, driver scripts, run 1 and run 2 outcomes, documentation judgements, scoring script and its output.
- `*.sha256` — hashes to check with `sha256sum -c`.

**Authorship and AI use.** Keerthikumar Sampathkumar chose the question, committed each file before the step that depended on it, and is responsible for the study. Claude (Anthropic) wrote the plan text, scripts, test apps and first drafts, ran the probes and read the documentation; it is disclosed, not listed as an author.

**Disclosure status.** Four packages (F01–F04) share a cached response across callers with different Authorization, Cookie and X-Tenant headers and say nothing about it in their docs. They were reported privately; their names and reproductions are withheld here and will be published 90 days after a private channel is reached. No package name for F01–F04 is in this folder.

**Not part of the library.** No Keyed Values library code was used; this study only applies the same question ("what does a cache key leave out?") to HTTP response caches.

Limits are in `RESULTS.md` §8. This tests packages in made-up apps at default settings; it does not show that any real site is affected.
