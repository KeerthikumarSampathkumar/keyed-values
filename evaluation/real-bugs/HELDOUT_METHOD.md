# Held-out study for Keyed Values 0.2 (fixed before any 0.2 code was written)

Date: 14 December 2026.

## Why

Keyed Values 0.1-lenient met the pass bar on the original 21 bugs, but the rule it changed was
chosen after reading those bugs. Version 0.2 is designed with the same knowledge. To test it
fairly it is scored on bugs that were not used to design it.

## Selection (done before any 0.2 code)

Same qualifying rules as [COLLECTION_METHOD.md](COLLECTION_METHOD.md), applied to the commit
histories of the 14 projects already cloned (the 11 of the first study plus Apollo Server,
Saleor and Wagtail), excluding the 21 used before. At most 3 cases per project, newest first.
Excluded after reading the diff: Django c79bdfc13 (fourth Django case), Wagtail 4c76ed31
(new feature), Nuxt d8427862 (unrelated), Apollo c74f669 (a safer default, not a bug fix),
Tandoor f21333d0 (invalidation), LiteLLM and Spring AI commits found (features or
provider-side prompt caching).

Result: **14 cases from 7 projects**, listed with full commits in [heldout.json](heldout.json).
The list is frozen: no case is added or removed after this point.

Honest limit: the same person selected the cases, read their diffs to check they qualify, and
will write 0.2 and convert the cases. The held-out set guards against tuning 0.2 to the first 21
bugs; it is not an independent conversion.

## Conversion and scoring

As in [METHOD.md](METHOD.md): `before`/`after`, `single` and `pair` scenarios fixed before
scoring, the same two pattern-rule baselines, and 0.1 (frozen) scored alongside 0.2.

## Pass bar for 0.2

- **Held-out:** at least 10 of 14 caught from one ordinary call, at least 11 of 14 in total,
  at most 2 false alarms on the 14 fixes, and more caught than the better pattern rule.
- **Original 21 (not independent):** no case lost compared with 0.1, at most 1 false alarm.
- **Kill:** fewer than 8 of 14 caught on the held-out set, or not better than the pattern rules.

## Amendment (14 December 2026, after the 0.2 scoring)

Version 0.3 replaced `keyed_values/core.py`. The frozen 0.2 core was moved, byte for byte, to
`keyed_values/core_v02.py` (same sha256), and `FROZEN_v02.sha256` now points at that file. The 0.2
`__init__.py` changed only in its version string. The 0.2 results above were reproduced exactly
from the moved file.
