# Results: do open-source AI gateways and LLM cache libraries leave something out of their cache key?

Authors: Keerthikumar Sampathkumar (researcher) with Claude (Anthropic AI), which did the selecting, reading and scoring with the researcher. No independent re-score exists yet.
Written 2026-12-31. Plan: `PLAN.md` (sha256 100be17a8724c2b192c1de82d9ee1c9b6a9fda1926125c553926893bf63c45a3), Addenda 1 to 3. Rule under test (Keyed Values): a cached value must not depend on anything its cache key leaves out.
Snapshot: clones made 2026-12-30 at the commits in `clone_log_final.csv`. All numbers below come from `s3_tally.py` (output in `TALLY_OUTPUT.txt`).

## 1. Headline

Of 113 open-source projects that contain a response or semantic cache for model requests, 61 (54%) have a key that looked complete within the reading budget, 13 omit something but document it or turn it off by default, 28 (25%) leave out something the answer depends on with no mitigation I could find, and 11 (10%) I could not decide. For 18 of the 28, the project's own cache code, run locally on made-up data, returned one caller's answer to another caller; 5 of those were through the project's public entry point.

This is a count in a chosen sample, read shallowly by one researcher and one AI. It is not a rate for all projects.

## 2. Funnel

| Step | Count |
|---|---|
| Candidates (lists and npm keyword searches) | 838 |
| Passed the mechanical screen (cache hint found) | 382 |
| Read by hand (all 382) | 382 |
| Hint matched something other than a model-request cache (`no_model_cache`) | 269 |
| **Qualifying (model-request cache)** | **113** |

Screen exclusions (456): no cache hint 257, clone failed 101, licence not recognised 54, archived banner 22, too large 11, too old 8, duplicate head 3. A 10-project check of the 257 found 0 with a model cache (Addendum 2 C).

## 3. Classes (qualifying, n = 113)

| Class | Count | Share |
|---|---|---|
| C: key complete, or separation enforced another way | 61 | 54.0% |
| N-doc: omitted, docs say caller must supply scope | 6 | 5.3% |
| N-off: off by default, enabling names the scope | 7 | 6.2% |
| U (no mitigation found) | 28 | 24.8% |
| of which U-run (reproduced locally) | 18 | |
| of which U-read (read only) | 10 | |
| X: cannot decide | 11 | 9.7% |

Without the projects flagged "possibly seen" (Addendum 2 A; four of the six were in the study: Helicone/ai-gateway N-off, Helicone/helicone C, Kong and Langfuse no_model_cache; Open WebUI, Envoy AI Gateway and Vercel's gateway were not among the candidates): n = 111, C 60, N-doc 6, N-off 6, U 28, X 11. Nothing changes materially.

## 4. By language (pre-registered label: dominant language of the repository)

| Language | Qualifying | C | N-doc | N-off | U | X | U share |
|---|---|---|---|---|---|---|---|
| TypeScript/JS | 79 | 42 | 6 | 4 | 20 | 7 | 25% |
| Python | 15 | 9 | 0 | 0 | 4 | 2 | 27% |
| Go | 10 | 5 | 0 | 0 | 3 | 2 | 30% |
| Rust | 7 | 4 | 0 | 3 | 0 | 0 | 0% (0 of 7) |
| Java/Kotlin | 2 | 1 | 0 | 0 | 1 | 0 | no rate (fewer than 3) |
| C#, Lua, other, Blood | 0 | | | | | | none found |

The mechanical label is wrong for some projects (for example gavio is labelled Java/Kotlin but is Python; wenlan is labelled TypeScript/JS but is Rust). With the label from my reading: TypeScript/JS 73 (U 19), Python 17 (U 5), Rust 13 (U 1), Go 9 (U 3), Java 1 (U 0). Neither labelling changes E4 or E6. Rust 0 of 7 under the pre-registered label becomes 1 of 13; I report the pre-registered table and note this sensitivity.

## 5. By source

| Source | Read | Qualifying | C | N-doc | N-off | U | X |
|---|---|---|---|---|---|---|---|
| Curated lists | 167 | 45 | 28 | 0 | 3 | 10 | 4 |
| npm search only | 215 | 68 | 33 | 6 | 4 | 18 | 7 |

U share: lists 10 of 45 (22%), npm-only 18 of 68 (26%). The npm-only group is mostly small libraries and personal projects; the list group is more established gateways.

## 6. The 28 U cases

Each has a written two-caller scenario and the files and lines read in `read_batchNN.csv` (columns `evidence`, `note`). The U-read cases got a second reading. Projects, with what the key leaves out:

- 7xuanlu/wenlan (evaluation harness cache omits model and max tokens; low severity)
- Abishek0070/JEV-model-router (exact key omits model/route and caller) [U-run]
- algorithmicsuperintelligence/optillm (sorted word set: word order ignored) [U-run]
- Brah-Timo/memflux (omits sampling parameters, tools, response format) [key-level]
- bricks-cloud/BricksLLM (hashes only string content: image parts, tools, parameters ignored)
- carsonlabs/routelayer-js (last user message only; system prompt ignored) [U-run, cache class only]
- Cognipeer/console (last user message only; off by default)
- Djtony707/TITAN (32-bit hash of model and last three user messages) [U-run]
- Ezeko/semanticcache (prompt text only; model and parameters ignored) [U-run end-to-end]
- Fast-Editor/Lynkr (context hash uses first 200 characters of the system prompt) [key-level]
- happy520ai/unified-ai-system (first 200 characters; model omitted) [U-run]
- hidai25/eval-view (judge cache omits judge model) [U-run]
- higress-group/higress (ai-cache: consumer and last question)
- jayanti-prajapati/smart-ai-router (forceModel omitted) [U-run end-to-end]
- MacLeanLuke/neural-tools (prompt-only lookup) [U-run]
- manojmallick/gavio (semantic tier ignores model and options) [U-run end-to-end]
- Markgatcha/llm-guardian (omits max tokens, temperature, tool schemas) [U-run]
- MBAS89/voidmind (key is temperature and max tokens only; low severity) [U-run]
- mincrypt/vyrion (omits tools and response format; off by default) [U-run end-to-end]
- NeuralTrust/TrustGate (last user turn only; opt-in plugin)
- RelayPlane/proxy (omits response format, seed, n, stop; on by default) [U-run end-to-end]
- Resk-Security/resk-caching (lowercased query only) [U-run]
- roedyrustam/sinapsai (image parts dropped from key; opt-in) [U-run]
- Rupayan-san/request-guard (global vector search, query only)
- siliconvalleyglobal/TokenSaveOS (prompt-only library) [U-run]
- techwavedev/agi-agent-kit (query only; project stored but unused)
- TTHBfo2/trace-free (semantic tier ignores model, temperature, tools; off by default) [U-run]
- vllm-project/production-stack (experimental opt-in; omits sampling, tools, response format)

Exposure was not scored. Several cases are opt-in, off by default, or single-operator tools. A U here means the key omits an input the answer depends on, not that a deployment is exploitable.

## 7. Written expectations (PLAN section 8)

| | Expectation | Stated probability | Outcome |
|---|---|---|---|
| E1 | At least 30 qualifying | 65% | **Hit**: 113 |
| E2 | Majority class overall is C | 75% | **Hit**: C 61 of 113 (54%) |
| E3 | At least 3 U (read or run) | 55% | **Hit**: 28 |
| E4 | At least 1 U outside Python and TS/JS | 40% | **Hit**: Go 3 (BricksLLM, higress, TrustGate), all read-only, none reproduced; also the Java/Kotlin-labelled one (gavio, which is Python) |
| E5 | At least 1 U-run | 30% | **Hit**: 18 (5 end-to-end) |
| E6 | At least 3 qualifying in each of at least 4 languages | 45% | **Hit**: TS/JS 79, Python 15, Go 10, Rust 7 |
| E7 | Blood has at least 1 qualifying | 10% | **Miss**: no Blood project among 838 candidates or the read set |
| E8 | X below 20% of qualifying | 60% | **Hit**: 11 of 113 (9.7%) |

Seven of eight hit; the one miss was the one I rated least likely. The probabilities were written before any result.

## 8. Usability bar (PLAN section 9)

Passed. At least 20 qualifying (113); each class count shown (section 3); every U has a written two-caller scenario and files and lines read (batch CSVs); E1 to E8 all scored including the miss; per-language rates given only for languages with at least 3 qualifying projects; the pooled rate is shown because U is at least 3.

## 9. What this shows and does not show

Shows: in this sample of open-source gateways and cache libraries, a response or semantic cache whose key omits something the answer depends on is common (about one in four qualifying projects), in several languages. In 18 cases the project's own code returned one caller's answer to another on made-up data.

Does not show:
- How common it is among all projects, or among deployed ones. The sample is the chosen lists plus npm keyword results, snapshot 2026-12-30.
- That C means correct. C means the key looked complete within the reading budget (at most 5 hint files, then at most 10 more, otherwise X). Deeper reading could move C cases to U.
- Exposure or severity of any U case.
- Anything about the 8 U cases not reproduced beyond the written scenario and second reading (3 Go, 1 large Rust, 4 needing services), nor the 2 key-level ones. No Go or Rust case was reproduced.
- Anything about hosted services. No live service was tested.
- The no_model_cache group beyond "not a model-request cache".
- Classification quality. One researcher and one AI selected, read and scored. Borderline calls are marked in the batch notes (kubemind, krouter, swarmclaw, kaeso, statewave as C; ai-sdk-memory, llm-cache, ultrastore, close-enough, lacspace/npm-packages as N-doc weaker than the plan's wording; lodestone and web-cloudflare as N-off with a stricter reading of X or U). No independent re-score exists yet.

## 10. Observations not scored

- Kong's proxy-cache is a generic HTTP cache, not model-specific; its key hashes consumer, route, method, URI, query and chosen headers.
- Helicone ai-gateway uses a 64-bit non-cryptographic hash (FxHash) for cache keys; a collision is a different question from omission and was not tested.
- LLM-Shield-Proxy caches an MCP tool catalogue; the role of the caller was not in the key.
- Topai's hosted semantic cache client sends only prompt, response and threshold to a third-party service; not tested.
- omnichat-harness declares a response_cache table but nothing reads or writes it.
- fow-cache measures other projects' semantic caches and is not itself an answer cache.

## 11. Conduct

Nothing has been sent to any maintainer. Reproductions exist for 18 projects and none has been disclosed; any disclosure is a separate later decision, private first where there is a security angle, 90 days, as in PLAN section 11. Several cases (opt-in libraries, evaluation harnesses, hobby projects) are unlikely to be security issues; some (shared proxies with an on-by-default cache) might be. Findings are described here by project name only because the code is public and the omissions are visible in the pinned source; if you prefer names withheld until after disclosure, that is a decision for the researcher before the Zenodo deposit.

## 12. Files

`read_batch01..16.csv` and `READ_BATCHNN.sha256` (the records), `s3_tally.py` and `TALLY_OUTPUT.txt`, `REPRODUCTION_LOG.md`, `repro/` (scripts and outputs), plus the Stage 0 and Stage 1a files and scripts listed in earlier logs.
