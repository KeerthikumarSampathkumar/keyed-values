# THROWAWAY reference shim: "deferred" behaves as "warn"; flush() just reports. Used only to check the tests' expectations about warn-mode findings.
import sys
from types import SimpleNamespace as NS
sys.path.insert(0, "/home/claude/v06/repo")
import keyed_values.core as core, keyed_values as kv
_orig = core.configure
def configure(mode=None, **kw):
    return _orig(mode="warn" if mode == "deferred" else mode, **kw)
core.configure = kv.configure = configure
def flush(raise_on_violation=True):
    return NS(replayed=0, dropped=0, uncopied=0, violations=list(core.violations()))
core.flush = kv.flush = flush
core.pending = kv.pending = lambda: 0
core.clear_pending = kv.clear_pending = lambda: None
import pytest
sys.exit(pytest.main(["tests/test_deferred.py", "-q", "--no-header", "-p", "no:cacheprovider", "--deselect", "tests/test_deferred.py::test_9_plugin_deferred_mode_keeps_call_counts_and_fails_on_a_leak"]))
