# Plan: of the 171 cache-scope advisories, which are still open on the latest release?

Written 2026-12-29, before any registry lookup or reproduction attempt of this study. Folder: `evaluation/open-cases/` in `KeerthikumarSampathkumar/keyed-values`. Frozen by hash (`PLAN.sha256`) and committed before scripts are written; scripts and tests are hashed and committed before the run. Never edited after hashing; changes go in numbered addenda that say whether they were written before or after a result.
Authors: Keerthikumar Sampathkumar with Claude (an AI assistant made by Anthropic). Claude writes the scripts, runs them, reads and judges; the researcher directs, sends anything to anyone, and publishes. No second rater.
Scope: this folder only. Builds nothing in `keyed_values/`.

## 1. Questions
1. **Status.** For each npm and PyPI package in the extended set of 171 key-omission or shared-cache advisories (`evaluation/advisory-extension/results/ks_extended.csv`, DOI 10.5281/zenodo.25720912), is the latest stable release still inside a vulnerable range of the advisory?
2. **Reason.** For those that are, why: advisory data not updated after a fix, a branch that is no longer supported, a project that is abandoned, a maintainer decision not to fix, or genuinely unfixed?
3. **Reproduction.** For the genuinely unfixed and maintained ones, does the advisory's own described scenario still reproduce on the latest release, in a made-up local app?

## 2. What this study can and cannot do
- Every case here is already a public advisory. Maintainers were told by whoever published it. Finding that one is still open is a status fact, not a new vulnerability, and needs no private disclosure for that fact.
- It cannot find new vulnerabilities. A reproduction that goes beyond what the advisory describes (a variant, a regression of a claimed fix, another input) is out of scope for the plan; if one turns up it follows section 7 and is not counted in any rate here.
- Only npm and PyPI are reachable from my workspace (package registries); the other ecosystems (Packagist 25, Go 22, Maven 11, NuGet 6, crates.io 4, RubyGems 4, GitHub Actions 1 advisories) are logged as `registry not reachable` and are not claimed. The studied population is the 98 advisories whose ecosystem is npm (58) or PyPI (40), in 59 distinct packages (102 advisory-package pairs).

## 3. What was already seen (stated before the plan was frozen)
- The 171 advisories, their labels, kinds and omitted inputs are published (the extension study).
- A spike on the pinned advisory database (`github/advisory-database` commit `df91aad44a430352511d51e3ffd36889f47f3d86`) counted advisories with at least one affected entry that has no `fixed` event: 11 of 171 (centrifugo, `@angular/common` twice, wger, spring-webflux/webmvc, async-http-client, ms-swift, pion/dtls, django-cms, `@nx/azure-cache`, concrete5). Of these, the npm and PyPI ones are: `@angular/common` GHSA-p297-fm68-3q8c and GHSA-q6f4-qqrg-jv6x, wger GHSA-42cr-w2gr-m54q, ms-swift GHSA-prfw-69r3-wqxf, django-cms GHSA-m7hp-ffpv-6jhv, `@nx/azure-cache` GHSA-rrr2-jcr8-7q3x. Nothing else about their current status was looked up.
- No registry lookup of latest versions and no reproduction has been done.

## 4. Part A: status of the latest release (mechanical)
- **Population:** every row of `ks_extended.csv` whose `ecosystems` is exactly `npm` or `PyPI`, and every package named in its `packages` column of that ecosystem: one (advisory, package) pair each.
- **Source of ranges:** the advisory's JSON in the pinned database commit (`affected[].ranges[].events`: `introduced`, `fixed`, `last_affected`, plus `versions` lists). Withdrawn advisories are logged and not classed.
- **Latest stable release:** from the registry on the day of the run (npm `dist-tags.latest`; PyPI `info.version`, not yanked), date recorded. Pre-releases are not used.
- **Class per pair:** `FIXED_LATEST` (the latest release is outside every range of that package); `OPEN_LATEST` (inside at least one range); `UNKNOWN` (versions not parseable, package not on the registry, or the registry returns no latest); `WITHDRAWN`.
- **Deprecation and activity signals (recorded, not used to class):** npm `deprecated` message on the latest version; PyPI classifier `Development Status :: 7 - Inactive` or an "archived" or "no longer maintained" phrase in the project description; date of the latest release.
- Version comparison: npm with semver, PyPI with PEP 440 (`packaging`). A range that cannot be evaluated is `UNKNOWN`, never guessed.

## 5. Part B: reasons and reproduction (hand work)
- **B1, reasons.** Each `OPEN_LATEST` pair is read by hand (advisory page text and its linked fix, release notes or issue) and given one reason: `DB_STALE` (a fix is in the latest release but the advisory's range does not say so), `EOL_BRANCH` (only an unsupported branch remains vulnerable, the latest release is not actually affected by the advisory's description), `ABANDONED` (no release for 2 years or deprecated or inactive), `WONTFIX` (maintainer states no fix will be made), `UNFIXED` (none of those), `X` (cannot tell).
- **B2, reproduction.** For every `UNFIXED` pair, up to 10 (a seeded shuffle with seed 20261229 of the pair identifiers sorted alphabetically, if more than 10): install the latest release from the registry in a clean virtual environment or `npm` directory on my workspace, build a made-up minimal app that exercises the advisory's own described scenario with two callers that differ in the one named input, and record whether the second caller gets the first caller's value (leak), or attacker-chosen input is served to others (poison). Result: `reproduces`, `does_not_reproduce` (the described scenario no longer behaves as the advisory says), or `cannot_set_up` (needs a service, a licence or hardware I do not have).
- Nothing is run against anyone's deployment. Only the released package from the registry on my workspace.

## 6. Written expectations (my estimates, before the run)
| Expectation | Probability |
|---|---|
| Part A: the 98-advisory population gives at least one `OPEN_LATEST` pair | 55% |
| At least 3 `OPEN_LATEST` pairs | 30% |
| At least 10 `UNKNOWN` pairs (parsing or registry limits) | 35% |
| Among the six listed no-fixed-event npm and PyPI advisories, at least 4 are `OPEN_LATEST` | 40% |
| Among `OPEN_LATEST` pairs, the most common reason is `DB_STALE` or `EOL_BRANCH` rather than `UNFIXED` | 70% |
| At least one `UNFIXED` pair | 40% |
| At least one B2 `reproduces` | 20% |
| At least one B2 reproduction on a maintained project (release in the last 12 months) | 12% |
| A finding beyond what the advisory describes (variant, regression) | 5% |

## 7. Conduct and disclosure
- Facts about already-public advisories (this is the only kind of result counted here) are stated in the results. Nothing is sent to maintainers by me. If the researcher chooses to comment on an existing public issue or advisory, the reproduction must not need my tool.
- Anything beyond the advisory's own description (a variant, a regression of a claimed fix, another input) goes first and only to the project's private channel (security contact or private advisory) with a reproduction that does not use my tools and a 90-day disclosure period. It is recorded in the results only as "one item reported privately", with no detail, until disclosed.
- No test against live sites or services; no credential or personal data is touched.
- Counts of fewer than 3 are reported as counts, not rates. Rates come with a 95% Wilson interval.

## 8. Usability bar
The study is useful for credit if Part A classes at least 60 of the 102 population pairs (not `UNKNOWN`) and every `OPEN_LATEST` pair has a reason. It does not need to find open cases: "at most N still open" is a result. If more than 40% are `UNKNOWN`, the study reports itself as inconclusive on status.

## 9. Limits stated in advance
One researcher plus one AI selected, read and judged; no second rater. 98 of 171 advisories (npm and PyPI only); the others are not covered and no claim is made about them. The reasons in B1 are judgements from public text. "Reproduces" is for a made-up app and the advisory's own scenario, not the project's deployments. The latest release on the run day is a snapshot. The advisory database may lag fixes, which is one of the reasons the study looks for.
