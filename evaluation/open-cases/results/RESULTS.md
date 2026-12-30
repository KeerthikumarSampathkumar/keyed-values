# Results: of the 171 cache-scope advisories, which are still open on the latest release?

Run 2026-12-30 from a fresh clone of `keyed-values` at commit `b41e6b9` (plan committed 13:04 IST, scripts and addendum 13:10 IST; hashes verified; tests pass). Authors: Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic): Claude wrote the scripts, ran them, read the cases and judged; the researcher directs, sends anything to anyone and publishes; no second rater. Advisory database pinned at `df91aad44a430352511d51e3ffd36889f47f3d86`; registry answers taken on 2026-12-30 (`registry_cache.json`).

## Part A: status of the latest stable release
Population: 98 advisories whose ecosystem is npm (58) or PyPI (40): 102 advisory-package pairs in 59 packages. Not covered (registry not reachable from my workspace, no claim made): Packagist 25, Go 22, Maven 11, NuGet 6, crates.io 4, RubyGems 4, GitHub Actions 1.

| Class | Pairs |
|---|---|
| FIXED_LATEST | 99 |
| OPEN_LATEST | 3 |
| UNKNOWN | 0 |
| WITHDRAWN | 0 |

3 of 102 pairs (2.9%; Wilson 95% 1.0% to 8.3%; pairs in one package are not independent). The six advisories I knew in advance had an entry with no fixed version (plan section 3): 4 of them (`@angular/common` twice, ms-swift, `@nx/azure-cache`) are fixed on the latest release (the unfixed entries are older branches); 2 (wger, django-cms) are open. Recorded signals: 2 pairs' latest npm version is deprecated (apollo-server-core, `@nx/azure-cache`; both FIXED_LATEST), 3 PyPI pairs carry an inactivity phrase (DIRAC twice, rdiffweb; all FIXED_LATEST); 5 pairs have a latest release older than 2025.

## Part B1: why the three are open (`b1_reasons.csv`)
| Advisory | Package | Latest | Reason | What I found |
|---|---|---|---|---|
| GHSA-m7hp-ffpv-6jhv | django-cms | 5.1.3 (2026-09-23) | UNFIXED | `last_affected` is 5.1.3, the latest release; the key function in the 5.1.3 wheel still omits the site. The advisory (published 2026-12-08) links a fix commit that is in no release yet. |
| GHSA-ffp3-3562-8cv3 | praisonaiagents | 1.12.0 (2026-12-25) | DB_STALE | The advisory's fixed version 4.5.128 is the number of the separate PraisonAI release and was applied to praisonaiagents, whose versions are 1.x. The 1.12.0 wheel builds the approval key from the tool name and the call's arguments, which is what the fix asked for. |
| GHSA-42cr-w2gr-m54q | wger | 2.1 (2022-10-11) | ABANDONED (on PyPI) | PyPI has had no release since 2022. The 2.1 sdist contains none of the routine API code the advisory describes (0 of 453 Python files), so the advisory's range names a release that never had the bug. |

## Part B2: reproduction (`repro/`)
- **django-cms 5.1.3: reproduces.** Made-up two-site project, `CMS_PERMISSION=True`, a staff user with page permissions on site A only, locmem cache, sqlite. With a cold cache, asking about site B alone gives False (control). After asking about site A (True), asking about site B gives True. This is the advisory's own scenario on the latest release; the maintainers published the advisory and have a fix commit; nothing is new.
- **wger 2.1: does not reproduce** (the code is absent from the released package).
- praisonaiagents: not attempted (not UNFIXED).
- Development note: the django-cms script was run several times while I debugged its setup (a missing dependency, then a missing model permission on the made-up user) before the final version; the scenario and the pass condition were not changed. The hashes in `REPRO_HASHES_before_running.sha256` are of the final scripts; the final outputs are in `repro/*_output.txt`.

## Written expectations against outcome
| Expectation (plan section 6) | Said | Outcome |
|---|---|---|
| At least one OPEN_LATEST pair | 55% | **Hit** (3) |
| At least 3 OPEN_LATEST pairs | 30% | **Hit** (exactly 3) |
| At least 10 UNKNOWN pairs | 35% | **Miss** (0) |
| At least 4 of the six listed advisories OPEN_LATEST | 40% | **Miss** (2) |
| The most common reason is DB_STALE or EOL_BRANCH rather than UNFIXED | 70% | **Miss** (one DB_STALE, one ABANDONED, one UNFIXED) |
| At least one UNFIXED pair | 40% | **Hit** (django-cms) |
| At least one B2 `reproduces` | 20% | **Hit** (django-cms) |
| At least one B2 reproduction on a project with a release in the last 12 months | 12% | **Hit** (django-cms) |
| A finding beyond what an advisory describes | 5% | **Did not occur** |

5 of 9 hit, 4 did not. Usability bar (at least 60 classed pairs, at most 40% UNKNOWN, every OPEN pair has a reason): met.

## What this shows
Among 98 published cache-scope advisories in npm and PyPI, 96 are fixed on the latest release, one (django-cms) is not yet fixed in a release though the maintainers have a fix commit, and two (praisonaiagents, wger) are advisory-database range errors, not live bugs. Real, unfixed, maintainer-unaware cases are not in this set: every case was already public and known to its maintainers. The study does not find anything to report privately.

## What it does not show
Nothing about the 73 advisories in other ecosystems. Nothing about unreported bugs, variants or regressions of claimed fixes; that would be a different study. "Latest stable release on the day" is a snapshot, and a fix committed but not released (django-cms) counts as open here. The reasons are my judgements from public text and code of three packages. One researcher plus one AI read and judged; no second rater and no peer review.

## Possible follow-ups (decided by the researcher, nothing was sent)
The two database range errors could be reported as corrections to the GitHub Advisory Database through its public edit process, with the evidence above. This is optional and independent of this study.
