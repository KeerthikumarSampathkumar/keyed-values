# Addendum 1 to PLAN.md (plan v1.0)

Written 2026-12-25 (UTC), **before any result was seen**. No real library has been installed or probed, no package has been fetched or scanned. The scripts were tested only on made-up libraries, a fake local registry and fixture files (`tools/tests/`).

PLAN.md is unchanged (sha256 `d4b03e56a15fd37ac54583761c23212250bf039c5028d6d88f65cc02e625502e`). This addendum fixes details the plan left open:

1. **Class for other libraries.** Call sites using a library whose Stage 0 class is `other`, `probe_error` or missing are logged as `default_not_examined` (the plan says such sites are "counted and logged", not examined). `all_args_default` is used only for libraries classed `all_args`.
2. **Key options.** A call site is `custom_key` if its second argument is an object with any of `resolver`, `getKey`, `cacheKey`, `normalizer`, `serializer`, `transformArgs`, `key`, or, for `lodash.memoize` only, any second positional argument (its resolver). Options such as `maxAge` or `maxSize` do not make a site `custom_key`.
3. **Forms detected.** `lib(fn, opts)`, `ns.default(fn, opts)`, `ns.memoize(fn, opts)` and the curried `memoizerific(n)(fn)`, where the local name is bound from `import` or `require` of the library (default, named or namespace). Chained forms such as `moize.maxSize(1)(fn)` and calls through aliases are not detected; this is one of the "indirect use" limits in the plan.
4. **Wrapped-function resolution.** An inline function, or an identifier bound in the same file to a function declaration or to a variable initialised with a function. Anything else is `unresolved`. A function with 2 or more declared parameters, a rest parameter, or a reference to `arguments` counts as multi-parameter.
5. **Parsing.** `@babel/parser` 7.29.21 and `@babel/traverse` 7.29.20, pinned in `package-lock.json`. Files that fail to parse are counted per package (`parse_errors`) and skipped. A cheap text pre-filter skips files that mention none of `memoiz`, `mem`, `moize`, `require(` or `from '`.
6. **Size cap.** The 30 MB cap is checked on the packed tarball (`npm pack`), not the unpacked size.
7. **Stage 0 loading.** Libraries are loaded with `require`, falling back to `import()` for ESM-only packages. The `memoizerific` form is `memoizerific(50)(fn)`; `@formatjs/fast-memoize` uses the named export `memoize`.
8. **A script bug found by the tests, before any real run.** In the first test run, 41 of 42 checks passed; the curried form `memoizerific(50)(fn)` produced one extra `unresolved` site for the inner call. The script was fixed to count only the outer call, and the second run passed 42 of 42. The first output is kept as `tools/tests/TEST_OUTPUT_run1_before_fix.txt`.
9. **Test layout.** The made-up libraries are stored in `tools/tests/fakelibs/modules` (copied into a temporary `node_modules` by the test) so that uploads do not drop them.

The real runs will be done from a fresh clone of the repository, with `npm ci` inside `tools/`.
