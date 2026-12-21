"""Regression test: lru_cache(...).cache_clear() must also clear the
Keyed Values cache used in strict and warn modes."""
import pytest
import keyed_values as kv
from keyed_values.adapters import lru_cache


@pytest.fixture(autouse=True)
def _restore_mode():
    yield
    kv.configure(mode="off")


@pytest.mark.parametrize("mode", ["off", "strict", "warn"])
def test_cache_clear_returns_fresh_value(mode):
    kv.configure(mode=mode)
    data = {"k": 1}

    @lru_cache
    def f(k):
        return data[k]

    assert f("k") == 1
    data["k"] = 2
    f.cache_clear()
    assert f("k") == 2
