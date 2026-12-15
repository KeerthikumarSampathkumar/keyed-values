# Keyed values: kill-test results

14 December 2026. Method fixed before verification: [METHOD.md](COLLECTION_METHOD.md). Every commit below was confirmed to exist in a clone of the project's history and its diff was read; raw data in [cache_scope_bugs.json](cache_scope_bugs.json).

## Verdict: pass

**21 qualifying fixed bugs from 11 projects** (pass mark: 15 from 6). 11 are security issues (data or permission crossing users, tenants, sites or spaces); the rest serve wrong results. 19 of the 21 fixes date from 2025–2026.

| # | Project | Fix commit | Date | Cache | What the key left out | Impact | Advisory |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | BerriAI/litellm | [16db51e2c](https://github.com/BerriAI/litellm/commit/16db51e2cfc2) | 2026-09-03 | LLM semantic cache | end-user identity (all users behind one virtual key shared a bucket) | security | CVE-2026-89032 |
| 2 | BerriAI/litellm | [214d299cc](https://github.com/BerriAI/litellm/commit/214d299cccd3) | 2026-12-08 | LLM response cache | image generation/edit settings | correctness | - |
| 3 | BerriAI/litellm | [931d756ac](https://github.com/BerriAI/litellm/commit/931d756ac284) | 2026-11-23 | LLM response cache | extra_body request fields | correctness | - |
| 4 | directus/directus | [7ba4efb97](https://github.com/directus/directus/commit/7ba4efb97525) | 2026-06-10 | HTTP response cache (app) | share token scope | security | CVE-2026-61836 / GHSA-c6w9-5g5j-jh2p |
| 5 | directus/directus | [9b82d1284](https://github.com/directus/directus/commit/9b82d1284836) | 2026-04-15 | HTTP response cache (app) | custom query parameters | correctness | - |
| 6 | django-cms/django-cms | [450c700e3](https://github.com/django-cms/django-cms/commit/450c700e3bea) | 2026-09-15 | permission cache | site | security | GHSA-m7hp-ffpv-6jhv |
| 7 | django-cms/django-cms | [8758714b8](https://github.com/django-cms/django-cms/commit/8758714b865f) | 2026-06-08 | page cache | headers that plugins declared they vary on | correctness | - |
| 8 | discourse/discourse | [71d7e3e54](https://github.com/discourse/discourse/commit/71d7e3e547ef) | 2026-09-09 | app cache (query results) | viewer's visibility scope | security | - |
| 9 | discourse/discourse | [5e9779d4c](https://github.com/discourse/discourse/commit/5e9779d4cd41) | 2026-09-04 | app cache (user summary) | automatic-translation choice (cookie) | correctness | - |
| 10 | discourse/discourse | [db632fd44](https://github.com/discourse/discourse/commit/db632fd44482) | 2026-08-05 | anonymous page cache | Referer reflected in the body (embed routes) | security | - |
| 11 | TandoorRecipes/recipes | [1285f5009](https://github.com/TandoorRecipes/recipes/commit/1285f5009aa1) | 2026-10-23 | permission cache | active space | security | GHSA-29pm-4vh2-f8mp |
| 12 | spring-projects/spring-ai | [7b30b5009](https://github.com/spring-projects/spring-ai/commit/7b30b500943b) | 2026-02-02 | LLM semantic cache | system prompt | correctness | - |
| 13 | spring-projects/spring-ai | [be5330988](https://github.com/spring-projects/spring-ai/commit/be5330988926) | 2026-09-24 | LLM semantic cache | user / principal scope | security | CVE-2026-59417 |
| 14 | nodejs/undici | [1f57375c4](https://github.com/nodejs/undici/commit/1f57375c4a69) | 2026-04-21 | HTTP client cache | query string (when path undefined) | correctness | - |
| 15 | nodejs/undici | [26c42c259](https://github.com/nodejs/undici/commit/26c42c259887) | 2026-10-31 | HTTP client cache | credential on redirected request (shared/private) | security | - |
| 16 | arthurfiorette/axios-cache-interceptor | [6e2e8dc9c](https://github.com/arthurfiorette/axios-cache-interceptor/commit/6e2e8dc9c294) | 2025-12-27 | HTTP client cache | request headers named by Vary (e.g. Authorization) | security | CVE-2025-69202 / GHSA-x4m5-4cw8-vc44 |
| 17 | nuxt/nuxt | [3bde91439](https://github.com/nuxt/nuxt/commit/3bde91439a0b) | 2023-10-02 | memoised fetch (useFetch) | request headers | correctness | - |
| 18 | nuxt/nuxt | [5d545d544](https://github.com/nuxt/nuxt/commit/5d545d5443f1) | 2026-11-20 | memoised fetch (useFetch) | falsy request body values | correctness | - |
| 19 | django/django | [6e365f8d0](https://github.com/django/django/commit/6e365f8d01f2) | 2026-06-11 | HTTP response cache (framework) | session cookie being set (shared/private) | security | CVE-2026-48588 |
| 20 | django/django | [c0b7e5e4e](https://github.com/django/django/commit/c0b7e5e4e454) | 2026-10-21 | HTTP response cache (framework) | difference between a missing and an empty header | security | CVE-2026-113593 |
| 21 | strapi/strapi | [0c2aa6d5b](https://github.com/strapi/strapi/commit/0c2aa6d5bcde) | 2023-03-03 | client query cache | default (locale) params | correctness | - |

Notes on individual cases are in the JSON (`note`): four advisory links are inferred from date and content rather than stated in the commit, and the LiteLLM fix is opt-in.

## What the cases say about the design

1. **Most omissions are not identity.** 9 of the 21 omitted inputs are user, tenant, role, site, space or credential; 12 are request details: query parameters, body values, headers, image settings, `extra_body`, a system prompt, a translation cookie, the Referer, locale parameters. A rule that checks for `tenant_id` in the key would, at best, address the first group. A checker that tracks what the cached computation actually read covers both. (Hypothesis to test when building: run a pattern rule and the checker on all 21.)
2. **Many bugs are inside caching libraries and frameworks** (undici, axios-cache-interceptor, Django, Nuxt, Directus, Spring AI, LiteLLM). So the checker must work for code that *builds* keys, not only code that calls `cache.set`: the key-building function must cover what the cached computation can depend on.
3. **Two cases are shared-versus-private decisions** (undici 26c42c2, Django 6e365f8d): a response depending on a credential or a new session cookie was stored in a shared cache. The design needs an explicit `private` dependency that blocks shared caching.
4. **One case is a key collision** (Django c0b7e5e4: a missing header and an empty header hashed alike). Keys must be built injectively; the checker can require a key-encoding helper rather than string concatenation.
5. **LLM semantic caches are a cluster** (LiteLLM, Spring AI: 4 cases in 2026). This supports the wedge chosen in STRESS_TEST.md.

## Leads not verified (not counted)

- Next.js [6b12c60](https://github.com/vercel/next.js/commit/6b12c60c61ee80cb0443ccd20de82ca9b4422ddd) (CVE-2025-57752, image optimisation cache key confusion): the page could not be fetched (fetch-service rate limit) and the repository was too large to clone here.
- Next.js November 2026 advisories on Cache Components (GHSA-mfr8-8qww-v76h, GHSA-vc7v-qv4w-wrv8).
- LiteLLM CVE-2026-35030 (OIDC userinfo cache key collision).
- Django 65acb3cc and 8acd0007 (delimiter collisions in vary keys), c79bdfc1 (`Vary: *`), 7f6e9b55 (missing Vary with session cookie).
- Wagtail b5a631bf and 4c76ed31 (Vary on X-Requested-With and Accept).

## Correction

- 14 December 2026, during conversion: the Tandoor entry first cited commit 395f752, which reworked the cached permission check but still keyed it by user only. The fix that adds the active space to the key is 1285f5009. The bug itself is unchanged.

## Caveats

- One person selected and judged the cases (as with Reasoned Freshness); the JSON lets anyone re-check them.
- Discourse and LiteLLM contribute three cases each; no project contributes more.
- This shows the bug class is real and frequent. It does not yet show the checker would catch these: that is the next step (convert the cases with the same before/after method as Reasoned Freshness).
