# Plan: does a memoizer key that leaves out an input show up in widely used npm packages? (JavaScript key-omission scan)

Plan version 1.0, written 2026-12-24 (UTC), BEFORE any package was scanned or probed.
Author: Keerthikumar Sampathkumar, Independent Researcher. Written with AI assistance (Claude, Anthropic).
The AI helped draft this plan and will help write the scripts, run them, and classify call sites. The researcher decides what is published.

## 1. Question

Our rule, from the Keyed Values work: **a cached value must not depend on anything its cache key leaves out.**

In JavaScript the commonest way to break it is a memoizer whose default key is only the first argument. A function `f(a, b)` wrapped with such a memoizer returns the result for the first `b` it saw, whatever `b` is later.

Questions, in order:
1. Which popular JavaScript memoizers key on the first argument only by default? (Stage 0, a mechanical probe.)
2. In a mechanical sample of widely used npm packages, how many use one of these memoizers on a function with two or more parameters? (Stages 1 and 2.)
3. For those that qualify, does a plain "change one input, run twice" harness show a stale result? (Stages 3 and 4.)

## 2. What this study can and cannot see

It can see: call sites that pass a function with 2+ declared parameters to a first-argument-keyed memoizer with no custom key, and call sites that pass a custom key function readable in the same file.
It cannot see: caches built by hand (Map, lru-cache, node-cache, keyv, cache-manager); memoizers reached through `lodash` or `underscore` (see limits); keys built at run time; behaviour that depends on type information; other languages.

It does NOT test the Keyed Values Python library. It tests whether the rule finds anything in JavaScript code. No JavaScript port of Keyed Values is built or used.
Java is out of scope: Maven Central cannot be reached from the working environment.

## 3. Sourcing rule (mechanical, not from memory)

- List: `lib/top.js` from `https://github.com/wooorm/npm-high-impact`, commit `caacc114e0b10c566f458bd34812f8a45da8d5db`, file sha256 `4cb232df22d8343d8aa13639f51ea2f9f3bcc9d3661987e75c074e9ab9f6411f` (23,003 unique names). Order as provided (most downloaded first, then by dependents).
- Sample: names at positions 1 to 5000 in file order. Nothing is added, skipped or reordered by hand.
- Package version examined: the `latest` dist-tag from `https://registry.npmjs.org/<name>/latest` at run time. The version and run date are recorded for every package.

## 4. Stages

**Stage 0, library probe.** Fixed memoizer list (exact npm names):
`lodash.memoize`, `memoizee`, `mem`, `p-memoize`, `fast-memoize`, `@formatjs/fast-memoize`, `nano-memoize`, `moize`, `memoize-one`, `micro-memoize`, `memoizerific`.
For each, install the latest version with `--ignore-scripts` into a fresh directory and run: `f = (a, b) => ({a, b, call: ++n})`; `m = memoized(f)` in the library's documented default form; call `m(1, 2)` then `m(1, 3)`.
Classes: `first_arg_only` (second call returns the first result), `all_args` (second call returns `b = 3`), `other`, `probe_error` (the default form could not be called; logged with the reason).
Only libraries classed `first_arg_only` are used for the default-key rule in Stages 2 to 4. All others are counted and logged but their default-key call sites are not examined.
The probe script is hashed and committed before it runs.

**Stage 1, metadata screen.** For ranks 1 to 5000, fetch `latest` metadata. A package is a candidate if its `dependencies`, `optionalDependencies` or `peerDependencies` name any library in the Stage 0 list. Packages not found or failing to fetch are logged, not retried more than twice.

**Stage 2, call-site search.** For each candidate (cap: first 400 by rank; larger tarballs than 30 MB are logged `too_large`), fetch the tarball with `npm pack` (no scripts), extract it, and parse source files with `@babel/parser` (JavaScript and TypeScript). Exclude `node_modules`, test and spec files and folders, `*.min.js`, and `.d.ts`. If no non-minified source exists, use the shipped files and log that.
Find calls to the local binding of a listed library. Classify each call site:
- `single_param`: the wrapped function has 0 or 1 declared parameters, so no input can be left out.
- `default_multiparam`: the library is `first_arg_only`, the wrapped function is readable in the same file with 2 or more declared parameters (rest parameters or `arguments` count as 2 or more), and no resolver or key option is given.
- `all_args_default`: the library keys on all arguments and no custom key is given. Counted only.
- `custom_key`: a resolver, `getKey`, `cacheKey`, `normalizer` or key option is given.
- `unresolved`: the wrapped function is not readable in the same file (imported, dynamic).
- `no_pattern`: the library is declared but no call site was found.
Every candidate gets exactly one line in the log, with its reason.

**Stage 3, qualification.** A `default_multiparam` or `custom_key` site qualifies only if all hold:
1. R1. The wrapped function (and, for `custom_key`, the key function) is readable in the same file.
2. R2. A parameter left out of the key is read in the function body, found by a token check and then by reading.
3. R3. The function is reachable from the package's public exports, or is called in the package with at least two different expressions for the left-out argument.
4. R4. It can be exercised offline in plain Node with no network, secrets, browser or DOM, using a harness of at most 40 lines.

**Stage 4, witness harness.** For each qualifying site, write a plain Node script that does not use any tool of mine: load the package, call the memoized path twice changing only the omitted input, and print both outputs. Three attempts per site at most; if R4 still fails the site is `U`. Outcomes:
- **W**: the second output equals the first although the function's own code makes it depend on the omitted input.
- **D**: the project's README, comments or tests say the omission is deliberate. A `W` that is also `D` is reported as `D`.
- **N**: outputs differ correctly, or the omitted input provably cannot differ in practice.
- **U**: could not be run under R4.
A `W` that is not `D` and is reachable through the public API is a defect candidate (`B`).

## 5. Expectations, written before any run (rough probabilities)

- Stage 0: at least 3 of the 11 libraries are `first_arg_only`: 85%. All 11 probe without error: 50%.
- Stage 1: between 100 and 400 of 4,999 to 5,000 packages are candidates: 55%. Fewer than 50: 15%. More than 400: 15%.
- Stage 2: at most 15 `default_multiparam` sites in total: 65%. None at all: 20%.
- Stage 3: at least 1 site qualifies: 60%. At least 4 (the usability bar): 15%.
- Stage 4: at least one `W`: 15%. At least one `B`: 8%. In the two earlier external tests, 0 findings.

## 6. Usability bar

The approach counts as practical at this scale only if at least 4 qualifying sites reach a harness that runs both calls. If fewer, the conclusion is "not practical at this sample size", whatever else is found.

## 7. Stop rules and counting

- A `B` in anything that looks like authorization, tenant or permission handling is not published until reported privately to the project's security channel; 90 days before disclosure. The tooling and logs may be released, with the package name withheld, until then.
- Any other `B` is reported publicly, but only with the plain harness, never with my tooling.
- No rate is claimed from fewer than 3 events.
- If more than 400 candidates exist, only the first 400 by rank are examined and the rest are counted.
- Nothing in this plan, nor the tests, may change after a result is seen except through a dated addendum that says whether it was written before or after a result.

## 8. Conduct and disclosure

Packages are only read, never executed except the Stage 4 harness in an isolated, offline directory with `--ignore-scripts` installs. No third-party service is contacted from a harness. No credentials are used. Author line: researcher plus AI assistance (Claude, Anthropic). One researcher and one AI selected, ran and classified everything; no independent re-score.

## 9. What was already seen before this plan

- The Python studies, both external tests, and Keyed Values 0.4.2 and 0.5.0. The Python results are not evidence for JavaScript.
- General knowledge that `lodash.memoize` is documented to key on the first argument. This is why the probe exists. I have not examined any package that uses it.
- During feasibility checks only: the first names in `top.js` (positions 1 to 5 and 4996 to 5000), the fact that `npm view` returns metadata for `lodash.memoize`, `memoizee`, `lru-cache`, `node-cache`, and that a keyword search for `memoize` listed `define-lazy-prop`, `@formatjs/fast-memoize` and `lodash.memoize`. The `lru-cache` repository was cloned and deleted without reading. No Stage 0 probe, Stage 1 screen or call-site search has been run.

## 10. Limits stated now

One researcher plus one AI. Dedicated memoizers only; hand-made caches and `lodash`/`underscore` dependents are not scanned. Latest versions only, not the version a user may run. Static call-site detection misses indirect use. Packages with 2+ parameters left out of a key may be rare, so a zero result would not mean zero in the ecosystem. The rule is tested on code the researcher and AI chose to convert, not independently reviewed.
