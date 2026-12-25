# Correction to RESULTS_v05.md

Written 2026-12-25, after the 0.6.0 work. The original file is left as published.

`RESULTS_v05.md` says, for the airbyte-cdk acceptance of 0.5.0: "There are 0 alarms." **That statement was not supported.** In that run the test `test_session_token_cache_ignores_the_timeout` failed on its own assertion (`7 == 1`) before the checker could report anything, so "0 alarms" meant "no alarm was shown", not "the checker found nothing".

Re-running with Keyed Values 0.6.0 in deferred mode (which keeps the call count correct) shows that the checker does report one finding on that test: the cache key leaves out `timeout`. The project documents that omission as deliberate in its own test. The other conclusions of `RESULTS_v05.md` (the pass condition was not met, the call-count limit) stand.
