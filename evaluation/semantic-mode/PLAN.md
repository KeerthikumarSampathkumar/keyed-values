# Keyed Values semantic-cache mode: plan

Written 29 December 2026. Frozen by hash (`PLAN.sha256`), committed before
any library code or acceptance test; release target Keyed Values 0.10.0. Later changes only by
dated addendum saying whether they came before or after a result.

## Question

Keyed Values checks exact-match caches by changing one input and seeing whether the key changes.
Semantic caches have no exact key: a lookup matches by similarity, so that check does not apply.
The semantic-scope study (evaluation/semantic-scope, 29 Dec) showed why they still need checking:
folding the model into the embedded text left 999 of 999 cross-model requests hitting the wrong
answer at GPTCache's default threshold.

**Can a counterfactual probe at the cache boundary find semantic caches that ignore a context
field, and stay silent on caches that scope it correctly?**

## The probe

For a cache that has just stored an answer for question Q under context C (model, system prompt,
generation settings, and any scope the adapter knows about, such as a tenant):

1. For each context field F, build C' equal to C except F changed to a different valid value.
2. Look up the **identical** question Q under C', in a scratch copy of the cache or with the
   stored entry still present.
3. A hit means the cache did not separate on F: report it, naming F, Q and both contexts.

Identical question text removes the similarity question entirely: whatever the threshold or
embedding, a hit under C' can only mean F was ignored or blurred. The probe never sends a
paraphrase and never judges answer quality.

This is the semantic analogue of check C1 (coverage). Over-keying and consistency (C2) are out
of scope for this release.

## Interface (to confirm in a spike before the code is written)

- **LangChain cache interface** (`lookup(prompt, llm_string)` / `update(prompt, llm_string,
  return_val)`), because several semantic caches implement it. Context fields come from
  `llm_string` (model name, temperature and other parameters as LangChain serialises them).
  A wrapper `keyed_values.semantic.checked(cache)` runs the probe after each `update` in test
  modes and is a pass-through in `off` mode.
- **GPTCache** through its `put`/`get` API with a given key function (as in semantic-scope).
- Scope fields the interface cannot see (tenant, user) can be declared by the test
  (`scope={"tenant": ...}`) for caches that take filters, for example RedisVL's filterable
  fields. If the spike shows this is not workable, tenant probes are dropped and the plan says so
  in an addendum.

## Test set, fixed in advance

| Case | Version | Expected |
| --- | --- | --- |
| Upstash semantic-cache-py, issue #2 (ignores `llm_string`) | PyPI release with the bug | report: model field |
| Upstash, fix PR #3 | PR head at a pinned commit | silent on the model field |
| GPTCache `last_content` (issue #712) | 0.1.44, default semantic setup | report: model field |
| GPTCache `last_content_with_model` (PR #719) | 0.1.44, default semantic setup | report: model field (semantic-scope result) |
| GPTCache `last_content_with_model` | 0.1.44, exact-match setup | silent on the model field |
| A correctly scoped semantic cache (RedisVL with the model as a filter, or LangChain's in-memory exact cache as a control) | pinned | silent |
| A planted bug: the same cache with the model filter removed | pinned | report: model field |

Runs that need an embedding model download run on GitHub Actions, as semantic-scope did.

## Acceptance tests and bar

Acceptance tests are written and committed before the library code, one per row above.
Bar: every "report" row reports the named field, and every "silent" row reports nothing.
One miss or one false alarm fails the bar, and the release says so.

## Predictions

All rows behave as expected. The likeliest failure is a false alarm from a context field that
legitimately does not change the answer (for example a parameter LangChain serialises but the
model ignores); if that happens, the probe needs a way to declare such fields, which would be
added by addendum after the result and reported as such.

## Limits stated in advance

- One question per probe and only fields the interface exposes; a field the adapter cannot see
  is not checked.
- The probe costs one extra lookup per context field per stored entry, in tests only.
- No production use; no real application tried. The test set comes from public reports, plus one
  planted bug.
- One author with an AI assistant wrote the plan, tests and code.
