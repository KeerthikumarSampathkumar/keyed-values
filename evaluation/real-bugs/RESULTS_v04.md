# Fourth set: result (Keyed Values 0.4.2, frozen; run 23 December 2026 after the cases were committed)

Method, draw and cases were committed before this run (FOURTH_SET_METHOD.md, FOURTH_SET_FROZEN.sha256). The script
checked all frozen hashes before scoring. Raw output: results_v04.json.

## In scope (15 bugs from 12+ projects found by the corpus filter)
- Caught 15 of 15 (13 on a single call, 2 only when comparing two calls: FS-01, FS-08).
- False alarm on the fixed version: 1 of 15 (FS-07, minimatch). The tool flagged the fixed key because the model reads
  an option that may be missing or None; this is arguably a modelling artefact of my conversion, and it is counted
  as a false alarm as the bar required.
- Pattern-rule baselines caught 3 (identity rule), 3 (all-arguments rule), 4 (either).
- Earlier sets rerun with the same library: 21/21, 14/14, 10/10 caught, none lost.

Pass bar (written in advance): caught >= 12 (met, 15); false alarms <= 2 (met, 1); more than the better rule (met, 15 vs 4);
no earlier bug lost (met). Kill condition not triggered. All four conditions met.

## Out of scope, no pass bar (5 ambiguity/collision bugs)
Caught 3 of 5, all by comparing two calls (FO-01 mercure, FO-02 traefik, FO-05 openfga); missed 2 (FO-03 opentelemetry
partition key, FO-04 angular params). No false alarms. The tool is not designed for these; the pair test found some.

## Rows skipped
3 in-scope rows NOT-CONVERTIBLE (vllm, gofiber/fiber, wger), see NOT_CONVERTIBLE.md.

## Limits
Same author (with Claude) selected the rule, converted and scored. Conversions are Python models of Go/Java/TS/Ruby/PHP
bugs, not the real libraries. The 15/15 is on models written to show the bug in a way the tool can read, so the
number overstates what a run on the real code would give. Some conversions were judgement calls (listed in
NOT_CONVERTIBLE.md). No independent conversion yet. The pattern-rule baselines are simple.
