# Rule R1 (frozen) and implementation choices

Written 2026-12-28 before any package source was downloaded or read. Companion to `PLAN.md` (sha256 `b61ed138…`). Tools: the TypeScript compiler API (5.9.3) as parser for both JavaScript and TypeScript, `semver` 7.8.6, system `tar`, `npm view` and `npm pack`.

## The rule
Per function (declaration, expression, arrow, method, constructor, accessor), looking only at the function's own body (nested functions are analysed as their own functions and their bodies are skipped for the outer one):

1. **Cache lookup.** A call `X.m(K, …)` with `m` in {get, has, peek, match, set}, or an index expression `X[K]`, where the source text of X matches `/cache|memo|lru|store/i`. K is the first argument (or the index expression).
2. **Key inputs.** All identifiers and member chains inside K (descending into calls, templates, binary expressions). A member chain is the dotted path of identifiers, `this`, string-literal element accesses (`a['b']` is `a.b`) and optional chains; a computed access `a[x]` is cut to `a`; a chain that passes through a call is cut at the call (`a.b().c` yields `a.b` and nothing for `.c`). Arguments of calls are visited as separate chains. Then each bare identifier in K is expanded one level: if the function body assigns it (`const id = E`, `id = E`, or destructures it, `const {id} = E` or `const [id] = E`), the chains inside E are added. No further expansion.
3. **Request-derived reads.** Maximal chains in the function's own body whose first segment is one of `req request ctx context event c`, or any of whose segments is one of `headers query searchParams cookies params user session body`. String arguments are ignored (`req.headers.get('a')` and `req.headers.get('b')` are the same chain `req.headers.get`); this is a known crudeness.
4. **Covered.** A read R is covered by key chain K when R equals K, R starts with `K.`, or K starts with `R.`.
5. **Flag.** The function is flagged when some cache lookup in it has at least one request-derived read not covered by that lookup's key inputs. One flag per function, reported for the earliest such lookup: file, function name, line of the lookup, key text (whitespace collapsed, cut at 200 characters), missing reads.

Known limits (accepted before the run): a key built by a helper function, a key or read in another function, destructured parameters, `store` matching session stores and state stores (noise), `c` and `body` matching unrelated variables, minified or bundled code.

## Files analysed
- Extensions `.js .mjs .cjs .jsx .ts .tsx .mts .cts`; not `.d.ts`, not `*.min.js`; not under `node_modules`, `test`, `tests`, `__tests__`, `docs`, `examples`, `fixtures`, `__mocks__` (any depth).
- A file larger than 1,500,000 bytes counts as a parse failure ("toolarge"). A file whose parse reports any syntax diagnostic counts as a parse failure; it produces no flags.

## Output
`flags.csv` rows: case_id, side (V or F), file, in_diff (1 or 0), function, line, key, missing.
