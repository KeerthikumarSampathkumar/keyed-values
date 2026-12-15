# Third bug set: method (written 14 December 2026, after 0.3 was frozen and before any candidate was looked at)

## Why

All 35 earlier bugs are now design cases: 0.2's design used the first 21, and the 0.3 witness rule
was chosen after seeing the 14 held-out results. 0.3 must be judged on bugs it has never seen.

## Library under test

`keyed_values/core.py` and `keyed_values/__init__.py` as hashed in `FROZEN_v03.sha256`. If either
changes, scoring is refused.

## Where candidates come from

Open-source projects that are **not** among the 12 projects of the first 35 bugs, so the set is new
in both bugs and code bases. They are chosen for having multi-user, multi-tenant or LLM caching:

| Project | Why it has shared caches |
| --- | --- |
| saleor/saleor | multi-channel e-commerce API, cached prices and permissions |
| apollographql/apollo-server | GraphQL response cache with per-user scope hints |
| TryGhost/Ghost | members and public content caching |
| outline/outline | multi-team wiki |
| langchain-ai/langchain | LLM response caches |
| run-llama/llama_index | LLM and embedding caches |
| apache/superset | per-user dashboard and query caches |
| getredash/redash | query result caches |
| mastodon/mastodon | per-user timelines and page caches |
| n8n-io/n8n | multi-user workflow tool |

A project that cannot be cloned within 10 minutes is skipped, and the skip is recorded.

## Selection rule

1. **Candidates.** Commits whose message matches, case-insensitively, `cache.?key`, `vary`, or
   `cache` together with one of `user`, `tenant`, `scope`, `leak`, `isolat`, `permission`,
   `private`, `locale`, `language`, `auth`, `session`, `role`. All commits from 1 January 2023 to
   the clone date are searched, newest first.
2. **Inclusion,** judged by reading the commit's diff and message. Include a commit only if:
   - before the fix, one caller could be served a cached result computed for another caller or
     another variant, because the key (or the decision to cache) ignored an input the result
     depends on; and
   - the fix makes the key cover that input, or stops caching the result.
3. **Exclusion.** Exclude a commit if it is about:
   - invalidation or staleness (data changed after caching);
   - performance only;
   - asset cache-busting;
   - test-only changes;
   - reverts.
4. **Limits.** At most 3 per project, newest first. Stop at 15 bugs, or when candidates run out.
5. **Recording.** Every candidate whose diff was read is recorded as included or excluded, with a
   one-line reason, in `third_set.json` before any case is converted.

## Conversion

Same as the earlier sets: each bug is re-expressed in Python with the before and after key and
computation, one ordinary call (`single`) and one pair of calls (`pair`). The conversion is written
from the commit alone, before scoring.

## Pass bar for 0.3 (fixed now)

- **Caught:** at least 80% of the third set, counting single-call and pair catches.
- **False alarms:** at most 1 per 10 fixed versions, rounded up (for example, at most 2 on 15 fixes).
- **Baselines:** more bugs caught than the better pattern rule.
- **Earlier 35:** no bug lost compared with 0.2.
- **Kill:** fewer than 60% caught, or not better than the pattern rules.

## Known limits of this set

The same author selects and converts the bugs. An independent conversion of a sample is still
planned.
