# Addendum 1 to PLAN.md (2026-12-30)

Written after the Part A scripts and their tests, and before any registry lookup of this study and before any reproduction. `PLAN.md` is unchanged.

1. **Part A scripts are frozen now; Part B scripts are not.** Part B1 (reasons) is hand reading. Part B2 (reproduction) needs a different small script for each package, so those are written after Part A and B1 are done; each one is saved in `results/repro/` and its sha256 is listed in `results/REPRO_HASHES_before_running.sha256` before it is run, and the results say so.
2. **Latest stable release.** For npm this is `dist-tags.latest` (a pre-release tagged latest, if any, is compared by the semver pre-release rules); for PyPI it is `info.version`. The date is the registry's upload time. A latest release whose files are all yanked is recorded in `registry_error` and classed by version anyway.
3. **Signals.** `deprecated` is the npm deprecation message of the latest version. `inactive` for PyPI is the classifier `Development Status :: 7 - Inactive` or one of the phrases "no longer maintained", "unmaintained", "archived", "deprecated" in the summary or the first 4,000 characters of the description. These are recorded only; they do not change the class.
4. **Ranges.** `limit` events are ignored; `versions` lists count as affected only for the latest version itself.
5. **Registry cache.** `a_status.py` writes the registry answers to `registry_cache.json` so the run can be re-tabulated without a second lookup; the cache is part of the results.
