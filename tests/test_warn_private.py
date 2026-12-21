"""Pins the documented behaviour of warn mode for values marked private.

strict: a private-marked value going into a shared cache raises PrivateError.
warn:   the violation is recorded, and the value is still stored and served
        (warn never changes behaviour; it only records).
"""
import itertools
import pytest
import keyed_values as kv


@pytest.fixture(autouse=True)
def _restore_mode():
    yield
    kv.configure(mode="off")
    kv.clear_violations()


def _make():
    counter = itertools.count(1)

    @kv.cached(key=lambda req: req["path"])
    def page(req):
        kv.mark_private("sets a session cookie")
        return "page-%d" % next(counter)
    return page


def test_warn_records_and_still_serves():
    kv.clear_violations()
    kv.configure(mode="warn")
    page = _make()
    first = page({"path": "/a"})
    second = page({"path": "/a"})
    assert first == "page-1"
    assert second == "page-1"              # served from the shared entry
    assert any(isinstance(v, kv.core.PrivateError) for v in kv.violations())


def test_strict_raises():
    kv.clear_violations()
    kv.configure(mode="strict")
    page = _make()
    with pytest.raises(kv.core.PrivateError):
        page({"path": "/a"})
