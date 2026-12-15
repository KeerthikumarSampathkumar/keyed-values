# Keyed Values 0.1 on 21 real bugs: results

Date: 14 December 2026. Method fixed before the library was written: [METHOD.md](METHOD.md),
with one amendment made after freezing and before any case was converted or scored. Library
hashes: [FROZEN_LIBRARY.sha256](FROZEN_LIBRARY.sha256) (`evaluate.py` refuses to run if they
differ). Cases: [cases.py](cases.py). Raw output: [results.json](results.json). Re-run with
`python3 evaluation/real-bugs/evaluate.py`. (The baselines read only function bodies; an
earlier draft also read the key function's parameter list, which wrongly let one key "mention"
the site. Corrected before this write-up.)

## Headline

| | Bugs caught (of 21) | Caught from one ordinary call | False alarms on the 21 fixes |
| --- | --- | --- | --- |
| **Keyed Values 0.1 (frozen)** | **21** | 21 (C1: 20, C3: 1) | **7** |
| Keyed Values 0.1-lenient (one rule off; designed after reading the cases) | **21** | 19 (C1: 18, C3: 1); 2 more need a second call (C2) | **1** |
| Pattern rule: identity word missing from key | 9 | n/a (static) | 6 |
| Pattern rule: function argument missing from key | 3 | n/a (static) | 0 |
| Either pattern rule | 10 | n/a | 6 |

**Against the pass bar fixed in advance** (at least 14 caught by C1 from one call, at most 1
false alarm on the fixes, more than the better baseline):

- **0.1 (frozen): not a pass, not a kill.** Detection is far above the bar (20 by C1 alone,
  21 in total, versus 10 for the best baseline), but it raises 7 false alarms on the fixed
  code, above the limit of 1.
- **0.1-lenient: meets every number of the bar, but it is post hoc**: the one rule it switches
  off was chosen after reading the fixes. It needs a fresh set of bugs to count as a pass.

## Why the frozen version raised 7 false alarms

All 7 come from one rule added during randomised testing: a value the key function reads only
counts as covering if that value appears in the key. Real fixes often put a *transformed* value
in the key, which this rule cannot recognise:

| Case | What the fix put in the key |
| --- | --- |
| DISCOURSE-1 | the word "admin" instead of the viewer's admin flag |
| DISCOURSE-2 | a true/false flag derived from a cookie |
| DISCOURSE-3, SPRINGAI-1, SPRINGAI-2 | a SHA-256 hash of the Referer / system prompt / user |
| DJANGO-2 | a marker for "header missing" |
| UNDICI-1 | `"/"` in place of a missing path |

The rule exists for a real reason: the randomised test found keys that *read* a value (say the
tenant) and then left it out, which without the rule went unflagged by C1 (61 programs in 2,000;
the C2 consistency check still caught every resulting leak at run time). The lenient variant
drops the rule and leaves such keys to C2. The proper fix, for 0.2, is to track where a key's
values come from through transformations (hashing, formatting, flags), so neither problem
occurs.

## The one remaining flag (SPRINGAI-2)

The lenient variant still flags Spring AI's second fix (be53309), because the cached answer reads
the system prompt and the fixed key does not. Under the method's strict definition this counts as
a false alarm. Whether it matters in practice has been raised privately with the maintainers.

## Per-case results

| Case | Project | 0.1 frozen | 0.1-lenient | Identity rule | Arguments rule |
| --- | --- | --- | --- | --- | --- |
| LITELLM-1 | LiteLLM | C1 | C1 | caught | - |
| LITELLM-2 | LiteLLM | C1 | C1 | - | - |
| LITELLM-3 | LiteLLM | C1 | C1 | - | - |
| DIRECTUS-1 | Directus | C1 | C1 | caught | - |
| DIRECTUS-2 | Directus | C1 | C1 | - | - |
| DJANGOCMS-1 | django-cms | C1 | C1 | caught | caught |
| DJANGOCMS-2 | django-cms | C1 | C1 | - | - |
| DISCOURSE-1 | Discourse | C1, fix flagged | C1 | caught | caught |
| DISCOURSE-2 | Discourse | C1, fix flagged | C1 | - | - |
| DISCOURSE-3 | Discourse | C1, fix flagged | C1 | - | - |
| TANDOOR-1 | Tandoor | C1 | C1 | caught | - |
| SPRINGAI-1 | Spring AI | C1, fix flagged | C1 | - | - |
| SPRINGAI-2 | Spring AI | C1, fix flagged | C1, fix flagged | caught | - |
| UNDICI-1 | undici | C1, fix flagged | C1 | - | - |
| UNDICI-2 | undici | C1 | C1 | caught | - |
| AXIOS-1 | axios-cache-interceptor | C1 | C1 | caught | - |
| NUXT-1 | Nuxt | C1 | C1 | - | - |
| NUXT-2 | Nuxt | C1 | C2 (pair) | - | - |
| DJANGO-1 | Django | C3 | C3 | caught | - |
| DJANGO-2 | Django | C1, fix flagged | C2 (pair) | - | - |
| STRAPI-1 | Strapi | C1 | C1 | - | caught |

## What this does and does not show

- **Shows:** on real fixed bugs, recording what a cached computation reads and comparing it
  with what the key covers finds every one of these 21 from a single ordinary call, including
  the 12 where the omitted input was not an identity (user, tenant, role, site, space,
  credential). The identity pattern rule caught exactly the 9 identity cases and none of the
  other 12; the arguments rule added one more.
- **Does not show:** that it would find them in the original code. These are Python
  re-expressions of code in Python, TypeScript, JavaScript and Java, written by the same person
  who built the library, with inputs routed through tracked objects. A run-time check also only
  sees code that tests execute.
- **Dataset correction made during conversion:** the Tandoor case first cited the wrong fix
  commit (395f752, which still keyed by user only); the real fix is 1285f5009.

## Proposals for 0.2 (not applied)

1. Track provenance through key transformations (hash, format, flag), replacing the
   "value appears in the key" rule. Target: the 21-case detection of the frozen version with
   the false-alarm count of the lenient one.
2. Static checker for the same rule (pyright or ESLint plugin), so code paths tests do not
   reach are covered.
3. Framework adapters (Django cache, Next.js / Nuxt fetch caches, LiteLLM and Spring AI
   semantic caches) so adoption does not require hand-wrapping inputs.
4. A fresh, independently converted set of cache-key bugs to confirm the lenient numbers.
