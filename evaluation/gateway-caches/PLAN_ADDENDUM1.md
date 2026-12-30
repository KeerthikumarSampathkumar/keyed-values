# Addendum 1 to PLAN.md (gateway and cache-library study)

Written 2026-12-30, after PLAN.md was committed (hash in PLAN.sha256) and before any candidate repository was opened or any code from one was read.
No result exists yet. PLAN.md is not edited.

## What it adds

PLAN.md section 3 takes candidates only from pinned public lists. The lists found name few standalone semantic-cache libraries. This addendum adds a second source type:

- npm registry keyword searches (public search endpoint of the npm registry), run once at Stage 0, with the raw JSON saved and hashed.
- Queries: `keywords:semantic-cache`, `keywords:llm-cache`, `keywords:llm-gateway`, `keywords:ai-gateway`.
- Each query is paged with the registry's `from` parameter until the registry's reported total is reached.
- Every result whose package metadata gives a GitHub repository URL becomes a candidate. All other rules in PLAN.md section 3 (qualification, exclusions, already seen) apply unchanged.

## Why, and the bias it leaves

- I looked only at the number of results for each query (67, 27, 294, 522), to check that the endpoint answers. I did not read any package.
- The registry covers JavaScript and TypeScript only. Cache libraries in Python, Go, Rust, Java and other languages enter the study only through the lists. The results therefore describe libraries unevenly across languages. The write-up will say so, and per-language comparisons will not treat library counts as comparable between languages.
- Registries for other languages cannot be reached from my workspace.

## Unchanged

Classes, written expectations, usability bar, stop rules, conduct rules and the already-seen list.
