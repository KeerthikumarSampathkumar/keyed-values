"""Example pytest tests that the Keyed Values plugin checks.

Run with:  pytest ci_tests/ --keyed-values=strict --keyed-values-cost
"""
import keyed_values as kv

ANSWERS = {("gpt-4o-mini", "refund?"): "30 days", ("gpt-4o-mini", "hours?"): "9 to 5"}


def test_good_key():
    """A correct key: model + prompt, the two inputs the answer depends on."""
    @kv.cached(key=lambda r: (r["model"], r["prompt"]))
    def answer(r):
        return ANSWERS[(r["model"], r["prompt"])]

    assert answer({"model": "gpt-4o-mini", "prompt": "refund?"}) == "30 days"
    assert answer({"model": "gpt-4o-mini", "prompt": "hours?"}) == "9 to 5"


def test_over_keyed():
    """A key that also includes request_id, which never changes the answer (cost finding)."""
    @kv.cached(key=lambda r: (r["model"], r["prompt"], r["request_id"]))
    def answer(r):
        return ANSWERS[(r["model"], r["prompt"])]

    answer({"model": "gpt-4o-mini", "prompt": "refund?", "request_id": "a"})
    answer({"model": "gpt-4o-mini", "prompt": "refund?", "request_id": "b"})
