# Verification record

On 14 December 2026, every factual claim this project depends on was re-checked against primary
sources. The checks used git history from the projects' own repositories, vendor advisories and
first-hand statements. Each item is marked **confirmed**, **corrected** or **not verified**.

## 1. The 35 real bugs

All 35 commits (21 design-set and 14 held-out) were looked up in local clones of the projects'
own repositories with `git log -1 <sha>`. Script: `/tmp/verify_commits.py`; the method can be
reproduced with any clone.

| Check | Result |
| --- | --- |
| Commit exists in the project's history | 35 of 35 |
| Commit title matches the title recorded in `cache_scope_bugs.json` / `heldout.json` | 35 of 35 |
| Commit date matches the recorded date | 35 of 35 |
| Commit changes cache or cache-key code (files listed with `git show --name-only`) | 35 of 35 (e.g. `caching.py`, `get-cache-key.ts`, `anonymous_cache.rb`, `cache.py`, `cache-handler.js`, `fetch.ts`, `SemanticCacheAdvisor.java`) |

One earlier correction is still in force. The Tandoor fix is commit 1285f5009, not 395f752, as
recorded in CACHE_SCOPE_BUGS.md.

### Third set (10 more bugs, added after 0.3)

The 10 third-set commits (Superset, Mastodon, Outline, Ghost, n8n) were checked the same way: each
exists in its project's history, and its title and date match `third_set.json`.

## 2. Advisory and CVE numbers quoted in this repository

| Claim | Source checked | Result |
| --- | --- | --- |
| Django c0b7e5e4 is CVE-2026-113593 | commit title | confirmed |
| Django 6e365f8d is CVE-2026-48588 | commit title | confirmed |
| Django 42aa0b33 (HO-08) is CVE-2026-48587 | commit title | confirmed |
| undici caf6194 (HO-11) is CVE-2026-85152 / GHSA-vp8m-p9jh-q5pm | commit message | confirmed |
| Spring AI be53309 says "the system prompt no longer contributes to the context hash" | commit message | confirmed |

## 3. The flagged fixed version (SPRINGAI-2)

The checker flags Spring AI's second fix (be53309), as described in the results files. The project's
maintainers have been contacted privately. This section will be completed after they respond.

## 4. Incidents cited in conversation

| Claim | Result |
| --- | --- |
| Steam, 25 December 2015: users saw other users' account pages because of caching | **confirmed.** Valve's statement of 30 December 2015 says a caching configuration deployed during a DoS attack incorrectly cached traffic for logged-in users, and store pages for about 34,000 users may have been seen by others. The cause was a CDN rule, not application code. Keyed Values works in application code, so it would apply to the equivalent bug inside an app, not to that CDN rule itself. |
| ChatGPT, 20 March 2023 | **confirmed, and out of scope as stated before.** OpenAI's postmortem traces it to a redis-py connection-corruption bug, not a cache-key bug. |
| LiteLLM cross-user semantic cache leaks in 2026 | **confirmed.** CVE-2026-89032 (CVSS 8.7, published 25 September 2026): a tenant isolation bypass in LiteLLM's semantic cache. Not verified: which commit in this study, if any, is that CVE's fix. The study's LiteLLM cases are matched to commits, not to CVEs. |
| More bugs of the same class found during this check (not in the study) | Kubeflow Pipelines CVE-2026-88982 (cache key without the Kubernetes namespace, fixed in 2.18.0). The OWASP Web Cache Security Cheat Sheet now lists "cross-tenant leakage: an application cache omits the tenant or authorization context from its key". |
| AWS outage, October 2025 | Cited earlier for the retry-safety idea, not for Keyed Values. Not re-verified here. |

## 5. Numbers in RESULTS files

All 0.1 and 0.2 results were re-run from a clean copy of the repository on 14 December 2026:
- unit tests: 28/28 pass;
- both real-bug scorers: they check the frozen hashes, then reproduce the published numbers exactly;
- randomised tests: 10,000 programs per setting.

## 6. What this does not rule out

- **Conversion fidelity.** Each bug was re-expressed in Python by the same author (with Claude).
  The commits are real and the code changed is cache code. A conversion could still simplify a
  bug in a way that makes it easier to catch.
- **The cure is independent checking.** Someone else should convert a sample of the cases from
  the commits alone, and the results should be compared. This is the most important missing
  check.
