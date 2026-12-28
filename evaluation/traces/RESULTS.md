# Trace check (rule R4): results

Date: 28 December 2026. Plan: [PLAN.md](PLAN.md), written before the code.
Re-run: `python3 evaluation/traces/make_traces.py && python3 tests/test_traces.py`

## Outcome

All rows of the plan behave as expected. After the real-trace runs the acceptance tests pass 38/38.

| File | Expected | Observed |
| --- | --- | --- |
| `gptcache_712_before.json` | 1 warning | 1 warning: claude-3-5-sonnet request served gpt-4o-mini-2024-07-18 |
| `gptcache_712_after.json` | 0 findings | 0 |
| `upstash_2_before.json` | 1 warning | 1 warning: gpt-4o request served gpt-3.5-turbo-0125 |
| `upstash_2_after.json` | 0 findings | 0 |
| `higress_5589_before.json` | 1 warning | 1 warning: gpt-4o request served `from-cache` |
| `litellm_caching_groups.json` | 1 warning; with `--allow-group gpt-4o,gpt-4o-mini`: 0 warnings, 1 info | as expected |
| `clean_dated_names.json` | 0 findings | 0 (dated names learned from uncached calls) |
| `copied_model.json` | 0 findings (blind spot) | 0: not a catch |

## What this does and does not show

- **Shows:** the rule fires on the cross-model hits described in the GPTCache, Upstash and Higress
  reports, stays silent on their fixed behaviour and on normal hits with dated model names, and
  separates declared sharing (LiteLLM caching groups) from accidental sharing.
- **Synthetic traces:** every trace in the table above was written from the public reports, not
  captured from the systems. One person wrote both the plan and the traces.
- **Blind spot, confirmed:** when instrumentation copies the requested model onto a cached span, a
  cross-model hit is invisible. That is the case OpenTelemetry semantic-conventions-genai PR #928
  addresses.
- **Higress:** the warning fires because `from-cache` is not the requested model, not because the
  real source model is known. The check flags the hit but cannot name its origin.

## Real LiteLLM traces (plan addendum)

Setup: LiteLLM 1.115.1 with its built-in OpenTelemetry logging, a Router with
`caching_groups=[("gpt-4o-mini", "gpt-4o")]`, an in-memory cache and mock responses (no API key, no
provider call). Script: [litellm_real_scenario.py](litellm_real_scenario.py). The spans were encoded
with OpenTelemetry's own OTLP encoder and saved unchanged as
`tests/traces/litellm_real_caching_groups.json` (8 spans, 4 requests, 2 cache hits).

**First run, checker as released: 0 findings, a miss.** Two things in the real spans:

| Observation | Effect |
| --- | --- |
| LiteLLM marks a hit with `litellm.cache_hit`, not `gen_ai.response.cached` | No span counted as a hit |
| On hits, `gen_ai.request.model` is `openai/gpt-4o`; on misses it is `gpt-4o` | A same-model hit would look like a mismatch |

**Re-run after the change written in the plan addendum:** as expected.

| Run | Expected | Observed |
| --- | --- | --- |
| No groups | 1 warning; same-model hit silent | 1 warning: `openai/gpt-4o` request served `gpt-4o-mini` |
| `--allow-group gpt-4o,gpt-4o-mini` | 0 warnings, 1 info | as expected |

What this adds: the rule works on spans LiteLLM really emits, and the cross-model hit from a caching
group is visible there. What it does not show: a production deployment, a real provider (responses
were mocked, so model names are undated), or any other instrumentation library.

Two observations worth reporting upstream: LiteLLM could also set the standard
`gen_ai.response.cached` (it sets `litellm.cache_hit = false` on misses, while the convention says to
leave the flag unset), and its request-model name differs between hits and misses.

## Real OpenInference traces: a blind spot

Same scenario, recorded by OpenInference's LiteLLM instrumentation (openinference-instrumentation-litellm
0.1.65) instead of LiteLLM's built-in logging. Script:
[openinference_real_scenario.py](openinference_real_scenario.py); spans saved unchanged as
`tests/traces/openinference_real_caching_groups.json` (4 spans).

The cross-model hit happened (the `gpt-4o` call returned the `gpt-4o-mini` answer), but each span
records only `llm.model_name`, the requested model (`openai/gpt-4o`). There is no served-model
attribute and no cache-hit flag, so the hit cannot be seen by this checker or by any tool reading
these traces. Result: 0 findings, recorded as a blind spot, not a pass.

This is the same gap OpenTelemetry PR #928 addresses for `gen_ai.response.model`, in a different
attribute scheme. Recording the response's `model` and a cache-hit flag would let the check work.
Reported as OpenInference issue #4939 (28 Dec 2026): https://github.com/Arize-ai/openinference/issues/4939

## Next

Try a real provider, where model names are dated, and OpenLLMetry (Traceloop). Consider proposing to
OpenInference that its LiteLLM spans record the response model and cache hits.
