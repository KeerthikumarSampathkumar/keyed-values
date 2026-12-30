# Addendum 2, 30 December 2026: harness fix after the first run (no row produced a result)

The first run on GitHub Actions (both jobs, 30 December) stopped in the test setup, before any row
was probed: constructing LiteLLM's `Cache(type="redis-semantic", host=..., port=...)` raised
`ValueError: Missing required Redis configuration: REDIS_PASSWORD. Provide REDIS_PASSWORD or
redis_url.` in both litellm 1.100.1 and 1.115.1. The Redis Stack service runs without a password.
The rows on RedisVL (5 and 6) did not run either, because the job stopped first.

Fix, as Addendum 1, item 5 provides: the test passes `redis_url="redis://<host>:<port>"` instead of
`host` and `port`. Both versions accept `redis_url` as the alternative to a password
(`RedisSemanticCache.__init__`). This is the only change to `tests/test_semantic_tenant.py`;
`TESTS.sha256` is updated to the new file. No row, field, expected outcome, bar or prediction
changes. The first run's error output stays in the history (commits 4f9a284 and 11f93ac); the rerun
overwrites `test_output_<version>.txt`.
