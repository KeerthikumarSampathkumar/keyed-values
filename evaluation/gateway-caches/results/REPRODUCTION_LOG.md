# Reproduction log (gateway and cache-library study)

Written 2026-12-31 after all 382 projects were read and recorded (commits 39a07e1 and earlier). The reproductions test the 28 U-read cases. They are not part of the pre-registered classification; they upgrade a U-read to U-run where they succeed.

## Rules followed

- Made-up data only. No live service of anyone's was called. Providers were replaced by fake functions that return a labelled string (for example "REPLY-FROM-MODEL-X").
- Each script runs the project's own code from the pinned clone (`results/clone_log_final.csv` commit), not Keyed Values.
- Pinned clones were not modified. Two temporary test files I added to clones (a Go test, a TypeScript runner) were removed; `git status` of those clones is clean. In the neural-tools clone, dependencies were installed and two packages built locally (untracked).
- Nothing was sent to any maintainer.

## What counts as each level

| Level | Meaning | Count |
|---|---|---|
| End-to-end | Through the project's public entry point (wrapper, middleware, proxy cache) with a fake provider: the second caller got the first caller's reply and the provider was not called again | 5 |
| Cache-level | The project's own cache class `set` then `get`: the second caller's lookup returned the first caller's reply. The omitted input is not a parameter of the cache API | 13 |
| Key-level only | The key function gives equal keys, or has no parameter for the input; no served reply shown | 2 |
| Not attempted | Needs dependencies or services I could not reach (see below) | 8 |

U-run = end-to-end + cache-level = **18**. Remaining U-read = **10** (2 key-level, 8 not attempted).

## Per project

End-to-end (5): Ezeko/semanticcache (`r_ezeko.ts`), mincrypt/vyrion (`r_vyrion2.ts`), manojmallick/gavio (`r_gavio.py`), RelayPlane/proxy (`r_relayplane2.ts`), jayanti-prajapati/smart-ai-router (`r_smartrouter.ts`).

Cache-level (13): siliconvalleyglobal/TokenSaveOS (`r_tokensave.ts`), MacLeanLuke/neural-tools (`r_neural.ts`), Resk-Security/resk-caching (`r_resk2.ts`), TTHBfo2/trace-free (`r_tracefree.ts`), roedyrustam/sinapsai (`r_sinaps.ts`), Markgatcha/llm-guardian (`r_guardian2.ts`), MBAS89/voidmind (`r_voidmind.cjs`), Abishek0070/JEV-model-router (`r_jev.ts`), Djtony707/TITAN (`r_titan.ts`), happy520ai/unified-ai-system (`r_unified.ts`), hidai25/eval-view (`r_evalview.py`), algorithmicsuperintelligence/optillm (`r_optillm.py`), carsonlabs/routelayer-js (`r_routelayer.ts`).

Key-level only (2): Brah-Timo/memflux (`r_memflux.ts`: `buildCacheKey` takes two parameters, model and text), Fast-Editor/Lynkr (`r_lynkr.cjs`: context hash equal for system prompts that differ after character 200; placeholder environment variables were needed).

Not attempted (8): bricks-cloud/BricksLLM, higress-group/higress, NeuralTrust/TrustGate (Go modules could not be downloaded in my workspace), 7xuanlu/wenlan (large Rust workspace), Cognipeer/console (needs a database and vector index), Rupayan-san/request-guard (needs Redis Stack), vllm-project/production-stack (embedding model download blocked), techwavedev/agi-agent-kit (needs Qdrant). For these the U-read stands on the written scenario and the second reading.

## Caveats about specific reproductions

- trace-free: the Hugging Face embedder could not be downloaded, so the project's own trigram fallback embedder was used. The omitted inputs (model, tools) are still absent from the lookup.
- optillm: `add_to_cache` refers to `torch` only for a timestamp; a stub namespace stood in. The `PromptCache` class was extracted by AST.
- neural-tools: workspace dependencies were installed with scripts ignored and two packages built from the pinned source.
- routelayer-js: only the cache class was exercised. That the router passes the last user message only is from the reading (router.ts:63-78), not from the run.
- llm-guardian, voidmind, JEV-model-router, resk-caching, TITAN, unified-ai-system, eval-view, sinapsai, TokenSaveOS: the cache class has no parameter for the omitted input, so the run shows what the class does, while whether a real deployment hits the situation depends on how the class is wired. For the wired cases see the end-to-end list.
- Reproduction shows the omission is real in code. It does not show how many deployments are exposed: several are opt-in, off by default, single-operator tools or evaluation harnesses (for example wenlan, eval-view). Severity was not scored.

## Re-running

`repro/run_all.sh` runs every script and writes `repro/out/<script>.txt`. It assumes the pinned clones at `/tmp/v82/clones`, installed `winston`, `dotenv` and `pino` in `repro/node_modules`, and `bun`. The outputs here are from the run on 2026-12-31. A script copy is not a result: anyone should re-run against a fresh pinned clone.
