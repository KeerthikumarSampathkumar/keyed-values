# Fourth bug set: method (written 23 December 2026, before any case was converted or scored)

## Why

Keyed Values 0.4.2 was evaluated on 45 real, already-fixed cache-key bugs from 17 projects, selected by the author from
commit searches. This set uses bugs found a different way: a fixed keyword filter over the GitHub Advisory
Database, published as a pre-registered corpus (DOI 10.5281/zenodo.25568028; file KV_SCREENING.csv,
sha256 37869b48c9c1263846bf1b0a288e2fa1443f6588e70497bfb5bce9b573a6e161). The question: does the frozen
library catch bugs it was not designed against, found by a method that did not depend on the author's choice?

## Library under test (frozen now)

keyed_values/core.py sha256 65fe9a52e513290d923a9377a8c6177ed58d904f9b4b11f67250292a2d5192b1
keyed_values/__init__.py sha256 2003f68e63d333f879529f2a292989e4c24a3bd567044d75215fe0100d888fb0
(release v0.4.2). If either changes, scoring is refused. A bug found in the library or harness during the
study is reported, and any fix is a new version scored separately, with both results shown.

## Pool

Rows of KV_SCREENING.csv with label INCLUDE and a fix link, minus any row whose package name contains one of
these (projects already used in the 45 earlier bugs): django, directus, undici, litellm, cms, axios-cache,
nuxt, langchain, llama, saleor, apollo, ghost, outline, superset, redash, mastodon, n8n, strapi, wagtail,
spring, discourse, tandoor.

Two parts, by the family column of the file:
- **In scope** (what the tool claims to catch: a cached value depends on something the key leaves out):
  families omitted-input, omitted-identity, vary, unkeyed-header.
- **Out of scope** (ambiguous key construction or key collisions, which a read-versus-key check is not built
  to see): families ambiguity, collision. Reported separately, no pass bar.

## Draw

Sort each part by advisory id. Shuffle with Python random.Random(seed), seed = the integer value of the
sha256 hex digest of the text of this file (the sha256 recorded in FOURTH_SET_METHOD.sha256). Take rows in
shuffled order, at most 2 per package, until 15 in-scope and 5 out-of-scope cases are converted (or the part
runs out).

## Conversion

For each drawn row, in order, read the advisory text and the fix link (commit or pull request). Re-express the bug
in Python as in the earlier sets: the cached computation, the key before the fix, the key after the fix, one
ordinary call (`single`) and one pair of calls (`pair`), at most about 70 lines. Written from the advisory and the
fix only, before any scoring, then hashed.
- If the fix cannot be fetched, or the advisory and fix together do not say what the key left out, mark the row
  NOT-CONVERTIBLE with a one-line reason and move to the next row in order. Every skipped row is listed.
- A conversion is not edited after the first scoring run. A wrong conversion found later is reported, not
  quietly corrected.
- Code in other languages is re-expressed in Python, as before. This tests the method on models of the bugs,
  not on the real libraries.

## Scoring

Same harness and definitions as the earlier sets (caught on a single call or on a pair; false alarm = the fixed
version is flagged), plus the two pattern-rule baselines.

## Pass bar for the in-scope part (fixed now)

- Caught: at least 80% of the in-scope cases.
- False alarms: at most 1 per 10 fixed versions, rounded up (for example at most 2 on 15).
- Baselines: more cases caught than the better pattern rule.
- Earlier 45: no bug lost compared with 0.4.2 on the earlier sets.
- Kill: fewer than 60% caught, or not better than the pattern rules.
The out-of-scope part is reported as found, with the family of each miss.

## Known limits

The same author (with Claude) selects the rule, converts and scores. The cases come from a corpus labelled by the same
author. An independent conversion of a sample is still planned and would be a stronger test. NOT-CONVERTIBLE rows
reduce the denominator and are shown, because they show how often the method cannot even be tried.
