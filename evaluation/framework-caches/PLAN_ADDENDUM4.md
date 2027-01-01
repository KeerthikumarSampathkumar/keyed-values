# Addendum 4 to PLAN.md — probe stage. Written 2027-01-01 AFTER the probe runs and after seeing outcomes

_Paths such as `results/probes/` are relative to the folder `probe_run/`._

PLAN.md (sha256 77cf608d44dead0229dd67440b2429f0f493a1723d595abafd1178a5e66bd606) and Addenda 1–3 are unchanged. This addendum records how the probe stage was carried out and every choice made after outcomes were visible. Nothing here changes a scored rule; where a choice was made after seeing results it says so.

## 0. Revision note (this version replaces the first upload of the same day)
The first version of this addendum, RESULTS.md and `probe_run/` (git commit ae34967, about 12:30 UTC) named 16 of the 20 packages. Because the Stage A/B lists already name all 20 qualifying packages, that allowed the four security-type packages to be deduced by elimination, which breaks the plan's 90-day rule (PLAN §8). Within an hour of upload I found this, withdrew that version, and replaced it with this one, in which **all 20 are pseudonymous** (IDs P01–P16 for the 16 without a finding, F01–F04 for the four with one; IDs are random and not ordered by list position or stage). The first version remains in the git history. No result was changed by the revision; the outcome tables are the same data under IDs.
What is withheld until version 1.1: the ID-to-name map, Stage A/B membership per ID, app sources, probe transcripts, application logs, installed versions, the quoted documentation reasons and the documentation text excerpts. They are committed to by hash: `probe_run/PRIVATE_BUNDLE.sha256` is the sha256 of one private archive that will be published unchanged at version 1.1, so anyone can check that nothing was altered in between.
Because two packages are named in the plan's own expectation E8, their IDs are visible in that row; this is accepted.

## 1. What was run
The 20 qualifying packages from `results/qualified.csv` and `results/stageB/qualified_B.csv`, each in a made-up app, started by the committed `serve_and_probe.py` using the committed `probe.py`, driven by `run_all_probes.sh` over a private `apps.tsv` (ports 4201 up, one package at a time). Toolchain: `results/toolchain.txt`. Installed versions equalled the pinned versions. All apps use the shared echo handler of Addendum 1 §3 and the package's quick-start settings; the only additions are a route `/p/{id}`, a slash variant where the router allows it, and the request/response hooks needed by the app contract.

## 2. Build notes and deviations (disclosed)
- One Rust crate was tested one release candidate behind the latest (with its sub-crates pinned to match), because the latest needs a newer rustc than the workspace has (1.97.0).
- One Rust crate needed a pinned pre-release dependency to build; its handler sets the `cache-control: max-age=60` that its quick-start shows.
- One package was built with the framework versions it names as peers, in the module format it ships.
- One package needed an undeclared dependency installed.
- One package's default key includes the repr of its handler's request arguments, so its app passes the request to the handler in a different way so that the endpoint signature holds only the path parameter.
- Details per package are in the private bundle.

## 3. Run 1, run 2 and app edits made after seeing run-1 results
The probes were run twice. Run 1 is kept unchanged in `results/probes_run1/`. Before run 2 I changed the apps after seeing run-1 outcomes, for these reasons only:
1. **One package's explicit TTL removed.** My explicit 60 s TTL was shorter than the package's default stale TTL (1 h), so every entry was immediately stale and a background refresh changed the hit id, which the harness read as "separate". Run 2 uses the package default. This moved 11 cells from separate to shared.
2. **trailing_slash ERR** (router returned 404 or redirect because the slash route did not exist): I added explicit slash-variant routes to nine apps. Nine cells changed from ERR to measurable (7 separate, 2 shared).
3. **One package** caused a route-collision startup error with the slash variant (its framework treats both forms as one route), so its run-1 app was restored and only it re-probed; outcomes identical to run 1 and its slash cell stays ERR.
Run 2 is the scored run. RESULTS.md §7 summarises the 20 changed cells.

## 4. Measurement limits found
HEAD is unmeasurable for one package (no hit id replayed: ERR); one slash cell is ERR (above); one package skips caching for anonymous callers by default, so all its probes read "not cached" and its non-default setting was not tested. Hit ids fall back to the response body where no `X-Hit-Id` header is replayed.

## 5. Documentation reading (interpretation chosen after seeing outcomes)
- **Text corpus:** README plus docs files (.md/.rst/.mdx/.txt under `docs/`) and crate/rust docs; for monorepos only files whose path names the package. Four packages have no repository recorded, so only the registry README was read; one more was read from its registry README only.
- **Mapping (fixed after outcomes were visible):** a package's docs count as covering Authorization, Cookie and X-Tenant if they state the default key, or say the input is ignored/varied, or show a per-user, per-session or custom-header example of adding something to the key. The plan's wording ("documented if the paragraph says the cache shares, ignores or varies on that input, or tells the user how to add it") was read this way. `doc_check.py` only found candidate paragraphs; the judgement is mine (with the AI's first pass), recorded per package and input in `results/doc_judgement.csv`.
- **Sensitivity:** under the strict alternative (docs must name that input) 17 of 20 packages would have an undocumented shared input, and E4 flips from miss to hit (30 of 33 pairs). Both are reported in RESULTS.md. The lenient reading is the one used for the security-type IDs, because it gives the smaller, less arguable set.
- A `dependsOn`-style option (invalidation) was judged not to be key guidance; framework examples with JWT/session wording unrelated to the cache key were judged not to be key guidance.

## 6. Security-type IDs
Security-type = shared on Authorization, Cookie or X-Tenant and undocumented under §5: **four packages**, IDs F01–F04. Private-first, 90-day rule of PLAN §8 applies. Day 0 per package is the day a private channel was reached. Releases per package before day 90 only with a maintainer's fix and consent; since the 16 others cannot be named without narrowing the four, the matching of all IDs is released together.

## 7. Files in this version
`results/probes/outcomes.csv` (run 2), `results/probes_run1/outcomes.csv`, `results/doc_judgement.csv`, `results/toolchain.txt`, `results/expectations_scored.json`, `results/SCORE_OUTPUT.txt`, `score_results.py` (package names replaced by IDs; it takes its results folder from `FC_RESULTS`, default `results`; Stage A/B cuts are scored only if `stage_membership.csv` is present, which is released in v1.1; the published SCORE_OUTPUT.txt was produced with it), `run_all_probes.sh`, `PRIVATE_BUNDLE.sha256`, `PROBE_FILES.sha256`, and `RESULTS.md`.
