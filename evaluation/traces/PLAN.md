# Trace check (rule R4): plan, written before the code

Date: 28 December 2026. Written and committed before `keyed_values/traces.py`.

## What is being built

A checker that reads exported OpenTelemetry traces (OTLP JSON) and reports cache hits
(`gen_ai.response.cached = true`) whose answer came from a different model than the one requested
(`gen_ai.request.model` vs `gen_ai.response.model`). This is rule R4 of the cache provenance
detector design. Rules R1-R3 (caller, tenant, system prompt) and R5 (age) need data that caches do
not export yet and are out of scope here.

## Decisions fixed in advance

1. **Normal name pairs come from uncached calls.** Providers return dated names (a `gpt-4o`
   request is answered as `gpt-4o-2024-08-06`). A pair seen on an uncached span in the same input is
   normal and is not reported on a cached span.
2. **Allowed sharing is declared, not guessed.** `--allow-group a,b` declares models that share
   answers on purpose (LiteLLM caching groups). A hit inside one group is reported as `info`, not
   `warning`. A served name is matched to a group through the uncached pairs (a dated name counts as
   the model that produced it).
3. **A cached span missing either model name is reported as `info`** ("cannot check"), not ignored.
4. **Exit code 1** when any `warning` is found, so CI fails; 0 otherwise; 2 when a file cannot be read.
5. Standard library only; Python 3.9+.

## Test traces

Synthetic traces, modelled on public reports. They are not captured from the real systems.

| File | Models on the reports | Expected |
| --- | --- | --- |
| `gptcache_712_before.json` | claude request served a cached gpt-4o-mini answer | 1 warning |
| `gptcache_712_after.json` | claude request misses and is answered by claude | 0 findings |
| `upstash_2_before.json` | gpt-4o request served a cached gpt-3.5-turbo answer | 1 warning |
| `upstash_2_after.json` | gpt-4o request misses | 0 findings |
| `higress_5589_before.json` | gpt-4o request served a cached answer labelled `from-cache` | 1 warning |
| `litellm_caching_groups.json` | gpt-4o request served a gpt-4o-mini entry on purpose | 1 warning without `--allow-group`; 0 warnings and 1 info with `--allow-group gpt-4o,gpt-4o-mini` |
| `clean_dated_names.json` | hits on the same model, dated response names | 0 findings |
| `copied_model.json` | instrumentation copied the requested model onto a cross-model hit | 0 findings: known blind spot, recorded, not a pass |

## Pass bar

All rows above behave as expected. The `copied_model` row is expected to stay silent: it shows the
limit OpenTelemetry PR #928 addresses, and is reported as a limitation, not counted as a catch.

## Addendum, 28 December 2026: before the real-trace re-run

An exploratory run on real LiteLLM 1.115.1 traces (built-in OpenTelemetry logging, Router with
caching groups, mock responses; script `litellm_real_scenario.py`, spans saved unchanged as
`tests/traces/litellm_real_caching_groups.json`) found that the checker, as released, reports
nothing:

1. LiteLLM marks a hit with `litellm.cache_hit`, not `gen_ai.response.cached`, so no span counted as a hit.
2. On hits, `gen_ai.request.model` carries the provider prefix (`openai/gpt-4o`); on misses it does not (`gpt-4o`).

Changes decided before re-running: treat `litellm.cache_hit = true` as a cache hit (more vendor flags
via `--cache-flag`); treat a request name `provider/X` as the model `X` when matching names,
baselines and groups.

Expected on the real trace after the change: 1 warning (the `gpt-4o` request served by the
`gpt-4o-mini` entry); the same-model hit silent; with `--allow-group gpt-4o,gpt-4o-mini`, 0 warnings
and 1 info.
