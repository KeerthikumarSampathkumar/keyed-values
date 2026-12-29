# Cache provenance detector: design

Keerthikumar Sampathkumar · public copy of the working design, 29 December 2026

Examples are limited to bugs that are publicly reported. Status lines reflect 29 December 2026.

## Summary

The detector reads the traces an AI app already sends and flags cache hits whose answer was made for a different context: another model, another caller, another system prompt, or an answer older than policy allows. Keyed Values finds these bugs in tests before release; the detector finds the ones that reach production, using data teams already collect.

It works at three levels, each needing a little more data:

1. **Model check (works today):** on a span marked as a cache hit, the requested model differs from the model that produced the answer. This needs only standard OpenTelemetry attributes.
2. **Context check (needs provenance):** the caller, tenant or system prompt of the request that *wrote* the cache entry differs from the request that *read* it. This needs the writer’s context, either from a stored-with-entry record or by joining writer and reader spans on the cache key.
3. **Age check (needs cache age):** the answer is older than the request’s freshness policy allows. This needs the entry’s age on a hit, which is the LiteLLM change offered on OpenTelemetry issue #927.

Each alert comes with evidence in the Keyed Values style: the writing request and the reading request side by side, showing exactly which context differs.

## Progress

Level 1 (rule R4) shipped in [Keyed Values 0.9.0](https://doi.org/10.5281/zenodo.25711545) on Dec 28, 2026 as `keyed_values.traces`; Levels 2 and 3 wait on cache provenance and age, which no cache exports yet.

| Plan step | Status | Where it stands |
| --- | --- | --- |
| 1 Level 1 rule and checker | Done | `python -m keyed_values.traces check`; plan written before the code; 38 acceptance tests in CI |
| 2 Test set from known bugs | Partly done | Cross-model cases done (GPTCache, Upstash, Higress, LiteLLM caching groups); cross-tenant cases wait for R1 and R2 |
| 3 Cache age and writer provenance in LiteLLM | Started | Cache age requested in [LiteLLM #62268](https://github.com/BerriAI/litellm/issues/62268) at the request of the OpenTelemetry [#927](https://github.com/open-telemetry/semantic-conventions-genai/issues/927) author; a contributor offered to implement it. Writer provenance not yet proposed |
| 4 Levels 2 and 3 in the checker | Not started | Depends on step 3 |
| 5 Measure false alarms | Partly done | Real LiteLLM 1.115.1 traces with mocked responses; no real provider or production run yet |
| 6 First users and the standard | Not started | After a real-provider run |

What the real traces taught:

- **Vendor cache flags.** LiteLLM’s built-in logging marks hits with `litellm.cache_hit`, not `gen_ai.response.cached`; the checker missed the hit until it read both. It also sets the flag to `false` on misses, where the convention says to leave it unset.
- **Inconsistent model names.** On hits LiteLLM records the requested model with its provider prefix (`openai/gpt-4o`), on misses without; the checker now ignores the prefix.
- **A blind spot in OpenInference.** Its LiteLLM spans record only the requested model, with no served model and no cache flag, so the cross-model hit cannot be seen by any tool reading them. Reported on 28 Dec as OpenInference issue #4939; triage reproduced it. A first fix PR (#4940) was closed unmerged; a replacement fix with an end-to-end caching-groups test is being prepared.
- **Dated names.** Providers answer under dated names, so normal pairs are learned from uncached calls; a real-provider run is still needed to confirm this works.
- **Model in the embedded text does not separate models.** In GPTCache 0.1.44’s default semantic setup, PR #719’s `last_content_with_model` sent 999 of 999 model-B requests to model A’s answer at the default threshold 0.8, for both model pairs; at 0.95, 766 of 999 (gpt-4o vs claude-3-5-sonnet) and 999 of 999 (gpt-4o vs gpt-4o-mini). Plan frozen before measuring; two runs identical ([results](https://github.com/KeerthikumarSampathkumar/keyed-values/blob/main/evaluation/semantic-scope/RESULTS.md), 29 Dec). For R4 this means semantic caches must check the model outside the embedding, and the trace check is needed even when a key function includes the model.
- **Cache age (R5 signal).** LiteLLM issue [#62268](https://github.com/BerriAI/litellm/issues/62268), opened 29 Dec at the OpenTelemetry #927 author’s request, asks LiteLLM to report a hit’s age. A live test on 1.115.1 found chat hits keep the original `created` (age can be estimated) while embeddings hits carry no timestamp. A contributor (Riyanshverma) offered to implement it. OpenTelemetry PR #928 (served-model guidance) has one maintainer approval and passes all checks.

Details: [evaluation/traces/RESULTS.md](https://github.com/KeerthikumarSampathkumar/keyed-values/blob/main/evaluation/traces/RESULTS.md).

## Signals

The OpenTelemetry GenAI conventions already define a cache-hit flag and both model names; they define nothing that says *who* or *what context* produced a cached entry, or how old it is. Checked against the [semantic-conventions-genai repository](https://github.com/open-telemetry/semantic-conventions-genai) at commit 56cac97 (24 Dec 2026); every attribute below is at Development status.

| Attribute | What it says | Used for | Status in the spec |
| --- | --- | --- | --- |
| `gen_ai.response.cached` | The whole response came from a response cache, exact or semantic; set only when certain, never set to `false` | Selects the spans to check | Defined |
| `gen_ai.request.model` | The model the request asked for | Level 1 | Defined |
| `gen_ai.response.model` | The model that generated the response | Level 1 | Defined; the rule for cached responses is proposed in [PR #928](https://github.com/open-telemetry/semantic-conventions-genai/pull/928) |
| `gen_ai.conversation.id` | Conversation, session or thread | Level 2 | Defined |
| `gen_ai.system_instructions` | The system prompt (opt-in content) | Level 2, compared as a hash | Defined |
| `user.id` or a vendor end-user attribute | The caller | Level 2 | General OpenTelemetry attribute; vendors vary |
| Cache key | Which entry was read or written | Joins writer and reader spans | Not defined; LiteLLM returns it as `cache_key` and the `x-litellm-cache-key` header |
| Cache entry age | Seconds since the entry was written | Level 3 | Not defined; floated as `gen_ai.response.cache.age` in [issue #927](https://github.com/open-telemetry/semantic-conventions-genai/issues/927) |

Two gaps decide the design. A cached span describes the request that read the entry, not the one that wrote it, so Level 2 needs either the writer’s context stored with the entry or a cache key on both spans. And no standard attribute carries age yet, so Level 3 waits on the LiteLLM change and a later attribute proposal.

## Rules

Five rules cover the three levels; the caller and tenant rules are the ones that mean a data leak, so they rank highest. Each rule fires only on spans with `gen_ai.response.cached = true`.

| Rule | Fires when, on a cache hit | Why it matters | Level | Severity |
| --- | --- | --- | --- | --- |
| R1 Caller | The writer’s caller differs from the reader’s | One user sees another user’s answer | 2 | Critical |
| R2 Tenant | The writer’s tenant, team or key scope differs from the reader’s | Cross-customer leak | 2 | Critical |
| R3 System prompt | The writer’s system-prompt hash differs from the reader’s | Answer made under other instructions or another assistant | 2 | High |
| R4 Model | `gen_ai.request.model` differs from `gen_ai.response.model`, and the pair is not on the team’s allowlist | Wrong model’s answer, as in the GPTCache, Upstash and Higress cases | 1 | Warning |
| R5 Age | The entry’s age exceeds the request’s `s-maxage` or the team’s policy | Stale answer after a model or data change | 3 | Warning |

The R4 allowlist matters: LiteLLM’s caching groups share answers between models on purpose, so a declared pair such as gpt-4o and gpt-4o-mini is reported as Info, not an alert. Each fired rule reports the writer and reader side by side, with the differing field named, and compares system prompts only as hashes so no prompt text leaves the trace pipeline.

## How it runs

The detector sits beside the trace pipeline, not in the request path, so it cannot slow or break the app and needs no access to the cache itself.

```mermaid
flowchart LR
    App["App or gateway<br/>(LiteLLM with a cache)"] -- spans --> Col["OTel Collector<br/>(spans, cache flag)"]
    Col -- export --> Back["Trace backend<br/>or OTLP JSON export"]
    Back -- read --> Det["Detector<br/>rules R1 to R5"]
    Det -- fires --> Alert["Alert + evidence<br/>writer vs reader"]
    Known["Known-bug traces<br/>from Keyed Values"] -. same trace format .-> Det
```

Level 1 needs no change to the app; Levels 2 and 3 need provenance and age from the cache.

It reads spans from the team’s trace backend or an OTLP JSON export; the known-bug test set uses the same format, so the same checker runs in CI against synthetic traces and in production against real ones.

## Prior work

A short scan of public material found tools that measure caching, but none that checks whether a cache hit belonged to the request it served. The scan covered vendor guides and comparison articles, not every product’s internals, so a feature inside a commercial tool may have been missed.

| Source | What it covers | Gap for this detector |
| --- | --- | --- |
| LLM observability guides ([Opslyft](https://www.opslyft.com/blog/llm-observability), [inference.net](https://inference.net/content/llm-observability-monitoring-production-deployments.md)) | Cache-hit indicators and hit rate, framed as cost and efficiency | Counts hits; never asks whose answer a hit returned |
| Tracing platforms (Langfuse, Arize Phoenix, Helicone, Datadog LLM) | Per-request traces with model, tokens, cost, cache flag | Store the data needed for Level 1 but ship no provenance rule |
| LiteLLM proxy | Returns the cache key on hits ([docs](https://docs.litellm.ai/docs/proxy/caching_controls)) | Key is there; writer context and age are not returned |
| OpenTelemetry [issue #927](https://github.com/open-telemetry/semantic-conventions-genai/issues/927) and [PR #928](https://github.com/open-telemetry/semantic-conventions-genai/pull/928) (amit70) | Proposes recording the real model on cached spans, so request vs response model becomes an alert | Level 1 only; caller, tenant and system prompt are out of scope |
| Web cache security research ([Golinelli, 2026 thesis](https://iris.unitn.it/retrieve/321462a9-e212-4e50-9525-62409b6397c6/phd_unitn_golinelli_matteo.pdf)) | Black-box detection of web cache deception and poisoning | Probes HTTP caches from outside; does not read application traces |

The closest idea is amit70’s model-mismatch alert, which this design adopts as Level 1 and extends to caller, tenant, system prompt and age.

## Relation to Keyed Values and Reasoned Freshness

The detector is the production half of the same idea: Keyed Values proves before release that a cache key covers what the result depends on, and the detector catches the cases that still reach users. Both report the same evidence, two requests that shared an entry but differ in a field the answer depends on.

|  | Keyed Values | Detector | Reasoned Freshness |
| --- | --- | --- | --- |
| When | In tests, before release | In production, from traces | In code, at the point of use |
| Question | Does the key include everything the result read? | Did a hit serve a request with different context? | Is this value too old to use here? |
| Needs code changes | Wraps the cached function | None for Level 1; a cache that records provenance for Level 2 | Values carry age |
| Evidence | Two inputs, same key, different results | Writer span and reader span, differing field named | Age against the bound |

Two pieces of shared work make the family stronger. The Keyed Values bug collection (45 fixed bugs) becomes the detector’s test set, replayed as traces. And the LiteLLM change that returns cache age (Level 3) can return the writer’s context in the same place, which is what Level 2 needs; so one upstream contribution serves Reasoned Freshness and the detector at once.

## Plan

Start with Level 1, which needs nothing from anyone else, then let the LiteLLM change unlock Levels 2 and 3. Each step ends with something testable.

1. **Level 1 rule and a small checker.** Write R4 as a ready-made query for common trace backends, plus a Python command-line checker that reads exported OpenTelemetry traces (OTLP JSON) and prints each alert with its evidence. Runs in GitHub Actions, so nothing needs installing locally.
2. **Test set from known bugs.** Turn Keyed Values cases into synthetic traces: the buggy version must fire the right rule, the fixed version must stay silent. Start with the cross-model cases (GPTCache, Upstash, Higress, LiteLLM caching groups) and the cross-tenant cases from the Keyed Values bug collection.
3. **Writer provenance in LiteLLM.** Alongside the cache-age change, return the writer’s scope with a hit (model, caller and tenant scope, system-prompt hash), so Level 2 works without joining spans. The cache-age half is requested in LiteLLM #62268; provenance would follow in the same place.
4. **Levels 2 and 3 in the checker.** Add R1, R2, R3 and R5; fall back to joining writer and reader spans on the cache key where a cache cannot return provenance.
5. **Measure false alarms.** Run on a real LiteLLM setup with caching groups declared, and record how many alerts the allowlist removes.
6. **First users and the standard.** Offer it to one team running a shared AI cache, then propose a cache-key or provenance attribute to OpenTelemetry next to [issue #918](https://github.com/open-telemetry/semantic-conventions-genai/issues/918), with the test-set results as evidence.

## Open questions

- **Sampling:** if traces are sampled, the span that wrote an entry may be dropped, so span joins miss. Provenance stored with the entry avoids this; is that enough, or is tail sampling of cache writes needed?
- **Semantic caches:** a semantic hit can be legitimate for a *similar* question, so R3 and R4 should compare scope fields only, never the question text. Which scope fields does each cache expose?
- **Privacy:** caller and tenant ids may be sensitive in traces; compare them as salted hashes inside the checker?
- **Naming:** whether OpenTelemetry would accept a provenance attribute, or prefer it to stay vendor-specific, is unknown until proposed.
- **Who pays:** observability vendors may want this as a built-in rule rather than a separate tool; test that with the first team before building more than Level 1.

## Sources

- [OpenTelemetry GenAI semantic conventions repository](https://github.com/open-telemetry/semantic-conventions-genai), commit 56cac97, 24 Dec 2026
- [Issue #927: Define gen_ai.response.model for cached responses](https://github.com/open-telemetry/semantic-conventions-genai/issues/927) and [PR #928](https://github.com/open-telemetry/semantic-conventions-genai/pull/928)
- [LiteLLM cache controls and the x-litellm-cache-key header](https://docs.litellm.ai/docs/proxy/caching_controls)
- LiteLLM source, `litellm/caching/caching.py` and `caching_handler.py`, main at 76997d2, 27 Dec 2026
- [Opslyft: LLM observability](https://www.opslyft.com/blog/llm-observability); [inference.net: LLM observability in production](https://inference.net/content/llm-observability-monitoring-production-deployments.md)
- [Golinelli: Security Implications of Web Caching, PhD thesis, 2026](https://iris.unitn.it/retrieve/321462a9-e212-4e50-9525-62409b6397c6/phd_unitn_golinelli_matteo.pdf)


---

This is a working design, drafted with an AI assistant (Claude). Rule R4 is implemented in `keyed_values.traces`; the other rules are proposals.
