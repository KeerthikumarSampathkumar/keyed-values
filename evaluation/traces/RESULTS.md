# Trace check (rule R4): results

Date: 28 December 2026. Plan: [PLAN.md](PLAN.md), written before the code.
Re-run: `python3 evaluation/traces/make_traces.py && python3 tests/test_traces.py`

## Outcome

All rows of the plan behave as expected; the acceptance tests pass 28/28.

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
- **Does not show:** behaviour on real traces. Every trace here is synthetic, written from the
  public reports; none was captured from the systems themselves. One person wrote both the plan and
  the traces.
- **Blind spot, confirmed:** when instrumentation copies the requested model onto a cached span, a
  cross-model hit is invisible. That is the case OpenTelemetry semantic-conventions-genai PR #928
  addresses.
- **Higress:** the warning fires because `from-cache` is not the requested model, not because the
  real source model is known. The check flags the hit but cannot name its origin.

## Next

Plan step 5 of the design: run on a real LiteLLM setup with caching groups declared, and record
false alarms.
