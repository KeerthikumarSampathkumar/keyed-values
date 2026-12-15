# Keyed values: bug collection method (fixed before verifying any case)

Date: 14 December 2026. Purpose: the kill test for idea 1. Are there at least 15 clean, real,
already-fixed bugs where a cached value depended on something its cache key left out?

## A case qualifies if all hold

1. **Key omission.** A value (response, query result, permission decision, rendered page, LLM
   answer, token lookup) was stored in a cache under a key that did not include some input the
   value depended on (user, tenant, role, site/space, auth header, locale, argument), so a
   later lookup in a different context could get it. Also counted, tagged *shared/private*:
   code that wrongly declared a context-dependent value as shareable (e.g. a private response
   stored in a shared cache).
2. **Fixed in code.** A public fix commit or merged PR exists in the project that had the bug,
   and its diff changes the key, the cacheability decision, or what the cached computation reads.
3. **The bug reached code that ran** (not only docs, tests or examples).

## Excluded

Pure cache invalidation or staleness (that is freshness), HTTP request smuggling or CDN
configuration with no application code fix, cache side channels (timing), unfixed reports,
and fixes where the advisory names the bug class but no commit can be identified.

## Recording

For each case: project, commit URL (verified to exist in a clone of the project's default
history), advisory if any, what the key left out, and a tag: *app cache*, *HTTP cache*,
*memoization*, *permission cache*, *LLM semantic cache*, *shared/private*.

## Pass mark

15 or more qualifying cases from at least 6 projects: proceed to build. Fewer: report honestly
and switch to retry safety, as agreed in STRESS_TEST.md.
