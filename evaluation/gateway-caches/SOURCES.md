# SOURCES.md: where candidates come from (frozen before any candidate repository is opened)

Written 2026-12-30. Applies PLAN.md section 3 and PLAN_ADDENDUM1.md.
No candidate repository has been opened. The lists below were cloned only to read their section headings and count their links.

## Selection criteria applied to lists (PLAN.md section 3, item 1)

A list qualifies if it is a public README or docs page on GitHub, lists LLM gateways, proxies or LLM/semantic caches as a category, and names projects in more than one language.

## Lists used (each pinned by commit)

| # | Repository | Commit | Commit date (UTC offset as recorded) | Sections used (matched by heading text, emoji ignored, and any dash suffix such as "— the money question" ignored) |
|---|---|---|---|---|
| L1 | cuihuan/awesome-ai-gateway | 8900744df66ae320ba8a638bea623efbf0ab1655 | 2026-12-30T09:34:18+00:00 | Top gateways (by stars); Self-hosted open source; Enterprise & compliance; China ecosystem; MCP & agent gateways; Smart routing & model selection; Prompt caching through a gateway; Observability & cost tracking; Kubernetes-native & inference infra; Local desktop gateways |
| L2 | howardpen9/awesome-ai-api-proxy | b8436c4d6b1eb147cd4429f390e7079762a7b3fe | 2026-12-09T21:51:06+08:00 | Self-hosted alternatives |
| L3 | tensorchord/Awesome-LLMOps | 2c63ae9107415f923d0463f92b5dd62ab34ab5ac | 2026-11-16T09:49:23+08:00 | Observability; LLMOps |

Sections of L1 not used: Cost-first; Minimum top-up; Free tiers; First-party gateways; Community relay watch-list; Test and audit a gateway; Latest evaluations; What's new; Recent releases; Essential reading; Guides & comparisons. Reason: hosted relays, price tables, news and auto-updated blocks, which are not open-source gateway code.
If a named section heading is not found exactly, the Stage 0 script records an error and does not guess.

## Lists considered and not used

- Hannibal046/Awesome-LLM, commit 538eed00fcb05634fd81a68e24397c620fdcd3e8 (2025-07-31T10:38:24+08:00). It does not list gateways or caches as a category (one mention of "cache" in the whole README). Fails the criteria.

## npm registry searches (PLAN_ADDENDUM1.md)

Queries: keywords:semantic-cache, keywords:llm-cache, keywords:llm-gateway, keywords:ai-gateway, paged to the full reported total. Raw JSON saved at Stage 0 and hashed in the clone log.

## Candidate extraction

1. From each used section, take every URL of the form https://github.com/OWNER/REPO.
2. Normalise: drop a trailing .git, any path after REPO, any query or anchor; ignore URLs whose owner is one of orgs, sponsors, topics, features, marketplace, settings, login.
3. De-duplicate case-insensitively on OWNER/REPO. Keep the original spelling.
4. Add npm results whose metadata gives a GitHub repository.
5. Record one row per candidate in candidates.csv with the source (list and section, or npm query) and the reason code for any exclusion.
