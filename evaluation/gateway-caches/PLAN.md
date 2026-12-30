# Plan: do open-source AI gateways and LLM cache libraries leave something out of their cache key?

Status: written 2026-12-30, before any candidate repository has been opened for this study.
Authors: Keerthikumar Sampathkumar (researcher) with Claude (Anthropic AI) assisting with selecting, reading and scoring.
Rule under test (Keyed Values): a cached value must not depend on anything its cache key leaves out.

## 1. Question

In open-source AI gateways, proxies and LLM cache libraries, written in any language, does the response or semantic cache key leave out something the cached answer depends on?
Examples of inputs the answer can depend on: caller identity or credential, tenant or organisation, model, provider, sampling parameters, system prompt or full message list, tools, endpoint, streaming flag, and request headers that change the answer.

## 2. What this method can and cannot see

- It reads source code. Where a local run on made-up data is practical, it also runs it. It does not test any live service.
- It sees how the key is built. It does not see deployment settings, enterprise-only code, or closed-source components.
- A "leave-out" found by reading is a code-reading finding, not a proven exploit. Only a local run on made-up data upgrades it (class U-run, section 5).
- Languages that cannot be built here (toolchain missing, or build over 20 minutes) stay code-reading only, and are labelled that way.

## 3. Sourcing rule (mechanical, not from memory)

1. Before any candidate repository is opened, I write `SOURCES.md`: the pinned public lists that candidates are taken from (each with its repository, commit hash and the exact README section used), and the selection criteria for lists. It is hashed and committed before step 2.
   - A list qualifies if it is a public README or docs page on GitHub, it lists LLM gateways, proxies or LLM/semantic caches, and it names projects in more than one language.
   - The number of lists is chosen by criteria, not by what the projects look like.
2. Every GitHub repository URL in the chosen sections is a candidate. Duplicates are merged.
3. Languages are never used to filter. Python, TypeScript or JavaScript, Go, Rust, Java, Kotlin, C#, Elixir, Gleam, Zig, C, C++, Blood and any other language are all kept.
4. A candidate qualifies if all of these hold at the snapshot date:
   - public repository, not archived, not a fork, OSI-approved licence;
   - last commit within 24 months;
   - clone (blobless, shallow) under 600 MB;
   - contains a response cache or a semantic cache for model requests (a plain HTTP cache or a token-count cache does not count);
   - not on the list in section 7.
5. Every candidate gets one row in `candidates.csv` with a reason code if excluded. Nothing is dropped silently.
6. The commit hash of every repository read is recorded at clone time.

## 4. Blood

Blood (blood-lang.org, github.com/anomalyco/blood) was announced on 2026-12-22 and is pre-alpha. It is included like every other language. Nothing is searched for it specially beyond the sourcing rule, and none is excluded for being new.
I expect at most one qualifying project in Blood. If there are fewer than 3 qualifying projects in a language, no per-language rate is reported for it (section 8).

## 5. Per-cache questions and classes

For each qualifying project I locate each cache and record:

- D: the inputs the cached answer depends on (from the request handler, not from documentation);
- K: the inputs that go into the cache key;
- O = D minus K (inputs left out).

Classes:

- C: O is empty, or the code enforces separation another way (separate store per caller, caller id required).
- N-doc: O is not empty, but the documentation says the caller must supply the missing scope (a namespace or user id), and the default refuses or warns without it.
- N-off: caching is off by default and the only way to turn it on is a setting that names the missing scope.
- U-read: O is not empty, nothing above applies, and I can write a two-caller scenario from the code alone.
- U-run: as U-read, and I reproduced it locally on made-up data, without using the Keyed Values tool.
- X: cannot decide (code missing, enterprise-only, build impossible, unclear). X is counted and shown.

A project with several caches is classed by its worst cache, and every cache is listed.

## 6. Procedure

1. Stage 0: SOURCES.md, candidates.csv, clone log (frozen before reading any code).
2. Stage 1: for each qualifying project, find the cache by a fixed search (the words cache, key, hash, embedding, semantic, ttl in the project's main source folders). I record the files read.
3. Stage 2: fill D, K, O and class. Two separate readings of every U (one by the researcher's AI, one reread by me with a different method: start from the key function and trace back to the handler).
4. Stage 3: local reproduction for U where a build is practical. Made-up data only.
5. Scripts for stages 0 and 1 are written, tested on made-up data and hashed before they are run on real repositories.

## 7. Already seen (not counted in any rate)

These were read by hand in December 2026, before this plan. They are listed and reported, but kept out of the rate because I knew the result before writing the rule:
Portkey gateway, LiteLLM, Bifrost, TensorZero, LlamaIndex, Flowise, RedisVL, Dify, LangChain, Upstash semantic cache, GPTCache, Spring AI, Apache APISIX, Helicone, Kong AI semantic cache (enterprise-only), Langfuse, Open WebUI, Envoy AI gateway, Vercel AI gateway.
If any of them appears in a chosen list, it is marked "already seen" and not scored.

## 8. Written expectations (probabilities set before reading)

| # | Expectation | Probability |
|---|---|---|
| E1 | The rule yields at least 30 qualifying projects | 65% |
| E2 | The majority class overall is C | 75% |
| E3 | At least 3 projects are class U (read or run) | 55% |
| E4 | At least one U outside Python and TypeScript/JavaScript | 40% |
| E5 | At least one U-run | 30% |
| E6 | At least 3 qualifying projects in each of at least 4 languages | 45% |
| E7 | Blood yields at least one qualifying project | 10% |
| E8 | Class X is under 20% of qualifying projects | 60% |

Each expectation is scored hit or miss in the results, including the misses.

## 9. Usability bar

The study is useful if all hold: at least 20 qualifying projects; each class count is shown; every U has a written two-caller scenario and the files and lines read; and E1 to E8 are all scored. A per-language rate is shown only for languages with at least 3 qualifying projects. A pooled rate is shown only with at least 3 U cases. If the bar fails, the result is reported as "underpowered", not rounded up.

## 10. Stop rules

- If Stage 0 gives fewer than 10 qualifying projects, I stop, report the count and the reasons, and do not extend the lists after seeing it (a dated addendum may add lists only if written before any code is read).
- If two repositories cannot be cloned for network reasons, they are marked X and the study goes on.
- No rule, class or expectation is changed after a result is seen. Changes go in a dated addendum that says whether it was written before or after the result.

## 11. Conduct and disclosure

- Nothing is sent to any maintainer without a reproduction that does not use my tool.
- A possible security issue goes first to the project's private channel (private advisory or security address), with 90 days before any public mention. Public write-ups of such cases use the project's own fix status.
- Findings already public (an issued advisory) are cited as such.
- I run code only on copies I made on made-up data. No live service of anyone's is tested.
- Credit: the author line states that the AI did selecting, reading and scoring with the researcher. No independent re-score exists yet.
- No rate from fewer than 3 cases.

## 12. Limits stated in advance

One researcher plus one AI selected, read and scored. The population is the chosen lists, not all open-source projects. Reading is not running. No independent re-score and no peer review. Results describe the snapshot date only.
