# framework-caches: which request inputs do HTTP response-cache middlewares leave out of their default key?

A pre-registered study of 20 response-cache packages (npm 9, PyPI 8, crates.io 3). Each ran in a small made-up app at quick-start settings; 14 request inputs (query string, Authorization, Cookie, a custom X-Tenant header, Accept*, Host, X-Forwarded-Proto, HEAD, POST body, path case, trailing slash, handler-set Vary) were varied one at a time, and each package's documentation was read for whether it says so.

**Start with `RESULTS.md`**, then `PLAN_ADDENDUM4.md` (everything decided after outcomes were visible, including §0, a revision made the same day).

- `PLAN.md` + `PLAN.sha256` — the plan, hashed before anything ran. `PLAN_ADDENDUM1–3.md` — scripts, Stage B rule, Stage B run; `PLAN_ADDENDUM4.md` — probe stage.
- `results/`, `results/stageB/` — how the 20 packages were found and why others were excluded (every candidate has a reason).
- `probe_run/` — outcomes under IDs, documentation judgements, the scoring script and its output, and a hash of the private bundle.
- `*.sha256` — hashes to check with `sha256sum -c`.

**Authorship and AI use.** Keerthikumar Sampathkumar chose the question, committed each file before the step that depended on it, and is responsible for the study. Claude (Anthropic) wrote the plan text, scripts, test apps and first drafts, ran the probes and read the documentation; it is disclosed, not listed as an author.

**Names withheld for now.** Four packages (F01–F04) share a cached response across callers with different Authorization, Cookie and X-Tenant headers and say nothing about it in their docs. They are being reported privately. Because the lists of qualifying packages are public, all 20 probe results are shown under IDs; the ID-to-name map, app sources and logs will be published, unchanged and checkable against a published hash, 90 days after a private channel is reached (earlier for a package once its maintainer has fixed it and agreed).

**Not part of the library.** No Keyed Values library code was used; this study only applies the same question ("what does a cache key leave out?") to HTTP response caches.

Limits are in `RESULTS.md` §8. This tests packages in made-up apps at default settings; it does not show that any real site is affected.
