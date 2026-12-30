# Stage 0 log (gateway and cache-library study)

Run at 2026-12-30T13:47:01Z from the committed copies of the scripts (repository commit fce6437, 2026-12-30T19:15:54+05:30). Tests re-run first: PASS 35 FAIL 0.
Lists were read at their pinned commits (the script refuses to run otherwise): L1 8900744d, L2 b8436c4d, L3 2c63ae91.

## Counts

| Step | Count |
|---|---|
| Links extracted from list sections (before de-duplication) | 307 |
| npm searches: keywords:semantic-cache / llm-cache / llm-gateway / ai-gateway (reported total = read) | 67 / 27 / 294 / 522 |
| npm packages with a GitHub repository link (before de-duplication) | 641 |
| Unique candidates after case-insensitive de-duplication | 847 |
| Of these: from lists only / npm only / both | 270 / 565 / 12 |
| Already seen (not screened) | 9 |
| Pending (to be cloned and screened) | 838 |

Links by source: L1 Self-hosted open source 77, MCP and agent gateways 27, Smart routing 17, China ecosystem 15, Enterprise and compliance 12, Kubernetes-native 10, Observability and cost 8, Local desktop 3, Prompt caching through a gateway 2, Top gateways 0; L2 Self-hosted alternatives 4; L3 LLMOps 90, Observability 37 (links per source, a repository can appear under several).
npm links by query: ai-gateway 362, llm-gateway 205, semantic-cache 57, llm-cache 17.

## Notes

- L1 "Top gateways (by stars)" yielded 0 links. It is a table whose rows point to other sections, so nothing is lost: those projects appear in the other sections.
- 9 of the 13 repositories in already_seen.txt appear among candidates (apache/apisix, berriai/litellm, langchain-ai/langchain, langgenius/dify, maximhq/bifrost, portkey-ai/gateway, tensorzero/tensorzero, upstash/semantic-cache, zilliztech/gptcache). The other 4 are not in any chosen list or search.
- Python printed a harmless DeprecationWarning from the extract script (positional maxsplit). No effect on results.
- The 7 raw npm result pages are kept outside the repository (about 1 MB). Their hashes are in npm_raw.sha256. They go into the archive package.
- Nothing has been cloned or read yet. Next: clone the 838 pending repositories (shallow, 600 MB cap) with the committed clone script, then screen.
