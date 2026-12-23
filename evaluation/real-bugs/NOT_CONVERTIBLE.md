# Fourth set: draw order and rows marked NOT-CONVERTIBLE (written before any scoring)

Draw: `draw_order.json` (sha256 in FOURTH_SET_FROZEN.sha256) lists every in-scope (22) and out-of-scope (12) eligible
row in the order produced by the seeded shuffle of FOURTH_SET_METHOD.md (seed = sha256 of the method file). The
pool had 27 in-scope and 12 out-of-scope rows after removing packages of the 17 earlier projects (13 corpus INCLUDE
rows were removed for that reason); the two-per-package limit left 22 in-scope rows.

In-scope rows taken in order until 15 were converted: positions 1-18 of the in-scope order, of which three were
marked NOT-CONVERTIBLE. Positions 19-22 were not used.

| Position | Advisory | Package | Reason |
|---|---|---|---|
| 3 | GHSA-935w-9g4m-p28p | vllm | the fix links are pull requests; the commit I could fetch from the PR head is a test-only commit, so the key change is not visible; advisory text alone does not say what the key left out |
| 7 | GHSA-35hp-hqmv-8qg8 | gofiber/fiber | the advisory says the default key ignores the query string, but the linked fix commits (escape key delimiters, harden key generation) already build the key with the query string; the fix link does not show the described change |
| 10 | GHSA-42cr-w2gr-m54q | wger | the linked commit is not reachable from any branch of the repository, so it could not be fetched |

Out-of-scope rows 1-5 of 12 were all converted (none skipped).

Decisions worth knowing before reading the result:
- FS-03 (symfony) and FS-04 (nodemailer): the fix removes the dependence instead of adding it to the key, so the
  "after" version of the computation is different (compute changes, the key stays). Both are modelled that way.
- FS-09 (hono), FS-10 (api-platform): the fix stops caching; modelled with `bypass`, as in earlier sets.
- FS-14 (sdns): the fix removes a fallback lookup that ignored the CD bit; modelled as the key gaining the CD bit.
- FS-05 (Jenkins): only part of the fix diff was read (it adds a Password type used in the lookup); the model follows the advisory text.
- Before scoring, each case was checked without the library for being a valid model: the two pair inputs give the same
  key and different outputs before the fix, and the fixed version does not share them. All 20 passed that check.
