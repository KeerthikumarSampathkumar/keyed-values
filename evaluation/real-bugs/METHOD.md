# Keyed Values 0.1: evaluation method (fixed before the library was written)

Date: 14 December 2026. The 21 cases are those in [CACHE_SCOPE_BUGS.md](CACHE_SCOPE_BUGS.md),
selected earlier under [COLLECTION_METHOD.md](COLLECTION_METHOD.md). No case is added or
removed after this point.

## What is tested

The run-time library in `keyed_values/` with three checks:

- **C1 coverage:** every input the cached computation read must be covered by what the cache
  key read. Needs only one call.
- **C2 consistency:** two calls with the same key must have read the same input values.
  Needs two calls that differ in the omitted input.
- **C3 private:** a result marked private (for example one that sets a new session cookie) must
  not be stored in a shared cache.

The library is frozen (file hashes recorded) before any case is converted.

## Conversion

Each case becomes `cases/<id>.py` with a `before` and an `after` version of the cached
function and its key function, written in Python against small stand-ins for the project's
objects (request, user, headers, settings). Rules:

1. Keep the shape of the project's code: the same inputs read, the same key parts, the same
   decision to cache. Cite the file and function the case comes from.
2. Inputs from outside the cached function (request fields, user, tenant, site, headers,
   cookies, call arguments, settings) are passed through the library's tracked objects. This is
   the adoption cost of the library and is applied identically to `before` and `after`.
3. `after` applies the project's fix and nothing else.
4. Non-Python projects (TypeScript, JavaScript, Java, Ruby) are re-expressed in Python; this is
   a threat to validity and is reported per case.

## Scenarios and scoring

Each case defines two test scenarios, fixed before scoring:

- **single:** one ordinary call, as a developer's single happy-path test would make.
- **pair:** two calls that differ only in the input the bug omitted.

A case is **caught by C1** if the `single` scenario raises a coverage violation for `before`;
**caught by C2/C3 only** if only the `pair` scenario raises; **missed** otherwise. The `after`
version must raise nothing in either scenario (otherwise: a false alarm on the fix).

## Baselines (computed from the source of `before`, no running)

- **B1, identity pattern rule** (what a typical "tenant-aware caching" rule does): flags the
  key if the cached function's source mentions an identity word (user, tenant, org, space,
  site, role, auth, session, principal, share, scope, account) that the key function's source
  does not mention.
- **B2, all-arguments rule** (the `lodash.memoize` lesson): flags the key if any parameter
  name of the cached function does not appear in the key function's source.

## Pass and kill bar

- **Pass:** C1 alone catches at least 14 of 21 (two thirds) with at most 1 false alarm on the
  `after` versions, and C1+C2+C3 catch more than the better baseline.
- **Kill:** fewer than 11 of 21 caught by the library, or no better than the better baseline.
- In between: report honestly and revise the design before building the static checker.

## Threats to validity

One person converts and scores; conversions into Python simplify the original code; a
run-time check only sees code that tests execute. All three are reported, not hidden.

## Amendment 1 (after the library was frozen, before any case was converted or scored)

1. **Whole-key hashing.** Where a project hashes the whole key (`hash([...])`, `sha256(json)`),
   the converted key function returns the parts and the library's own encoding does the
   hashing. Where a project transforms one part inside the key (hashing a Referer, mapping an
   admin flag to the word "admin", a marker for a missing header), the transform is kept.
2. **Lenient variant (designed after freezing, scored separately).** During randomised testing
   (before the freeze) C1 was changed so that a key read counts as covering only if its value
   appears in the key. Reading the selected fixes shows several transform key parts (hashes,
   flags, markers), which this rule may treat as uncovered. The frozen 0.1 is scored as is. A
   variant "0.1-lenient" with that one rule switched off (any key read covers; dropped values
   are left to C2) is scored separately and labelled as designed after reading the cases.
3. **Dataset correction.** The Tandoor fix commit is 1285f5009, not 395f752 (see
   CACHE_SCOPE_BUGS.md, Correction).
