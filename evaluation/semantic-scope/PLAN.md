# Does adding the model to the cache text separate models in GPTCache's semantic mode? Plan.

Written 28 December 2026, before any measurement with a real embedding model. Frozen by hash
(`PLAN.sha256`); changes only by dated addendum saying whether it came before or after a result.

## Question

GPTCache issue #712: the built-in key functions ignore the model, so one model's cached answer is
served to another. PR #719 adds `last_content_with_model`, which folds the model (and system prompt)
into the text that is embedded. Its author agrees this guarantees separation only in exact-match mode.
**In GPTCache's default semantic setup, how often does a request for model B still hit an answer
stored for model A when both use `last_content_with_model`?** Nobody has measured it.

## Setup (fixed in advance)

- GPTCache 0.1.44 from PyPI; default embedding `Onnx()` (`GPTCache/paraphrase-albert-onnx`); SQLite +
  FAISS; `SearchDistanceEvaluation()` with its defaults; the `gptcache.adapter.api` `put`/`get` path.
- Data: GPTCache's own benchmark file `examples/benchmark/mock_data.json` (999 pairs of a question,
  `origin`, and a paraphrase, `similar`), copied unchanged as `gptcache_mock_data.json`
  (SHA-256 recorded in `PLAN.sha256`). All 999 pairs, no sampling. The file comes from GPTCache
  (https://github.com/zilliztech/GPTCache, commit a74ac65), MIT License, copyright its authors.
- Key functions: `last_content` (built-in) and `last_content_with_model`, copied verbatim from PR #719
  (commit 88363cc) into the script.
- Model pairs: A = `gpt-4o`, B = `claude-3-5-sonnet` (distant names); A = `gpt-4o`, B = `gpt-4o-mini`
  (close names). No system prompt.
- Thresholds: `similarity_threshold` 0.8 (GPTCache's default `Config`) and 0.95 (GPTCache's own
  benchmark script).

## Procedure, for each key function x model pair x threshold

1. New empty cache. Store an answer `answer-<i>` for each `origin` question under model A.
2. **Cross-model:** ask each `origin` question under model B. A hit returns model A's answer: wrong.
3. **Calibration:** ask each `similar` paraphrase under model A. A hit is the intended behaviour; it is
   correct when the answer is `answer-<i>`.

## Outcomes reported (no pass bar; this is a measurement)

- Cross-model hit rate (out of 999) for every combination. This is the primary number.
- Calibration hit rate and correct-hit rate, to show the cache works as intended in the same setup.

Predictions, written before measuring: with `last_content`, the cross-model hit rate is close to
100% (the model is ignored). With `last_content_with_model`, it is above 0% at threshold 0.8, and
higher for the close pair (`gpt-4o` vs `gpt-4o-mini`) than the distant one.

## Limits stated in advance

- One embedding model (the default), one dataset, synthetic answers, no system prompts.
- PyPI 0.1.44 may differ from GPTCache's main branch.
- A hit counts as wrong only because the model differs; whether the stored answer would actually be
  wrong for model B depends on the application.
- The plumbing of the script was checked with a stand-in hashing embedding, whose numbers are not
  reported.
