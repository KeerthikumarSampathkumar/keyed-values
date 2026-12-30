# Addendum 2 to PLAN.md (gateway and cache-library study)

Written 2026-12-30, after PLAN.md, SOURCES.md and ADDENDUM1 were committed and before any candidate repository was opened or any code from one was read.
The Stage 0 and Stage 1a scripts were tested only on made-up data (35 checks, TESTS_OUTPUT.txt). No result exists. PLAN.md is not edited.

## A. Correction to PLAN.md section 7 (my error, found before any result)

Section 7 said 19 named projects were "read by hand" in December. I wrote that before checking the earlier chat record. The record confirms code reading (or a filed report after reading) only for these repositories, which are in `already_seen.txt`:

portkey-ai/gateway, berriai/litellm, maximhq/bifrost, tensorzero/tensorzero, run-llama/llama_index, flowiseai/flowise, redis/redis-vl-python, langgenius/dify, langchain-ai/langchain, upstash/semantic-cache, zilliztech/gptcache, spring-projects/spring-ai, apache/apisix.

The record does not confirm code reading for Helicone, Kong, Langfuse, Open WebUI, Envoy AI Gateway or Vercel's gateway. It says Kong's plugin is enterprise-only, and that Langfuse, Envoy and Vercel were still unscanned on 2026-12-22. Helicone and Open WebUI were targets for outreach, and I found no scan record.
Rule: these six are ordinary candidates, not excluded. If it later turns out that any of them was read earlier, it stays in, is marked "possibly seen" in the results, and every rate is shown with and without those projects. This only adds cases to the study. It cannot hide any.

## B. Replacements for rules that need GitHub's API (not reachable from my workspace)

PLAN.md section 3 item 4 asks for "not archived, not a fork, OSI-approved licence, last commit within 24 months, clone under 600 MB". Only the clone itself is reachable. Mechanical replacements, applied in this order, first match gives the reason:

1. Clone fails: `clone_failed`. Clone over 600 MB measured after a shallow clone: `too_large`.
2. Last commit more than 730 days before the clone date: `too_old`.
3. Licence: the first LICENSE, LICENCE or COPYING file must match one of MIT, Apache-2.0, BSD, ISC, GPL, LGPL, AGPL, MPL-2.0, EPL, Unlicense by its standard wording. Otherwise `licence_not_recognised` (conservative: an unrecognised licence is excluded, and listed so it can be checked).
4. Archived: the first 40 lines of the README contain "archived", "no longer maintained", "unmaintained", "read-only" or "has been moved": `archived_banner`.
5. Fork: not detectable. Instead, two candidates with the same HEAD commit are one project: the first in sorted order is kept, the other is `duplicate_head`. Forks that have diverged stay in the study. The write-up will say so.
6. Cache presence (first screen): a source file outside test, vendor, docs and example folders contains a cache term (semantic cache, response cache, llm cache, prompt cache, cache key, cache hit, cached response) and a model-request term (completion, chat, openai, anthropic, embedding, llm, prompt, messages). No such file: `no_cache_hint`.
   Source files are those with a known code extension (including `.blood`). If a repository has none, every text file under 1 MB is scanned, which also covers languages whose extension I did not list.
7. A project with `verdict yes` is then read by hand in Stage 1. If the files show that the match was not a model-request cache, it is moved to "no model cache", with the files read recorded. Nothing is dropped silently.

"Snapshot date" in these rules is the date the clones are made.

## C. Check on the screen itself

After the screen runs, 10 projects are drawn from the `no_cache_hint` exclusions with `random.Random(20261230).sample` over the sorted list, and I read each by hand. If 2 or more of the 10 do have a model-request cache, then every `no_cache_hint` exclusion is read by hand (up to 60; above 60, the limit is stated and the screen is reported as unreliable). If 0 or 1, the screen stands and the count is reported.

## D. What the tests do and do not show

The tests check parsing, section matching, paging, de-duplication and the screen's rules on made-up data. One test caught a bug (a trailing dot after ".git" in a URL), fixed before freezing. They do not show that the chosen lists or keywords are a good sample.

## E. Unchanged

Classes, written expectations, usability bar, stop rules, conduct rules, SOURCES.md and ADDENDUM1.
