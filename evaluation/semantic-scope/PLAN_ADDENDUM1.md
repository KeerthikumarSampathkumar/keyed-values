# Addendum 1, 28 December 2026: Transformers version pinned (written before any result)

The first run on a GitHub runner (GitHub Actions, 28 Dec 2026, about 10:28 UTC) stopped before any
measurement. GPTCache 0.1.44's default embedding calls `tokenizer.encode_plus`, which Transformers 5
removed, and the runner had installed Transformers 5.27.1:
`AttributeError: AlbertTokenizer has no attribute encode_plus`.
The embedding model itself downloaded correctly. No cache lookup ran and no result was produced.

Change: the workflow now installs `transformers==4.57.6`, the last 4.x release, where `encode_plus`
exists. PLAN.md, measure.py and the data are unchanged (hashes in PLAN.sha256 still match). The run
environment is a GitHub-hosted runner, because the author's workspace cannot reach huggingface.co;
PLAN.md does not fix where the measurement runs.
