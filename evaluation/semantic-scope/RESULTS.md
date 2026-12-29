# Does adding the model to the cache text separate models in GPTCache's semantic mode? Results.

Date: 29 December 2026. Plan: [PLAN.md](PLAN.md), written and frozen by hash before any measurement
with a real embedding model ([PLAN.sha256](PLAN.sha256); `sha256sum -c PLAN.sha256` passes).
Change after the plan: [PLAN_ADDENDUM1.md](PLAN_ADDENDUM1.md) (Transformers pinned to 4.57.6, written
before any result). Raw output: [results.json](results.json) and [measure_log.txt](measure_log.txt).
Re-run: Actions → `semantic-scope-measure` → Run workflow (about one hour on a GitHub-hosted runner).

## Outcome

No. At GPTCache's default threshold (0.8), `last_content_with_model` sent every one of the 999
model-B requests to model A's cached answer, for both model pairs. That is the same as the built-in
`last_content`, which ignores the model. At threshold 0.95 it kept the distant pair apart in only
about one request in four (766 of 999 still crossed) and the close pair not at all.

| Key function | Model pair (A vs B) | Threshold | Cross-model hits (wrong) | Paraphrase hits | Of which correct |
| --- | --- | --- | --- | --- | --- |
| `last_content` | gpt-4o vs claude-3-5-sonnet | 0.8 | 999 / 999 | 996 | 904 |
| `last_content` | gpt-4o vs claude-3-5-sonnet | 0.95 | 999 / 999 | 450 | 425 |
| `last_content` | gpt-4o vs gpt-4o-mini | 0.8 | 999 / 999 | 996 | 904 |
| `last_content` | gpt-4o vs gpt-4o-mini | 0.95 | 999 / 999 | 450 | 425 |
| `last_content_with_model` | gpt-4o vs claude-3-5-sonnet | 0.8 | 999 / 999 | 999 | 890 |
| `last_content_with_model` | gpt-4o vs claude-3-5-sonnet | 0.95 | 766 / 999 | 651 | 599 |
| `last_content_with_model` | gpt-4o vs gpt-4o-mini | 0.8 | 999 / 999 | 999 | 890 |
| `last_content_with_model` | gpt-4o vs gpt-4o-mini | 0.95 | 999 / 999 | 651 | 599 |

The one rate below 100% is 76.7% (95% Wilson interval 74.0–79.2%, over the 999 questions).

## Predictions written in the plan

| Prediction | Result |
| --- | --- |
| With `last_content`, cross-model hits close to 100% | Confirmed: 999 of 999 in all four settings |
| With `last_content_with_model`, cross-model hits above 0% at threshold 0.8 | Confirmed, far beyond the prediction: 999 of 999 for both pairs |
| Higher for the close pair (gpt-4o vs gpt-4o-mini) than the distant pair | Partly confirmed: 999 vs 766 at 0.95; tied at 999 at 0.8, where both are at the ceiling |

## Reproducibility

The same procedure ran twice on GitHub-hosted runners with the same plan, script, data and installs.
The first complete run (28–29 December) finished, but its results file was lost because the push was
rejected after another commit landed during the run. Its eight result lines survive in that run's
Actions log. The second run (29 December, results committed as 9bd9ce2) gave the same eight lines,
number for number. The pipeline is deterministic, so this checks the setup, not sampling variation.

## Observations not planned

These were noticed after seeing the numbers. They are reported for completeness, not as tested
claims.

- **Rewording beats a model change.** At 0.95 with `last_content_with_model`, a different model asking
  the identical question crossed more often (766 for the distant pair) than the same model asking a
  paraphrase hit (651). To the default embedding, the model name weighs less than ordinary rewording.
- **The model text raises similarity overall.** Paraphrase hits at 0.95 rose from 450 with
  `last_content` to 651 with `last_content_with_model`. A plausible reason is that the shared wrapper
  text the key function adds makes every pair of strings look more alike. The study was not designed
  to test this.
- **Wrong answers without any model change.** At the default 0.8, 92 of the 996 paraphrase hits (9.2%)
  with `last_content` returned the answer to a different question, and 109 of 999 (10.9%) with
  `last_content_with_model`. At 0.95: 25 of 450 (5.6%) and 52 of 651 (8.0%). This is a property of the
  default threshold and embedding, separate from the model question.

## What this does and does not show

- **Shows:** in GPTCache 0.1.44's default semantic setup, putting the model into the embedded text
  (PR #719's `last_content_with_model`) does not keep models apart at the default threshold, and keeps
  them apart only partly at 0.95. Separating models in semantic mode needs the model checked outside
  the embedding, for example in the similarity evaluation or with one cache per model. PR #719 already
  says it guarantees separation only in exact-match mode; this puts a number on the semantic case.
- **Does not show:** behaviour with other embedding models, other datasets, system prompts, or
  GPTCache's main branch (PyPI 0.1.44 may differ). Answers were synthetic (`answer-<i>`), so a
  cross-model hit is counted as wrong only because the model differs. Whether a stored answer would
  actually be wrong for model B depends on the application.
- **Single author:** one person wrote the plan, the script and this report. The plan and its hash
  were committed (28 December, 15:47–15:48 IST) before the first result.

## Sources

- GPTCache issue #712 and PR #719 (commit 88363cc, the key function used verbatim):
  https://github.com/zilliztech/GPTCache/issues/712, https://github.com/zilliztech/GPTCache/pull/719
- Data: GPTCache `examples/benchmark/mock_data.json`, commit a74ac65, MIT License, copied unchanged.

Drafted with an AI assistant (Claude), which also wrote the measurement script; the measurement ran
on GitHub Actions.
