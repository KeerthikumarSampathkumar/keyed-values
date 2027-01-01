# Results: which request inputs do HTTP response-cache middlewares leave out of their default key?

Revised 2027-01-01 (see PLAN_ADDENDUM4.md §0). Plan: `PLAN.md` (sha256 77cf608d…d606) and addenda 1–4. _Paths such as `results/probes/` are relative to the folder `probe_run/`._

**Package names are withheld in this version.** The 20 qualifying packages are already named in the Stage A/B lists; their individual probe results are shown here under IDs (P01–P16 and F01–F04) and will be matched to names in version 1.1, at the latest 90 days after the first private report reached a maintainer. The private material is committed to by hash (`probe_run/PRIVATE_BUNDLE.sha256`).

**Author line:** Keerthikumar Sampathkumar (ORCID 0009-0005-5615-015X), with AI assistance (Claude, by Anthropic). The AI wrote the plan, scripts, test apps and first draft; the researcher chose the question, committed every file before the step that depended on it, and is responsible for the study. Claude is not an author.

## 1. Short answer

20 packages (npm 9, PyPI 8, crates.io 3) were each run in a small made-up app with the cache at its quick-start settings, and 14 request inputs were varied one at a time. At default settings:

- 15 of 20 served one caller's cached response to a caller with a different `Authorization` header (5 did not cache such requests at all).
- 18 of 20 did so for a different `Cookie`; 19 of 20 for a different custom `X-Tenant` header.
- 16 of 20 ignored a `Vary` header set by the handler.
- For 16 of the 20, the documentation states the default key, says the input is not considered, or shows how to add it to the key. For **4 packages (F01–F04; npm 3, PyPI 1)** it does none of these, while the response is shared on Authorization, Cookie and X-Tenant.

This is a test of packages at default settings in made-up apps. It does not show that any real site is affected; a site that sets a per-user key, or does not cache authenticated routes, is not.

## 2. Usability bar and sample

The plan's bar was at least 10 qualifying packages in at least 2 ecosystems. **Stage A alone (7 qualifying) failed it.** Stage B (added under a rule written before it ran, Addendum 2 §5) gave 13 more. The pooled 20 meet the numbers (npm 9, PyPI 8, crates 3) but the pooled result is labelled **exploratory**, because the pooling was decided after Stage A failed. Per-ecosystem rates are given only where at least 3 packages exist (crates has exactly 3).

## 3. Outcome matrix (run 2, the run that is scored)

SH = the second caller received the first caller's cached response; sep = separate entries; nc = not cached; ERR = probe could not be measured. IDs are random, not ordered by list position or stage.

| package | query | authorization | cookie | x_tenant | accept | accept_language | accept_encoding | host | x_forwarded_proto | method_head | body_post | path_case | trailing_slash | vary_honoured |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| crates:P04 | sep | nc | SH | SH | SH | SH | SH | sep | SH | sep | SH | sep | sep | sep |
| crates:P13 | sep | nc | nc | SH | SH | SH | SH | sep | SH | sep | nc | sep | sep | nc |
| crates:P15 | sep | SH | SH | SH | SH | SH | SH | SH | SH | sep | SH | sep | sep | SH |
| npm:F01 | sep | SH | SH | SH | SH | SH | SH | SH | SH | SH | SH | sep | sep | SH |
| npm:F02 | sep | SH | SH | SH | SH | SH | SH | SH | SH | SH | SH | sep | sep | SH |
| npm:F03 | sep | SH | SH | SH | SH | SH | SH | SH | SH | sep | nc | sep | sep | SH |
| npm:P03 | sep | SH | SH | SH | SH | SH | SH | SH | SH | sep | nc | sep | sep | SH |
| npm:P05 | sep | SH | SH | SH | SH | SH | SH | SH | SH | SH | SH | sep | sep | SH |
| npm:P08 | sep | nc | SH | SH | SH | SH | SH | SH | SH | SH | nc | sep | ERR | SH |
| npm:P10 | sep | SH | SH | SH | SH | SH | SH | SH | SH | ERR | SH | sep | sep | SH |
| npm:P11 | sep | SH | SH | SH | SH | SH | SH | SH | SH | SH | SH | sep | sep | SH |
| npm:P12 | sep | SH | SH | SH | SH | SH | SH | SH | SH | sep | SH | sep | sep | SH |
| pypi:F04 | SH | SH | SH | SH | SH | SH | SH | SH | SH | SH | SH | sep | SH | SH |
| pypi:P01 | SH | SH | SH | SH | SH | SH | SH | SH | SH | sep | SH | sep | sep | SH |
| pypi:P02 | sep | nc | SH | SH | SH | SH | SH | sep | sep | SH | nc | sep | sep | nc |
| pypi:P06 | nc | nc | nc | nc | nc | nc | nc | nc | nc | nc | nc | nc | nc | nc |
| pypi:P07 | SH | SH | SH | SH | SH | SH | SH | SH | SH | sep | nc | sep | SH | SH |
| pypi:P09 | SH | SH | SH | SH | SH | SH | SH | SH | SH | sep | nc | sep | sep | SH |
| pypi:P14 | SH | SH | SH | SH | SH | SH | SH | SH | SH | SH | SH | sep | sep | SH |
| pypi:P16 | sep | SH | SH | SH | SH | SH | SH | SH | SH | sep | nc | sep | sep | SH |

Per-input totals (20 packages), shared / separate / not cached / error:

| input | shared | separate | not cached | error |
|---|---|---|---|---|
| query | 5 | 14 | 1 | 0 |
| authorization | 15 | 0 | 5 | 0 |
| cookie | 18 | 0 | 2 | 0 |
| x_tenant | 19 | 0 | 1 | 0 |
| accept | 19 | 0 | 1 | 0 |
| accept_language | 19 | 0 | 1 | 0 |
| accept_encoding | 19 | 0 | 1 | 0 |
| host | 16 | 3 | 1 | 0 |
| x_forwarded_proto | 18 | 1 | 1 | 0 |
| method_head | 8 | 10 | 1 | 1 |
| body_post | 11 | 0 | 9 | 0 |
| path_case | 0 | 19 | 1 | 0 |
| trailing_slash | 2 | 16 | 1 | 1 |
| vary_honoured | 16 | 1 | 3 | 0 |

## 4. Written expectations against outcome

| expectation | Stage A | Stage B | pooled (exploratory) |
|---|---|---|---|
| E1 ≥15 qualifying packages (60%) | MISS (7 qualifying) | MISS (13 qualifying) | HIT (20 qualifying) |
| E2 ≥3 share Authorization (70%) | HIT (6 packages) | HIT (9 packages) | HIT (15 packages) |
| E3 ≥3 share Cookie (65%) | HIT (6 packages) | HIT (12 packages) | HIT (18 packages) |
| E4 majority of shared Authorization/Cookie cases undocumented (45%) | MISS (4 of 12 pairs undocumented) | MISS (4 of 21 pairs undocumented) | MISS (8 of 33 pairs undocumented) |
| E5 ≥1 ignores handler-set Vary (55%) | HIT (6 packages) | HIT (10 packages) | HIT (16 packages) |
| E6 gzip served to a caller that asked for identity (25%) | MISS (0 packages) | MISS (0 packages) | MISS (0 packages) |
| E7 shared outcome in each of 3 ecosystems (50%) | HIT ({crates: 1, npm: 4, pypi: 2}) | HIT ({crates: 2, npm: 5, pypi: 5}) | HIT ({crates: 3, npm: 9, pypi: 7}) |
| E8 two named packages share Authorization and Cookie as predicted; read as: hit if either does not (Addendum 1 §4) | MISS (tested [npm:P05, pypi:P14]; separated on: []) | n/a | MISS (tested [npm:P05, pypi:P14]; separated on: []) |

Misses: E1 on Stage A and B separately, E4, E6 and E8 on every cut. E4 missed because most shared Authorization/Cookie cases turned out to be documented under the reading in Addendum 4 §5; under the stricter reading (section 5) E4 would be a hit (30 of 33 pairs undocumented). E8: both predicted packages share both inputs, so the prediction that one would not was wrong (they are the two packages the plan itself named, so their IDs are visible in that row). E6: no package served gzip to an identity caller.

## 5. Documentation reading, and how much it depends on the rule

For each shared outcome I read the package's README/docs (plan; Addendum 1 §6). The rule as written asks whether the docs say the input is shared, ignored or varied, or tell the user how to add it. The lenient reading adopted here (Addendum 4 §5, fixed after seeing outcomes) counts a docs statement of the default key, or a per-user/session/custom-header example, as covering Authorization, Cookie and X-Tenant. Under it **4 packages** are security-type. Under a strict reading (only docs that name that input) **17 of 20** packages would have at least one undocumented shared input. Both numbers are real: the 4 is the plan-conformant subset that goes to private reporting; the 17 shows that for most packages the docs name the key but not the consequence for callers' identity. Per-package basis is in `results/doc_judgement.csv`; the quoted reasons are in the private bundle until v1.1.

## 6. Disclosure

F01–F04 are being reported privately to their maintainers (dates and status are added in version 1.1; day 0 is the day a private channel is reached). Names stay withheld until 90 days after day 0, or earlier for a single package once its maintainer has fixed it and agreed. Because the list of 20 qualifying packages is public, naming any of the other 16 early would narrow down the four, so all 20 names are released together with the matching of IDs to names. No app sources, logs or transcripts are published in this version.

## 7. Run 1 and run 2

Every package was probed twice. Run 2 is scored; run 1 is kept in `results/probes_run1/`. Run 2 differs from run 1 because I edited test apps after seeing run-1 results (Addendum 4 §3): 20 cells changed. Nine `trailing_slash` cells were ERR in run 1 because my app did not register a slash route and the router answered 404 or redirected; the fix made them measurable (7 separate, 2 shared). In one package all 11 cells other than `query`, `case` and `slash` changed from separate to shared, because my own 60 s TTL was shorter than that package's default stale TTL, so every entry was stale and a background refresh changed the response; removing my TTL restored the package default. That second change moved a package toward "shared"; it is disclosed because it could matter.

## 8. Limits

- One researcher plus one AI; the AI also wrote the test apps and read the docs. No independent reviewer has checked the apps or the doc reading yet.
- Curated list-based sample, not random: packages found on five community 'awesome' lists, plus the quick-start filter. Ruby, PHP, .NET and Go were not covered (their registries were unreachable from my workspace).
- Default settings only. A package's non-default options can change every result; one package skips caching for anonymous callers by default, so all its probes read "not cached", and its non-default setting was not tested.
- Made-up apps test the package, not real deployments. Whether a real site is exposed depends on its routes, auth layer and CDN.
- One popular framework-bundled cache module was excluded because its quick-start is only on the framework's own documentation site. 151 of 201 Stage B exclusions rested on the package description alone.
- One Rust crate was tested one release candidate behind the latest, because the latest needs a newer compiler than available here.
- Measurement: the HEAD probe could not be measured for one package (no hit id replayed: ERR); one package's trailing-slash probe is ERR because its router treats both forms as one route.
- The doc reading is a judgement; see section 5.
